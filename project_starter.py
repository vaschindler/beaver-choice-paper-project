import pandas as pd
import numpy as np
import os
import time
import dotenv
import ast
from sqlalchemy.sql import text
from datetime import datetime, timedelta
from typing import Dict, List, Union, Optional
from sqlalchemy import create_engine, Engine

# Create an SQLite database
db_engine = create_engine("sqlite:///munder_difflin.db")

# List containing the different kinds of papers 
paper_supplies = [
    # Paper Types (priced per sheet unless specified)
    {"item_name": "A4 paper",                         "category": "paper",        "unit_price": 0.05},
    {"item_name": "Letter-sized paper",              "category": "paper",        "unit_price": 0.06},
    {"item_name": "Cardstock",                        "category": "paper",        "unit_price": 0.15},
    {"item_name": "Colored paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Glossy paper",                     "category": "paper",        "unit_price": 0.20},
    {"item_name": "Matte paper",                      "category": "paper",        "unit_price": 0.18},
    {"item_name": "Recycled paper",                   "category": "paper",        "unit_price": 0.08},
    {"item_name": "Eco-friendly paper",               "category": "paper",        "unit_price": 0.12},
    {"item_name": "Poster paper",                     "category": "paper",        "unit_price": 0.25},
    {"item_name": "Banner paper",                     "category": "paper",        "unit_price": 0.30},
    {"item_name": "Kraft paper",                      "category": "paper",        "unit_price": 0.10},
    {"item_name": "Construction paper",               "category": "paper",        "unit_price": 0.07},
    {"item_name": "Wrapping paper",                   "category": "paper",        "unit_price": 0.15},
    {"item_name": "Glitter paper",                    "category": "paper",        "unit_price": 0.22},
    {"item_name": "Decorative paper",                 "category": "paper",        "unit_price": 0.18},
    {"item_name": "Letterhead paper",                 "category": "paper",        "unit_price": 0.12},
    {"item_name": "Legal-size paper",                 "category": "paper",        "unit_price": 0.08},
    {"item_name": "Crepe paper",                      "category": "paper",        "unit_price": 0.05},
    {"item_name": "Photo paper",                      "category": "paper",        "unit_price": 0.25},
    {"item_name": "Uncoated paper",                   "category": "paper",        "unit_price": 0.06},
    {"item_name": "Butcher paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Heavyweight paper",                "category": "paper",        "unit_price": 0.20},
    {"item_name": "Standard copy paper",              "category": "paper",        "unit_price": 0.04},
    {"item_name": "Bright-colored paper",             "category": "paper",        "unit_price": 0.12},
    {"item_name": "Patterned paper",                  "category": "paper",        "unit_price": 0.15},

    # Product Types (priced per unit)
    {"item_name": "Paper plates",                     "category": "product",      "unit_price": 0.10},  # per plate
    {"item_name": "Paper cups",                       "category": "product",      "unit_price": 0.08},  # per cup
    {"item_name": "Paper napkins",                    "category": "product",      "unit_price": 0.02},  # per napkin
    {"item_name": "Disposable cups",                  "category": "product",      "unit_price": 0.10},  # per cup
    {"item_name": "Table covers",                     "category": "product",      "unit_price": 1.50},  # per cover
    {"item_name": "Envelopes",                        "category": "product",      "unit_price": 0.05},  # per envelope
    {"item_name": "Sticky notes",                     "category": "product",      "unit_price": 0.03},  # per sheet
    {"item_name": "Notepads",                         "category": "product",      "unit_price": 2.00},  # per pad
    {"item_name": "Invitation cards",                 "category": "product",      "unit_price": 0.50},  # per card
    {"item_name": "Flyers",                           "category": "product",      "unit_price": 0.15},  # per flyer
    {"item_name": "Party streamers",                  "category": "product",      "unit_price": 0.05},  # per roll
    {"item_name": "Decorative adhesive tape (washi tape)", "category": "product", "unit_price": 0.20},  # per roll
    {"item_name": "Paper party bags",                 "category": "product",      "unit_price": 0.25},  # per bag
    {"item_name": "Name tags with lanyards",          "category": "product",      "unit_price": 0.75},  # per tag
    {"item_name": "Presentation folders",             "category": "product",      "unit_price": 0.50},  # per folder

    # Large-format items (priced per unit)
    {"item_name": "Large poster paper (24x36 inches)", "category": "large_format", "unit_price": 1.00},
    {"item_name": "Rolls of banner paper (36-inch width)", "category": "large_format", "unit_price": 2.50},

    # Specialty papers
    {"item_name": "100 lb cover stock",               "category": "specialty",    "unit_price": 0.50},
    {"item_name": "80 lb text paper",                 "category": "specialty",    "unit_price": 0.40},
    {"item_name": "250 gsm cardstock",                "category": "specialty",    "unit_price": 0.30},
    {"item_name": "220 gsm poster paper",             "category": "specialty",    "unit_price": 0.35},
]

# Given below are some utility functions you can use to implement your multi-agent system

def generate_sample_inventory(paper_supplies: list, coverage: float = 0.4, seed: int = 137) -> pd.DataFrame:
    """
    Generate inventory for exactly a specified percentage of items from the full paper supply list.

    This function randomly selects exactly `coverage` × N items from the `paper_supplies` list,
    and assigns each selected item:
    - a random stock quantity between 200 and 800,
    - a minimum stock level between 50 and 150.

    The random seed ensures reproducibility of selection and stock levels.

    Args:
        paper_supplies (list): A list of dictionaries, each representing a paper item with
                               keys 'item_name', 'category', and 'unit_price'.
        coverage (float, optional): Fraction of items to include in the inventory (default is 0.4, or 40%).
        seed (int, optional): Random seed for reproducibility (default is 137).

    Returns:
        pd.DataFrame: A DataFrame with the selected items and assigned inventory values, including:
                      - item_name
                      - category
                      - unit_price
                      - current_stock
                      - min_stock_level
    """
    # Ensure reproducible random output
    np.random.seed(seed)

    # Calculate number of items to include based on coverage
    num_items = int(len(paper_supplies) * coverage)

    # Randomly select item indices without replacement
    selected_indices = np.random.choice(
        range(len(paper_supplies)),
        size=num_items,
        replace=False
    )

    # Extract selected items from paper_supplies list
    selected_items = [paper_supplies[i] for i in selected_indices]

    # Construct inventory records
    inventory = []
    for item in selected_items:
        inventory.append({
            "item_name": item["item_name"],
            "category": item["category"],
            "unit_price": item["unit_price"],
            "current_stock": np.random.randint(200, 800),  # Realistic stock range
            "min_stock_level": np.random.randint(50, 150)  # Reasonable threshold for reordering
        })

    # Return inventory as a pandas DataFrame
    return pd.DataFrame(inventory)

