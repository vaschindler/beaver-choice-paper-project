# Munder Difflin agent flow

Rendered diagram: [`agent_flow.png`](agent_flow.png) (also available as
[`agent_flow.svg`](agent_flow.svg) and [`agent_flow.pdf`](agent_flow.pdf)).
The Mermaid source is [`agent_flow.mmd`](agent_flow.mmd), rendered with
`@mermaid-js/mermaid-cli` (`mmdc -i agent_flow.mmd -o agent_flow.png`).

![Munder Difflin multi-agent workflow](agent_flow.png)

## Agents and responsibilities

All five agents are `smolagents.ToolCallingAgent` instances driven by an LLM
(`OpenAIServerModel`, default `gpt-4o-mini` through the Vocareum proxy). The
Orchestrator receives the four workers as smolagents `managed_agents` and calls
them by name.

| Agent | Responsibility (no overlap) | Tools (→ starter helper) |
|---|---|---|
| Orchestrator | Opens the case, parses the request, delegates in order, composes the customer reply. Never touches stock, prices or the database. | `parse_request_tool`, `compose_response_tool`, managed agents |
| Inventory | Catalog matching, stock checks, supplier lead time, restock planning. Read-only. | `assess_inventory_tool`, `item_stock_tool` → `get_stock_level`, `inventory_snapshot_tool` → `get_all_inventory`, `supplier_delivery_tool` → `get_supplier_delivery_date`, `cash_balance_tool` → `get_cash_balance` |
| Quote | Prices available lines, bulk discount (5% from 500 units, 10% from 1,000), comparison with past quotes. | `price_quote_tool`, `quote_history_tool` → `search_quote_history` |
| Fulfillment | The only agent that writes to the database: supplier restocks and sales for confirmed lines. | `fulfill_order_tool`, `transaction_tool` → `create_transaction` |
| Reporting | Post-order cash, inventory value and total assets. | `business_status_tool`, `financial_report_tool` → `generate_financial_report`, `cash_balance_tool` → `get_cash_balance` |

## Orchestration and data flow

1. `call_multi_agent_system` creates a case file (`CASES[case_id]`) holding the raw request text and runs the Orchestrator with the `case_id`.
2. Orchestrator → `parse_request_tool`: request date, deadline, and line items (quantity, unit, requested name).
3. Orchestrator → `inventory_agent` → `quote_agent` → `fulfillment_agent` → `reporting_agent`, each with the `case_id`. Every worker reads the previous stage's results from the case file and writes its own.
4. Orchestrator → `compose_response_tool`, which returns the itemized customer response; the Orchestrator returns it as its final answer.

Every tool checks the case's stage, so steps cannot run out of order and fulfillment cannot run twice.

## Mermaid source

```mermaid
flowchart TB
    C(["Customer text request (with request date)"])
    OT1[/"parse_request_tool · Orchestrator<br/>line items · units · deadline → shared case file"/]
    O{{"ORCHESTRATOR AGENT · smolagents ToolCallingAgent<br/>manages the 4 worker agents · delegates by case_id in order 1 → 4"}}
    C --> OT1 --> O

    O -->|"1 · case_id"| INV
    O -->|"2 · case_id"| Q
    O -->|"3 · case_id"| F
    O -->|"4 · case_id"| R

    subgraph INVA["1 · INVENTORY AGENT · ToolCallingAgent"]
        INV["Matches catalog items, checks stock<br/>and supplier lead time, plans restocks"]
        IT[/"assess_inventory_tool<br/>item_stock_tool → get_stock_level<br/>inventory_snapshot_tool → get_all_inventory<br/>supplier_delivery_tool → get_supplier_delivery_date<br/>cash_balance_tool → get_cash_balance"/]
        INV --> IT
    end

    subgraph QA["2 · QUOTE AGENT · ToolCallingAgent"]
        Q["Prices available lines and<br/>applies bulk discounts 5% / 10%"]
        QT[/"price_quote_tool<br/>quote_history_tool → search_quote_history"/]
        Q --> QT
    end

    subgraph FA["3 · FULFILLMENT AGENT · ToolCallingAgent"]
        F["Records supplier restocks and<br/>sales for confirmed lines only"]
        FT[/"fulfill_order_tool<br/>transaction_tool → create_transaction"/]
        F --> FT
    end

    subgraph RA["4 · REPORTING AGENT · ToolCallingAgent"]
        R["Reports cash, inventory value<br/>and total assets after the order"]
        RT[/"business_status_tool<br/>financial_report_tool → generate_financial_report<br/>cash_balance_tool → get_cash_balance"/]
        R --> RT
    end

    IT <--> DB
    QT <--> DB
    FT <--> DB
    RT <--> DB
    DB[("SQLite database · munder_difflin.db")]

    DB ~~~ OT2
    RT -.->|"5 · all steps done"| OT2
    OT2[/"compose_response_tool · Orchestrator<br/>builds the reply from the case file"/]
    OT2 --> A(["Customer response: FULFILLED / PARTIALLY FULFILLED / UNFULFILLED<br/>every line with price or reason · discount · total · delivery date"])
```
