# Munder Difflin multi-agent reflection

## System

The system has five agents, all built with the `smolagents` framework as
`ToolCallingAgent` instances backed by an LLM (`OpenAIServerModel`, default
`gpt-4o-mini` through the Vocareum OpenAI-compatible proxy):

- **Orchestrator**: receives the customer request, opens a case file, calls
  `parse_request_tool`, delegates to the four worker agents (passed in as
  smolagents `managed_agents`), and returns the reply from `compose_response_tool`.
- **Inventory agent**: matches requested wording to catalog items, checks stock
  through each customer deadline, and plans supplier restocks only when they arrive
  in time and cash allows it.
- **Quote agent**: prices the available lines from the catalog, applies a 5%
  (500+ units) or 10% (1,000+ units) bulk discount, and looks up similar past
  quotes, whose number is reported to the customer. The discount is a fixed rule;
  past quotes do not change the price.
- **Fulfillment agent**: the only agent that writes to the database. Its
  `fulfill_order_tool` records supplier restocks and sales for confirmed lines
  through `create_transaction`.
- **Reporting agent**: produces the post-order cash, inventory value, and total
  assets report.

The workflow diagram is rendered in `agent_flow.png` (also `.svg` and `.pdf`), with
its Mermaid source in `agent_flow.mmd` and a description in `agent_flow.md`.

## Architecture decisions

I chose `smolagents` because its `@tool` decorator gives each agent a typed,
inspectable tool boundary, and its managed-agents feature lets the Orchestrator
call the other agents like tools.

Agents pass data through a shared case file keyed by `case_id`. The LLM agents
decide which agent and tool to call next. Prices, stock figures, dates, and
database writes come only from tool code. This keeps the LLM from inventing
numbers or recording duplicate transactions. Each tool also checks the case's
stage, so (for example) fulfillment fails with a clear message if the quote step
has not run, and cannot record sales twice. The final customer text is built by
`compose_response_tool` from the case file, so the Orchestrator cannot paraphrase
the result incorrectly.

All seven required starter helpers are wrapped as smolagents tools:
`get_all_inventory`, `get_stock_level`, `get_supplier_delivery_date`,
`get_cash_balance`, `generate_financial_report`, `search_quote_history`, and
`create_transaction`. Six of them run in every order, called by the agents' main
tools. `get_all_inventory` (`inventory_snapshot_tool`) is an optional lookup
available to the Inventory agent. The worker agents can also call the read-only
wrappers directly. `create_transaction` (`transaction_tool`) is called only inside
`fulfill_order_tool`, so no LLM can record an arbitrary transaction.

## Customer-facing responses

Each line item is stored as a structured record holding: the customer's original
wording, the matched catalog item, quantity, status, reason, the requested
attributes the catalog does not confirm (`unverified`), and any interpretation
assumptions. The response is generated from these records, so every requested
line appears in it:

- The first line gives the overall status. `FULFILLED`: all lines booked.
  `PARTIALLY FULFILLED`: "2 of 3 requested lines are booked". `UNFULFILLED`:
  "order not booked, nothing charged".
- **Booked (available)** lines show the original wording next to the catalog item,
  quantity, unit price and line total. Requested attributes the catalog does not
  confirm are listed, e.g. "Not confirmed by our catalog: heavy, white" or "A4 size
  (the catalog lists this item without a size)", and the customer is invited to
  say if any of them is essential. Assumptions are
  stated too, e.g. "1 ream = 500 sheets" or "no size was given, so standard A4
  sheets were quoted".
- **Cannot be delivered by your deadline (late)** lines show the stock on hand and
  the supplier arrival date compared with the deadline.
- **Out of stock** lines are shortages that cannot be restocked in time because
  cash does not allow it (none occurred in the sample run).
- **Not available (product or specification not offered)** lines give the reason:
  not in the catalog, unsupported size (A3, A5, 8.5"x11"), unsupported material
  (recycled cardstock, biodegradable cups), or an undefined pack size (packets).
- The price line shows subtotal, discount (or the threshold that would trigger
  one) and total charged. In a partial order it says explicitly that the price
  covers only the booked line numbers, not the full request.

Hard specifications (size, material) are never substituted. Soft attributes
(colour, weight, quality wording) are matched to the generic catalog item but
always listed as unconfirmed. Responses never include cash balances, margins or
internal errors.

## Evaluation

Running `python project_starter.py` initializes the database, processes the 20
requests in `quote_requests_sample.csv` in date order through the agent team, and
writes `test_results.csv`. With the seeded inventory:

- 4 requests are fully fulfilled (requests 1, 6, 10, 12).
- 11 are partially fulfilled. The available lines are sold, and the unavailable
  lines are listed with reasons.
- 5 are unfulfilled (9, 13, 15, 16, 17), mostly because supplier lead times miss
  tight deadlines or the products/sizes are not in the catalog.
- The cash balance changes at 7 requests (6, 7, 14, 15, 16, 17, 18) as sales and
  restocks are recorded. It goes from $45,124.70 after request 1 to $43,918.35 at
  the end, because large discounted orders needed restocks bought at catalog price
  (see improvement 2). Supplier restocks are dated on arrival, and sales are
  dated on the fulfillment date, so stock is never sold before it arrives.
- Stock is only promised if it stays free from the order date onwards: today, at
  the deadline, and after every sale already committed by earlier orders. During
  verification, an earlier version checked only up to the deadline. That let
  request 9 sell 200 A4 sheets already promised to request 3 for a later date,
  driving stock to -200. The final version fixes this, and replaying all
  transactions confirms that no item's stock is negative on any date.

Strengths: every line of every request is accounted for in the reply, and all
numbers come from the database helpers. Agent hand-offs are explicit and checked
by stage.

## Improvements

1. Replace the alias table with a reviewed product taxonomy (with size and
   material attributes per catalog item) and a human approval queue for ambiguous
   item names.
2. Use a supplier cost below the catalog sale price, and refuse discounts that
   would make a restocked order unprofitable. Today restocks are bought at
   catalog price, so large discounted restocked orders reduce cash.
3. Add database transactions and locking, so concurrent orders cannot oversell
   the same stock, and a supplier-order table with partial-shipment and
   cancellation status.