def init_database(db_engine: Engine, seed: int = 137) -> Engine:    
    """
    Set up the Munder Difflin database with all required tables and initial records.

    This function performs the following tasks:
    - Creates the 'transactions' table for logging stock orders and sales
    - Loads customer inquiries from 'quote_requests.csv' into a 'quote_requests' table
    - Loads previous quotes from 'quotes.csv' into a 'quotes' table, extracting useful metadata
    - Generates a random subset of paper inventory using `generate_sample_inventory`
    - Inserts initial financial records including available cash and starting stock levels

    Args:
        db_engine (Engine): A SQLAlchemy engine connected to the SQLite database.
        seed (int, optional): A random seed used to control reproducibility of inventory stock levels.
                              Default is 137.

    Returns:
        Engine: The same SQLAlchemy engine, after initializing all necessary tables and records.

    Raises:
        Exception: If an error occurs during setup, the exception is printed and raised.
    """
    try:
        # ----------------------------
        # 1. Create an empty 'transactions' table schema
        # ----------------------------
        transactions_schema = pd.DataFrame({
            "id": [],
            "item_name": [],
            "transaction_type": [],  # 'stock_orders' or 'sales'
            "units": [],             # Quantity involved
            "price": [],             # Total price for the transaction
            "transaction_date": [],  # ISO-formatted date
        })
        transactions_schema.to_sql("transactions", db_engine, if_exists="replace", index=False)

        # Set a consistent starting date
        initial_date = datetime(2025, 1, 1).isoformat()

        # ----------------------------
        # 2. Load and initialize 'quote_requests' table
        # ----------------------------
        quote_requests_df = pd.read_csv("quote_requests.csv")
        quote_requests_df["id"] = range(1, len(quote_requests_df) + 1)
        quote_requests_df.to_sql("quote_requests", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 3. Load and transform 'quotes' table
        # ----------------------------
        quotes_df = pd.read_csv("quotes.csv")
        quotes_df["request_id"] = range(1, len(quotes_df) + 1)
        quotes_df["order_date"] = initial_date

        # Unpack metadata fields (job_type, order_size, event_type) if present
        if "request_metadata" in quotes_df.columns:
            quotes_df["request_metadata"] = quotes_df["request_metadata"].apply(
                lambda x: ast.literal_eval(x) if isinstance(x, str) else x
            )
            quotes_df["job_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("job_type", ""))
            quotes_df["order_size"] = quotes_df["request_metadata"].apply(lambda x: x.get("order_size", ""))
            quotes_df["event_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("event_type", ""))

        # Retain only relevant columns
        quotes_df = quotes_df[[
            "request_id",
            "total_amount",
            "quote_explanation",
            "order_date",
            "job_type",
            "order_size",
            "event_type"
        ]]
        quotes_df.to_sql("quotes", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 4. Generate inventory and seed stock
        # ----------------------------
        inventory_df = generate_sample_inventory(paper_supplies, seed=seed)

        # Seed initial transactions
        initial_transactions = []

        # Add a starting cash balance via a dummy sales transaction
        initial_transactions.append({
            "item_name": None,
            "transaction_type": "sales",
            "units": None,
            "price": 50000.0,
            "transaction_date": initial_date,
        })

        # Add one stock order transaction per inventory item
        for _, item in inventory_df.iterrows():
            initial_transactions.append({
                "item_name": item["item_name"],
                "transaction_type": "stock_orders",
                "units": item["current_stock"],
                "price": item["current_stock"] * item["unit_price"],
                "transaction_date": initial_date,
            })

        # Commit transactions to database
        pd.DataFrame(initial_transactions).to_sql("transactions", db_engine, if_exists="append", index=False)

        # Save the inventory reference table
        inventory_df.to_sql("inventory", db_engine, if_exists="replace", index=False)

        return db_engine

    except Exception as e:
        print(f"Error initializing database: {e}")
        raise

def create_transaction(
    item_name: str,
    transaction_type: str,
    quantity: int,
    price: float,
    date: Union[str, datetime],
) -> int:
    """
    This function records a transaction of type 'stock_orders' or 'sales' with a specified
    item name, quantity, total price, and transaction date into the 'transactions' table of the database.

    Args:
        item_name (str): The name of the item involved in the transaction.
        transaction_type (str): Either 'stock_orders' or 'sales'.
        quantity (int): Number of units involved in the transaction.
        price (float): Total price of the transaction.
        date (str or datetime): Date of the transaction in ISO 8601 format.

    Returns:
        int: The ID of the newly inserted transaction.

    Raises:
        ValueError: If `transaction_type` is not 'stock_orders' or 'sales'.
        Exception: For other database or execution errors.
    """
    try:
        # Convert datetime to ISO string if necessary
        date_str = date.isoformat() if isinstance(date, datetime) else date

        # Validate transaction type
        if transaction_type not in {"stock_orders", "sales"}:
            raise ValueError("Transaction type must be 'stock_orders' or 'sales'")

        # Prepare transaction record as a single-row DataFrame
        transaction = pd.DataFrame([{
            "item_name": item_name,
            "transaction_type": transaction_type,
            "units": quantity,
            "price": price,
            "transaction_date": date_str,
        }])

        # Insert the record into the database
        transaction.to_sql("transactions", db_engine, if_exists="append", index=False)

        # Fetch and return the ID of the inserted row
        result = pd.read_sql("SELECT last_insert_rowid() as id", db_engine)
        return int(result.iloc[0]["id"])

    except Exception as e:
        print(f"Error creating transaction: {e}")
        raise

def get_all_inventory(as_of_date: str) -> Dict[str, int]:
    """
    Retrieve a snapshot of available inventory as of a specific date.

    This function calculates the net quantity of each item by summing 
    all stock orders and subtracting all sales up to and including the given date.

    Only items with positive stock are included in the result.

    Args:
        as_of_date (str): ISO-formatted date string (YYYY-MM-DD) representing the inventory cutoff.

    Returns:
        Dict[str, int]: A dictionary mapping item names to their current stock levels.
    """
    # SQL query to compute stock levels per item as of the given date
    query = """
        SELECT
            item_name,
            SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END) as stock
        FROM transactions
        WHERE item_name IS NOT NULL
        AND transaction_date <= :as_of_date
        GROUP BY item_name
        HAVING stock > 0
    """

    # Execute the query with the date parameter
    result = pd.read_sql(query, db_engine, params={"as_of_date": as_of_date})

    # Convert the result into a dictionary {item_name: stock}
    return dict(zip(result["item_name"], result["stock"]))

def get_stock_level(item_name: str, as_of_date: Union[str, datetime]) -> pd.DataFrame:
    """
    Retrieve the stock level of a specific item as of a given date.

    This function calculates the net stock by summing all 'stock_orders' and 
    subtracting all 'sales' transactions for the specified item up to the given date.

    Args:
        item_name (str): The name of the item to look up.
        as_of_date (str or datetime): The cutoff date (inclusive) for calculating stock.

    Returns:
        pd.DataFrame: A single-row DataFrame with columns 'item_name' and 'current_stock'.
    """
    # Convert date to ISO string format if it's a datetime object
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # SQL query to compute net stock level for the item
    stock_query = """
        SELECT
            item_name,
            COALESCE(SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END), 0) AS current_stock
        FROM transactions
        WHERE item_name = :item_name
        AND transaction_date <= :as_of_date
    """

    # Execute query and return result as a DataFrame
    return pd.read_sql(
        stock_query,
        db_engine,
        params={"item_name": item_name, "as_of_date": as_of_date},
    )

def get_supplier_delivery_date(input_date_str: str, quantity: int) -> str:
    """
    Estimate the supplier delivery date based on the requested order quantity and a starting date.

    Delivery lead time increases with order size:
        - ≤10 units: same day
        - 11–100 units: 1 day
        - 101–1000 units: 4 days
        - >1000 units: 7 days

    Args:
        input_date_str (str): The starting date in ISO format (YYYY-MM-DD).
        quantity (int): The number of units in the order.

    Returns:
        str: Estimated delivery date in ISO format (YYYY-MM-DD).
    """
    # Debug log (comment out in production if needed)
    print(f"FUNC (get_supplier_delivery_date): Calculating for qty {quantity} from date string '{input_date_str}'")

    # Attempt to parse the input date
    try:
        input_date_dt = datetime.fromisoformat(input_date_str.split("T")[0])
    except (ValueError, TypeError):
        # Fallback to current date on format error
        print(f"WARN (get_supplier_delivery_date): Invalid date format '{input_date_str}', using today as base.")
        input_date_dt = datetime.now()

    # Determine delivery delay based on quantity
    if quantity <= 10:
        days = 0
    elif quantity <= 100:
        days = 1
    elif quantity <= 1000:
        days = 4
    else:
        days = 7

    # Add delivery days to the starting date
    delivery_date_dt = input_date_dt + timedelta(days=days)

    # Return formatted delivery date
    return delivery_date_dt.strftime("%Y-%m-%d")

def get_cash_balance(as_of_date: Union[str, datetime]) -> float:
    """
    Calculate the current cash balance as of a specified date.

    The balance is computed by subtracting total stock purchase costs ('stock_orders')
    from total revenue ('sales') recorded in the transactions table up to the given date.

    Args:
        as_of_date (str or datetime): The cutoff date (inclusive) in ISO format or as a datetime object.

    Returns:
        float: Net cash balance as of the given date. Returns 0.0 if no transactions exist or an error occurs.
    """
    try:
        # Convert date to ISO format if it's a datetime object
        if isinstance(as_of_date, datetime):
            as_of_date = as_of_date.isoformat()

        # Query all transactions on or before the specified date
        transactions = pd.read_sql(
            "SELECT * FROM transactions WHERE transaction_date <= :as_of_date",
            db_engine,
            params={"as_of_date": as_of_date},
        )

        # Compute the difference between sales and stock purchases
        if not transactions.empty:
            total_sales = transactions.loc[transactions["transaction_type"] == "sales", "price"].sum()
            total_purchases = transactions.loc[transactions["transaction_type"] == "stock_orders", "price"].sum()
            return float(total_sales - total_purchases)

        return 0.0

    except Exception as e:
        print(f"Error getting cash balance: {e}")
        return 0.0


def generate_financial_report(as_of_date: Union[str, datetime]) -> Dict:
    """
    Generate a complete financial report for the company as of a specific date.

    This includes:
    - Cash balance
    - Inventory valuation
    - Combined asset total
    - Itemized inventory breakdown
    - Top 5 best-selling products

    Args:
        as_of_date (str or datetime): The date (inclusive) for which to generate the report.

    Returns:
        Dict: A dictionary containing the financial report fields:
            - 'as_of_date': The date of the report
            - 'cash_balance': Total cash available
            - 'inventory_value': Total value of inventory
            - 'total_assets': Combined cash and inventory value
            - 'inventory_summary': List of items with stock and valuation details
            - 'top_selling_products': List of top 5 products by revenue
    """
    # Normalize date input
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # Get current cash balance
    cash = get_cash_balance(as_of_date)

    # Get current inventory snapshot
    inventory_df = pd.read_sql("SELECT * FROM inventory", db_engine)
    inventory_value = 0.0
    inventory_summary = []

    # Compute total inventory value and summary by item
    for _, item in inventory_df.iterrows():
        stock_info = get_stock_level(item["item_name"], as_of_date)
        stock = stock_info["current_stock"].iloc[0]
        item_value = stock * item["unit_price"]
        inventory_value += item_value

        inventory_summary.append({
            "item_name": item["item_name"],
            "stock": stock,
            "unit_price": item["unit_price"],
            "value": item_value,
        })

    # Identify top-selling products by revenue
    top_sales_query = """
        SELECT item_name, SUM(units) as total_units, SUM(price) as total_revenue
        FROM transactions
        WHERE transaction_type = 'sales' AND transaction_date <= :date
        GROUP BY item_name
        ORDER BY total_revenue DESC
        LIMIT 5
    """
    top_sales = pd.read_sql(top_sales_query, db_engine, params={"date": as_of_date})
    top_selling_products = top_sales.to_dict(orient="records")

    return {
        "as_of_date": as_of_date,
        "cash_balance": cash,
        "inventory_value": inventory_value,
        "total_assets": cash + inventory_value,
        "inventory_summary": inventory_summary,
        "top_selling_products": top_selling_products,
    }


def search_quote_history(search_terms: List[str], limit: int = 5) -> List[Dict]:
    """
    Retrieve a list of historical quotes that match any of the provided search terms.

    The function searches both the original customer request (from `quote_requests`) and
    the explanation for the quote (from `quotes`) for each keyword. Results are sorted by
    most recent order date and limited by the `limit` parameter.

    Args:
        search_terms (List[str]): List of terms to match against customer requests and explanations.
        limit (int, optional): Maximum number of quote records to return. Default is 5.

    Returns:
        List[Dict]: A list of matching quotes, each represented as a dictionary with fields:
            - original_request
            - total_amount
            - quote_explanation
            - job_type
            - order_size
            - event_type
            - order_date
    """
    conditions = []
    params = {}

    # Build SQL WHERE clause using LIKE filters for each search term
    for i, term in enumerate(search_terms):
        param_name = f"term_{i}"
        conditions.append(
            f"(LOWER(qr.response) LIKE :{param_name} OR "
            f"LOWER(q.quote_explanation) LIKE :{param_name})"
        )
        params[param_name] = f"%{term.lower()}%"

    # Combine conditions; fallback to always-true if no terms provided
    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # Final SQL query to join quotes with quote_requests
    query = f"""
        SELECT
            qr.response AS original_request,
            q.total_amount,
            q.quote_explanation,
            q.job_type,
            q.order_size,
            q.event_type,
            q.order_date
        FROM quotes q
        JOIN quote_requests qr ON q.request_id = qr.id
        WHERE {where_clause}
        ORDER BY q.order_date DESC
        LIMIT {limit}
    """

    # Execute parameterized query
    with db_engine.connect() as conn:
        result = conn.execute(text(query), params)
        return [dict(row._mapping) for row in result]

########################
########################
########################
# YOUR MULTI AGENT STARTS HERE
########################
########################
########################

import json
import re
import uuid
from dataclasses import dataclass, field

from smolagents import OpenAIServerModel, ToolCallingAgent, tool
from smolagents.monitoring import LogLevel

dotenv.load_dotenv()

CATALOG_PRICES = {item["item_name"]: float(item["unit_price"]) for item in paper_supplies}

UNIT_MULTIPLIERS = {"sheet": 1, "unit": 1, "piece": 1, "roll": 1, "ream": 500}
UNDEFINED_PACK_UNITS = {"packet", "pack", "box"}
FAR_FUTURE = "9999-12-31"


@dataclass
class LineItem:
    line_no: int
    quantity: int
    unit: str
    requested_name: str
    catalog_item: Optional[str] = None
    catalog_quantity: int = 0
    unverified: List[str] = field(default_factory=list)
    assumptions: List[str] = field(default_factory=list)
    # pending, available, unsupported, late, out_of_stock
    status: str = "pending"
    reason: str = ""
    unit_price: float = 0.0
    line_total: float = 0.0
    restock_quantity: int = 0
    restock_arrival: Optional[str] = None

    def describe_request(self) -> str:
        unit = f" {self.unit}{'s' if self.quantity != 1 else ''} of" if self.unit else ""
        return f'{self.quantity:,}{unit} "{self.requested_name}"'


@dataclass
class Case:
    case_id: str
    request_text: str
    order_date: str = ""
    deadline: str = ""
    deadline_assumed: bool = False
    lines: List[LineItem] = field(default_factory=list)
    stage: str = "new"
    subtotal: float = 0.0
    discount_rate: float = 0.0
    total: float = 0.0
    history_matches: int = 0
    errors: List[str] = field(default_factory=list)
    fulfillment_date: Optional[str] = None
    report: Optional[dict] = None
    response: Optional[str] = None

    @property
    def available_lines(self) -> List[LineItem]:
        return [line for line in self.lines if line.status == "available"]

    @property
    def unavailable_lines(self) -> List[LineItem]:
        return [line for line in self.lines if line.status not in ("available", "pending")]


CASES: Dict[str, Case] = {}

STAGE_ORDER = ["new", "parsed", "assessed", "quoted", "fulfilled", "reported", "responded"]


def _get_case(case_id: str, required_stage: str) -> Case:
    # the LLM sometimes mangles the id, fall back to the current case
    match = re.search(r"[0-9a-f]{8}", str(case_id).lower())
    case = CASES.get(match.group(0)) if match else None
    if case is None and CURRENT_CASE_ID in CASES:
        case = CASES[CURRENT_CASE_ID]
        case.errors.append(f"unrecognised case_id {case_id!r}; used current case")
    if case is None:
        raise ValueError(f"Unknown case_id '{case_id}'.")
    if STAGE_ORDER.index(case.stage) < STAGE_ORDER.index(required_stage):
        message = (
            f"Case {case.case_id} is at stage '{case.stage}', but this step needs "
            f"stage '{required_stage}'. Run the earlier steps first."
        )
        case.errors.append(message)
        raise ValueError(message)
    return case


def _already_done(case: Case, required_stage: str) -> Optional[str]:
    if case.stage == required_stage:
        return None
    hint = NEXT_STEP_HINT.get(case.stage, "return the composed response")
    return (f"This step was already completed for case_id {case.case_id} "
            f"(current stage '{case.stage}'). Do not repeat it; next: {hint}.")


########################
# Tools wrapping the starter helper functions
########################


@tool
def inventory_snapshot_tool(as_of_date: str) -> Dict[str, int]:
    """Return positive inventory by item using the starter inventory helper.

    Args:
        as_of_date: Inclusive ISO date for the inventory snapshot.
    """
    return get_all_inventory(as_of_date)


@tool
def item_stock_tool(item_name: str, as_of_date: str) -> int:
    """Return one item's stock using the starter stock-level helper.

    Args:
        item_name: Exact catalog item name.
        as_of_date: Inclusive ISO date for the stock lookup.
    """
    return int(get_stock_level(item_name, as_of_date)["current_stock"].iloc[0])


@tool
def supplier_delivery_tool(input_date: str, quantity: int) -> str:
    """Estimate supplier delivery using the starter delivery-date helper.

    Args:
        input_date: ISO date on which the supplier order is placed.
        quantity: Number of units ordered.
    """
    return get_supplier_delivery_date(input_date, quantity)


@tool
def cash_balance_tool(as_of_date: str) -> float:
    """Return cash available using the starter cash-balance helper.

    Args:
        as_of_date: Inclusive ISO date for the cash calculation.
    """
    return float(get_cash_balance(as_of_date))


@tool
def financial_report_tool(as_of_date: str) -> Dict:
    """Return the global financial report using the starter report helper.

    Args:
        as_of_date: Inclusive ISO date for the report.
    """
    return generate_financial_report(as_of_date)


@tool
def quote_history_tool(search_terms: List[str], limit: int = 5) -> List[Dict]:
    """Find comparable quotes using the starter quote-history helper.

    Args:
        search_terms: Customer terms to match in prior requests and explanations.
        limit: Maximum number of historical quotes to return.
    """
    return search_quote_history(search_terms, limit)


@tool
def transaction_tool(
    item_name: str,
    transaction_type: str,
    quantity: int,
    price: float,
    date: str,
) -> int:
    """Record a sale or supplier purchase using the starter transaction helper.

    Args:
        item_name: Exact catalog item name.
        transaction_type: Either 'sales' or 'stock_orders'.
        quantity: Number of units in the transaction.
        price: Total transaction price.
        date: ISO date of the transaction.
    """
    return create_transaction(item_name, transaction_type, quantity, price, date)


########################
# Request parsing and catalog matching
########################

MONTH_DATE = r"[A-Z][a-z]+ \d{1,2}, \d{4}"
DEADLINE_RE = re.compile(
    rf"\b(?:by|before|no later than|needed by|deliver(?:ed)? by)\s+({MONTH_DATE})",
    flags=re.IGNORECASE,
)
SIZE_RE = re.compile(
    r"\b(a[0-9])\b"
    r"|(\d+(?:\.\d+)?)\s*(?:\"|''|in(?:ch(?:es)?)?)?\s*x\s*(\d+(?:\.\d+)?)\s*(?:\"|''|in(?:ch(?:es)?)?)?",
    flags=re.IGNORECASE,
)
UNIT_WORDS = r"sheets?|reams?|rolls?|boxes|box|packets?|packs?|units?|pieces?"
ITEM_END = r"(?=\s+and\s+\d|\s+along with\b|\s+for\b|\s+by\b|\s+-\s|\s*[,\n;]|\.(?!\d)|$)"
LINE_RE = re.compile(
    rf"(?<![\w.%\-])(\d[\d,]*)\s+"
    rf"(?:({UNIT_WORDS})\s+of\s+([A-Za-z0-9\"][^,\n;]*?)|(?!(?:{UNIT_WORDS})\b)([A-Za-z][^,\n;]*?))"
    rf"{ITEM_END}",
    flags=re.IGNORECASE,
)

# not substituted, line is rejected
MATERIAL_WORDS = {"recycled", "biodegradable", "eco-friendly", "compostable", "100%"}
# matched, but listed as not confirmed in the response
SOFT_WORDS = {
    "high-quality", "quality", "sturdy", "heavy", "heavyweight", "white", "colorful",
    "colourful", "assorted", "various", "colors", "colours", "bright", "premium",
}
FILLER_WORDS = {"size", "sized", "standard", "in", "of", "the", "a", "an", "for", "signage"}

NAME_ALIASES = {
    "paper": "A4 paper",
    "printer paper": "A4 paper",
    "printing paper": "A4 paper",
    "copy paper": "A4 paper",
    "streamers": "Party streamers",
    "washi tape": "Decorative adhesive tape (washi tape)",
    "decorative washi tape": "Decorative adhesive tape (washi tape)",
    "napkins": "Paper napkins",
    "table napkins": "Paper napkins",
    "cups": "Paper cups",
    "plates": "Paper plates",
    "folders": "Presentation folders",
}
GENERIC_SHEET_ALIASES = {"paper", "printer paper", "printing paper", "copy paper"}


def _catalog_index() -> Dict[str, tuple]:
    index = {}
    for name in CATALOG_PRICES:
        lowered = name.lower()
        size = None
        size_match = SIZE_RE.search(lowered)
        if size_match:
            size = _size_token(size_match)
        base = re.sub(r"\([^)]*\)", "", lowered)
        base = SIZE_RE.sub("", base)
        base = re.sub(r"\s+", " ", base).strip()
        index[base] = (name, size)
        index[lowered] = (name, size)
    return index


def _size_token(match: re.Match) -> str:
    if match.group(1):
        return match.group(1).lower()
    return f"{float(match.group(2)):g}x{float(match.group(3)):g}"


CATALOG_INDEX = _catalog_index()


def _singular(phrase: str) -> str:
    return " ".join(word[:-1] if word.endswith("s") and not word.endswith("ss") else word
                    for word in phrase.split())


def _lookup(base: str) -> Optional[tuple]:
    for candidate in (base, _singular(base)):
        if candidate in NAME_ALIASES:
            name = NAME_ALIASES[candidate]
            return name, CATALOG_INDEX[name.lower()][1], candidate in GENERIC_SHEET_ALIASES
        if candidate in CATALOG_INDEX:
            name, size = CATALOG_INDEX[candidate]
            return name, size, False
    return None


@dataclass
class MatchResult:
    catalog_item: Optional[str]
    matched: bool
    reason: str = ""
    unverified: List[str] = field(default_factory=list)
    assumptions: List[str] = field(default_factory=list)


def _attribute_phrases(words: List[str]) -> List[str]:
    phrases: List[str] = []
    for word in words:
        if word not in SOFT_WORDS:
            continue
        if word in {"colors", "colours"} and phrases and phrases[-1] in {"assorted", "various", "bright"}:
            phrases[-1] = f"{phrases[-1]} {word}"
        else:
            phrases.append(word)
    return list(dict.fromkeys(phrases))


def match_catalog_item(requested_name: str) -> MatchResult:
    text = requested_name.lower().replace("\u201d", '"').replace("\u201c", '"')
    descriptors = " ".join(re.findall(r"\(([^)]*)\)", text))
    text = re.sub(r"\([^)]*\)", " ", text)
    full = f"{text} {descriptors}"

    sizes = [_size_token(m) for m in SIZE_RE.finditer(full)]
    requested_size = sizes[0] if sizes else None
    words = re.findall(r"[a-z0-9%][a-z0-9%\-]*", SIZE_RE.sub(" ", text))
    descriptor_words = re.findall(r"[a-z0-9%][a-z0-9%\-]*", SIZE_RE.sub(" ", descriptors))

    soft = _attribute_phrases(words) + _attribute_phrases(descriptor_words)
    materials = [w for w in words + descriptor_words if w in MATERIAL_WORDS]
    core = [w for w in words if w not in SOFT_WORDS and w not in FILLER_WORDS]
    base_with_material = " ".join(core)
    base_without_material = " ".join(w for w in core if w not in MATERIAL_WORDS)

    found = _lookup(base_with_material)
    if found is None and materials:
        plain = _lookup(base_without_material)
        if plain is not None and not all(m in plain[0].lower() for m in materials):
            return MatchResult(None, False, (
                f"we do not stock a {' '.join(materials)} version; our catalog item "
                f"'{plain[0]}' does not meet that specification"
            ))
    if found is None:
        return MatchResult(None, False, "this product is not in our catalog")

    catalog_name, catalog_size, generic_sheet = found
    result = MatchResult(catalog_name, True)
    if requested_size:
        if catalog_size and requested_size != catalog_size:
            return MatchResult(None, False, (
                f"size {requested_size.upper()} is not offered; the closest catalog item "
                f"'{catalog_name}' is a different size"
            ))
        if not catalog_size and requested_size != "a4":
            return MatchResult(None, False, (
                f"size {requested_size.upper()} is not offered for '{catalog_name}'; "
                f"only our standard sheet is available"
            ))
        if not catalog_size:
            result.unverified.append("A4 size (the catalog lists this item without a size)")
    elif generic_sheet:
        result.assumptions.append("no size was given, so standard A4 sheets were quoted")
    if materials:
        missing = [m for m in materials if m not in catalog_name.lower()]
        if missing:
            return MatchResult(None, False, (
                f"we do not stock a {' '.join(missing)} version of '{catalog_name}'"
            ))
    result.unverified.extend(soft)
    return result


def parse_line_items(request: str) -> List[LineItem]:
    text = re.sub(r"\(Date of request:.*?\)", "", request, flags=re.IGNORECASE)
    text = DEADLINE_RE.sub("", text)
    text = re.sub(MONTH_DATE, "", text)
    text = text.replace("”", '"').replace("“", '"')
    # "high-quality, recycled cardstock" is one item
    text = re.sub(
        r",\s+(?=(?:recycled|assorted|various|white|colored|biodegradable|glossy|matte)\b)",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    lines = []
    for match in LINE_RE.finditer(text):
        quantity = int(match.group(1).replace(",", ""))
        unit = (match.group(2) or "").lower()
        unit = {"boxes": "box"}.get(unit, unit.rstrip("s") if unit else "")
        name = match.group(3) or match.group(4)
        name = re.sub(r"\s+", " ", name).strip(" -")
        if quantity > 0 and name:
            lines.append(LineItem(len(lines) + 1, quantity, unit, name))
    return lines


########################
# Agent tools
########################


@tool
def parse_request_tool(case_id: str) -> str:
    """Orchestrator tool: parse the customer's request in a case into dated line items.

    Args:
        case_id: Identifier of the case file created for this customer request.
    """
    case = _get_case(case_id, "new")
    if (done := _already_done(case, "new")):
        return done
    date_match = re.search(r"Date of request:\s*(\d{4}-\d{2}-\d{2})", case.request_text)
    case.order_date = date_match.group(1) if date_match else datetime.now().strftime("%Y-%m-%d")
    deadline_match = DEADLINE_RE.search(case.request_text)
    if deadline_match:
        case.deadline = datetime.strptime(deadline_match.group(1), "%B %d, %Y").strftime("%Y-%m-%d")
    else:
        case.deadline = (datetime.strptime(case.order_date, "%Y-%m-%d") + timedelta(days=7)).strftime("%Y-%m-%d")
        case.deadline_assumed = True
    case.lines = parse_line_items(case.request_text)
    case.stage = "parsed"
    return json.dumps({
        "case_id": case.case_id,
        "order_date": case.order_date,
        "deadline": case.deadline,
        "deadline_assumed": case.deadline_assumed,
        "line_items": [line.describe_request() for line in case.lines],
    })


@tool
def assess_inventory_tool(case_id: str) -> str:
    """Inventory tool: match each line to the catalog, check stock and supplier lead times.

    Uses the starter stock, delivery-date and cash helpers. A shortage is covered by
    a supplier restock only if it arrives by the customer deadline and is affordable.

    Args:
        case_id: Identifier of the case file prepared by the orchestrator.
    """
    case = _get_case(case_id, "parsed")
    if (done := _already_done(case, "parsed")):
        return done
    cash_left = cash_balance_tool(case.order_date)
    reserved: Dict[str, int] = {}
    for line in case.lines:
        line.restock_quantity, line.restock_arrival = 0, None
        match = match_catalog_item(line.requested_name)
        line.catalog_item = match.catalog_item
        line.unverified, line.assumptions = list(match.unverified), list(match.assumptions)
        if not match.matched:
            line.status, line.reason = "unsupported", match.reason
            continue
        catalog_name = match.catalog_item
        if line.unit in UNDEFINED_PACK_UNITS:
            line.status = "unsupported"
            line.reason = (f"a '{line.unit}' has no defined size for {catalog_name}; "
                           f"please give the number of units")
            continue
        line.catalog_quantity = line.quantity * UNIT_MULTIPLIERS.get(line.unit, 1)
        if line.unit == "ream":
            line.assumptions.append("1 ream = 500 sheets")
        # min over today, deadline and FAR_FUTURE so stock already sold to a
        # later-dated order is not promised twice
        on_hand = min(
            item_stock_tool(catalog_name, case.order_date),
            item_stock_tool(catalog_name, case.deadline),
            item_stock_tool(catalog_name, FAR_FUTURE),
        ) - reserved.get(catalog_name, 0)
        on_hand = max(on_hand, 0)
        in_stock = f"only {on_hand:,} in stock" if on_hand else "none in stock"
        shortage = line.catalog_quantity - on_hand
        if shortage > 0:
            arrival = supplier_delivery_tool(case.order_date, shortage)
            cost = round(shortage * CATALOG_PRICES[catalog_name], 2)
            if arrival > case.deadline:
                line.status = "late"
                line.reason = (
                    f"{in_stock}; a supplier restock of {shortage:,} would "
                    f"arrive {arrival}, after your {case.deadline} deadline"
                )
                continue
            if cost > cash_left:
                line.status = "out_of_stock"
                line.reason = f"{in_stock} and a restock of {shortage:,} cannot be funded right now"
                continue
            cash_left -= cost
            line.restock_quantity, line.restock_arrival = shortage, arrival
        reserved[catalog_name] = reserved.get(catalog_name, 0) + line.catalog_quantity
        line.status = "available"
    case.stage = "assessed"
    return json.dumps([
        {
            "line": line.line_no,
            "requested": line.describe_request(),
            "catalog_item": line.catalog_item,
            "status": line.status,
            "reason": line.reason,
            "unverified_attributes": line.unverified,
            "restock": line.restock_quantity,
            "restock_arrival": line.restock_arrival,
        }
        for line in case.lines
    ])


@tool
def price_quote_tool(case_id: str) -> str:
    """Quote tool: price available lines from the catalog, apply bulk discounts, compare history.

    Discount tiers on total units: 500+ units 5%, 1000+ units 10%.

    Args:
        case_id: Identifier of the case file already assessed by the inventory agent.
    """
    case = _get_case(case_id, "assessed")
    if (done := _already_done(case, "assessed")):
        return done
    for line in case.available_lines:
        line.unit_price = CATALOG_PRICES[line.catalog_item]
        line.line_total = round(line.catalog_quantity * line.unit_price, 2)
    total_units = sum(line.catalog_quantity for line in case.available_lines)
    case.subtotal = round(sum(line.line_total for line in case.available_lines), 2)
    case.discount_rate = 0.10 if total_units >= 1000 else 0.05 if total_units >= 500 else 0.0
    case.total = round(case.subtotal * (1 - case.discount_rate), 2)
    terms = [line.catalog_item for line in case.available_lines] or [
        line.requested_name for line in case.lines
    ]
    case.history_matches = len(quote_history_tool(terms, limit=3))
    case.stage = "quoted"
    return json.dumps({
        "subtotal": case.subtotal,
        "discount_rate": case.discount_rate,
        "total": case.total,
        "similar_historical_quotes": case.history_matches,
    })


@tool
def fulfill_order_tool(case_id: str) -> str:
    """Fulfillment tool: record supplier restocks and sales for every available line.

    Writes to the database only through the starter create_transaction helper and
    refuses to run twice for the same case.

    Args:
        case_id: Identifier of a quoted case file.
    """
    case = _get_case(case_id, "quoted")
    if case.stage != "quoted":
        return f"Case {case_id} is already at stage '{case.stage}'; nothing recorded again."
    lines = case.available_lines
    if not lines:
        case.stage = "fulfilled"
        return "No available line items; no transactions recorded."
    case.fulfillment_date = max(
        [line.restock_arrival for line in lines if line.restock_arrival] + [case.order_date]
    )
    for line in lines:
        if line.restock_quantity:
            transaction_tool(
                line.catalog_item, "stock_orders", line.restock_quantity,
                round(line.restock_quantity * line.unit_price, 2), line.restock_arrival,
            )
    revenues = [round(line.line_total * (1 - case.discount_rate), 2) for line in lines]
    revenues[-1] = round(case.total - sum(revenues[:-1]), 2)
    for line, revenue in zip(lines, revenues):
        transaction_tool(line.catalog_item, "sales", line.catalog_quantity, revenue, case.fulfillment_date)
    case.stage = "fulfilled"
    return json.dumps({"sales_recorded": len(lines), "fulfillment_date": case.fulfillment_date})


@tool
def business_status_tool(case_id: str) -> str:
    """Reporting tool: produce the post-order cash, inventory and financial health report.

    Args:
        case_id: Identifier of a fulfilled case file.
    """
    case = _get_case(case_id, "fulfilled")
    if (done := _already_done(case, "fulfilled")):
        return done
    as_of = case.fulfillment_date or case.order_date
    report = financial_report_tool(as_of)
    case.report = {
        "as_of": as_of,
        "cash_balance": round(float(report["cash_balance"]), 2),
        "inventory_value": round(float(report["inventory_value"]), 2),
        "total_assets": round(float(report["total_assets"]), 2),
    }
    case.stage = "reported"
    return json.dumps(case.report)


@tool
def compose_response_tool(case_id: str) -> str:
    """Orchestrator tool: build the final customer-facing response for a reported case.

    Args:
        case_id: Identifier of a case that has been fulfilled and reported.
    """
    case = _get_case(case_id, "reported")
    if case.stage == "responded" and case.response:
        return case.response
    available, unavailable = case.available_lines, case.unavailable_lines
    if available and not unavailable:
        status = "FULFILLED: all requested lines are booked"
    elif available:
        status = (f"PARTIALLY FULFILLED: {len(available)} of {len(case.lines)} requested lines "
                  f"are booked; {len(unavailable)} "
                  f"{'is' if len(unavailable) == 1 else 'are'} not")
    else:
        status = "UNFULFILLED: order not booked, nothing charged"

    deadline_note = " (assumed, as no date was given)" if case.deadline_assumed else ""
    parts = [f"{status}.",
             f"Request date {case.order_date}; requested delivery by {case.deadline}{deadline_note}."]
    if not case.lines:
        parts.append("We could not find any item with a quantity in your request; "
                     "please list each product with the quantity you need.")

    def heading(title: str, lines: List[LineItem]) -> None:
        if lines:
            parts.append(f"{title}:")
            for line in lines:
                parts.append(f"- Line {line.line_no}: {line.describe_request()}: {line.reason}.")

    if available:
        parts.append("Booked (available):")
        for line in available:
            text = (f"- Line {line.line_no}: {line.describe_request()} -> "
                    f"{line.catalog_quantity:,} x {line.catalog_item} at ${line.unit_price:,.2f} "
                    f"= ${line.line_total:,.2f}.")
            if line.assumptions:
                text += " Assumed: " + "; ".join(line.assumptions) + "."
            if line.unverified:
                text += (" Not confirmed by our catalog: " + ", ".join(line.unverified)
                         + ". Our catalog item is the generic version; tell us if any of these is essential.")
            parts.append(text)
    heading("Cannot be delivered by your deadline (late)", [l for l in unavailable if l.status == "late"])
    heading("Out of stock (cannot be restocked)", [l for l in unavailable if l.status == "out_of_stock"])
    heading("Not available (product or specification not offered)",
            [l for l in unavailable if l.status == "unsupported"])

    if available:
        if case.discount_rate:
            discount = (f"bulk discount {case.discount_rate:.0%} for "
                        f"{sum(l.catalog_quantity for l in available):,} units "
                        f"(-${case.subtotal - case.total:,.2f})")
        else:
            discount = "no bulk discount (5% applies from 500 units, 10% from 1,000 units)"
        scope = ("" if not unavailable else
                 f" This price covers only the booked line(s) "
                 f"{', '.join(str(l.line_no) for l in available)}, not the full request; "
                 f"the other lines were not priced or charged.")
        parts.append(f"Price: subtotal ${case.subtotal:,.2f}; {discount}; "
                     f"total charged ${case.total:,.2f}.{scope}")
        parts.append(f"Booked items will be ready for delivery on {case.fulfillment_date}, "
                     f"on or before your requested date.")
        if unavailable:
            parts.append("We are happy to quote alternatives or a later delivery date for the other lines.")
    else:
        parts.append("We are happy to quote catalog alternatives or a later delivery date.")
    if case.history_matches and available:
        parts.append(f"Pricing was checked against {case.history_matches} similar past quote(s).")
    case.response = "\n".join(parts)
    case.stage = "responded"
    return case.response


########################
# Agents
########################

ORCHESTRATOR_INSTRUCTIONS = """You are the Orchestrator of Munder Difflin's paper sales team.
For the case_id you are given, run this exact sequence, one step at a time:
1. Call parse_request_tool(case_id).
2. Delegate to inventory_agent with a task containing the case_id.
3. Delegate to quote_agent with a task containing the case_id.
4. Delegate to fulfillment_agent with a task containing the case_id (it records only confirmed lines; call it even if nothing is available).
5. Delegate to reporting_agent with a task containing the case_id.
6. Call compose_response_tool(case_id) and return its text unchanged with final_answer.
Never invent prices, stock levels, or dates; they come only from tools and agents."""

INVENTORY_INSTRUCTIONS = """You are the Inventory agent. Given a case_id, call assess_inventory_tool(case_id) once.
Use the other stock, delivery or cash tools only if assess_inventory_tool returns an error.
Then immediately call final_answer with a one-sentence summary of the tool result."""

QUOTE_INSTRUCTIONS = """You are the Quote agent. Given a case_id, call price_quote_tool(case_id) once
(it already consults quote history). Then immediately call final_answer with the subtotal,
discount and total exactly as the tool returned them."""

FULFILLMENT_INSTRUCTIONS = """You are the Fulfillment agent. Given a case_id, call fulfill_order_tool(case_id) exactly once.
Then immediately call final_answer with a one-sentence summary of the tool result."""

REPORTING_INSTRUCTIONS = """You are the Reporting agent. Given a case_id, call business_status_tool(case_id) once.
Then immediately call final_answer with the cash balance, inventory value and total assets it returned."""


def build_model() -> OpenAIServerModel:
    return OpenAIServerModel(
        model_id=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        api_base=os.getenv("OPENAI_API_BASE", "https://openai.vocareum.com/v1"),
        api_key=os.getenv("UDACITY_OPENAI_API_KEY"),
        temperature=0,
        parallel_tool_calls=False,
    )


NEXT_STEP_HINT = {
    "new": "call parse_request_tool",
    "parsed": "delegate to inventory_agent",
    "assessed": "delegate to quote_agent",
    "quoted": "delegate to fulfillment_agent",
    "fulfilled": "delegate to reporting_agent",
    "reported": "call compose_response_tool",
}
CURRENT_CASE_ID: Optional[str] = None


def response_composed_check(final_answer, memory, agent=None) -> bool:
    case = CASES.get(CURRENT_CASE_ID or "")
    if case is None or case.stage == "responded":
        return True
    raise ValueError(
        f"The workflow for case_id {case.case_id} is not finished (stage '{case.stage}'). "
        f"Next you must {NEXT_STEP_HINT[case.stage]}, one step at a time, then return "
        f"the text of compose_response_tool."
    )


def build_agent_team(model=None) -> ToolCallingAgent:
    model = model or build_model()
    common = {"model": model, "max_steps": 4, "verbosity_level": LogLevel.OFF,
              "max_tool_threads": 1}
    inventory_agent = ToolCallingAgent(
        tools=[assess_inventory_tool, item_stock_tool, inventory_snapshot_tool,
               supplier_delivery_tool, cash_balance_tool],
        name="inventory_agent",
        description="Checks catalog match, stock levels and supplier lead times for a case. Pass the case_id.",
        instructions=INVENTORY_INSTRUCTIONS,
        **common,
    )
    quote_agent = ToolCallingAgent(
        tools=[price_quote_tool, quote_history_tool],
        name="quote_agent",
        description="Prices the available lines of a case with bulk discounts and quote history. Pass the case_id.",
        instructions=QUOTE_INSTRUCTIONS,
        **common,
    )
    fulfillment_agent = ToolCallingAgent(
        tools=[fulfill_order_tool],
        name="fulfillment_agent",
        description="Records supplier restocks and sales transactions for a quoted case. Pass the case_id.",
        instructions=FULFILLMENT_INSTRUCTIONS,
        **common,
    )
    reporting_agent = ToolCallingAgent(
        tools=[business_status_tool, financial_report_tool, cash_balance_tool],
        name="reporting_agent",
        description="Reports cash, inventory value and total assets after a case is fulfilled. Pass the case_id.",
        instructions=REPORTING_INSTRUCTIONS,
        **common,
    )
    return ToolCallingAgent(
        tools=[parse_request_tool, compose_response_tool],
        managed_agents=[inventory_agent, quote_agent, fulfillment_agent, reporting_agent],
        name="orchestrator",
        description="Coordinates the Munder Difflin sales workflow.",
        instructions=ORCHESTRATOR_INSTRUCTIONS,
        model=model,
        max_steps=12,
        verbosity_level=LogLevel.OFF,
        max_tool_threads=1,
        final_answer_checks=[response_composed_check],
    )


ORCHESTRATOR: Optional[ToolCallingAgent] = None


def call_multi_agent_system(request: str) -> str:
    global ORCHESTRATOR, CURRENT_CASE_ID
    if ORCHESTRATOR is None:
        ORCHESTRATOR = build_agent_team()
    case_id = uuid.uuid4().hex[:8]
    CASES[case_id] = Case(case_id=case_id, request_text=request)
    CURRENT_CASE_ID = case_id
    try:
        ORCHESTRATOR.run(
            f"case_id: {case_id}\nCustomer request:\n{request}\n"
            "Process this case end to end, one step at a time, and return the "
            "composed customer response."
        )
    except Exception as error:
        print(f"Orchestrator error for case {case_id}: {error}")
    case = CASES[case_id]
    if case.response:
        return case.response
    print(f"Case {case_id} stopped at stage '{case.stage}' without a composed response. "
          f"Tool errors: {case.errors or 'none'}")
    booked = STAGE_ORDER.index(case.stage) >= STAGE_ORDER.index("fulfilled") and case.available_lines
    return (
        "PROCESSING INCOMPLETE: we could not finish processing your request automatically. "
        + ("Your available items were booked; " if booked else "Nothing was booked or charged; ")
        + "a team member will contact you with a complete confirmation."
    )


# Run your test scenarios by writing them here. Make sure to keep track of them.

def run_test_scenarios():

    print("Initializing Database...")
    init_database(db_engine)
    try:
        quote_requests_sample = pd.read_csv("quote_requests_sample.csv")
        quote_requests_sample["request_date"] = [
            datetime.strptime(str(value), "%m/%d/%y").strftime("%Y-%m-%d")
            for value in quote_requests_sample["request_date"]
        ]
        quote_requests_sample = quote_requests_sample.sort_values("request_date", kind="stable")
    except Exception as e:
        print(f"FATAL: Error loading test data: {e}")
        return

    # Get initial state
    initial_date = quote_requests_sample["request_date"].min()
    report = generate_financial_report(initial_date)
    current_cash = report["cash_balance"]
    current_inventory = report["inventory_value"]

    ############
    ############
    ############
    # INITIALIZE YOUR MULTI AGENT SYSTEM HERE
    ############
    ############
    ############

    global ORCHESTRATOR
    if ORCHESTRATOR is None:
        ORCHESTRATOR = build_agent_team()

    results = []
    for idx, row in quote_requests_sample.iterrows():
        request_date = row["request_date"]

        print(f"\n=== Request {idx+1} ===")
        print(f"Context: {row['job']} organizing {row['event']}")
        print(f"Request Date: {request_date}")
        print(f"Cash Balance: ${current_cash:.2f}")
        print(f"Inventory Value: ${current_inventory:.2f}")

        # Process request
        request_with_date = f"{row['request']} (Date of request: {request_date})"

        ############
        ############
        ############
        # USE YOUR MULTI AGENT SYSTEM TO HANDLE THE REQUEST
        ############
        ############
        ############

        started = time.perf_counter()
        response = call_multi_agent_system(request_with_date)
        print(f"Agent time: {time.perf_counter() - started:.1f}s")

        # Update state
        report = generate_financial_report(request_date)
        current_cash = round(float(report["cash_balance"]), 2)
        current_inventory = round(float(report["inventory_value"]), 2)

        print(f"Response: {response}")
        print(f"Updated Cash: ${current_cash:.2f}")
        print(f"Updated Inventory: ${current_inventory:.2f}")

        results.append(
            {
                "request_id": idx + 1,
                "request_date": request_date,
                "cash_balance": current_cash,
                "inventory_value": current_inventory,
                "response": response,
            }
        )

        time.sleep(1)

    # Final report
    final_date = quote_requests_sample["request_date"].max()
    final_report = generate_financial_report(final_date)
    print("\n===== FINAL FINANCIAL REPORT =====")
    print(f"Final Cash: ${final_report['cash_balance']:.2f}")
    print(f"Final Inventory: ${final_report['inventory_value']:.2f}")

    # Save results
    pd.DataFrame(results).to_csv("test_results.csv", index=False)
    return results


if __name__ == "__main__":
    results = run_test_scenarios()
