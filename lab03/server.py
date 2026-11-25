"""Lab 3: MCP server for the community pharmacy's stock.

Read tools (percepts):  check_stock, search_items, list_expiring, quote_price
Write tool (action):    record_sale
Resource:               stock://summary
Prompt:                 restock_report

Every tool call is logged to evidence/tool_calls.jsonl (Step 5).

Run (from inside lab03/):
    python server.py                                         # stdio server
    npx @modelcontextprotocol/inspector python server.py     # test in the Inspector
"""
import csv
import functools
import json
import os
import time
from datetime import date, datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("pharmacy-stock", log_level="WARNING")
HERE = Path(__file__).parent
DATA = HERE / "data" / "pharmacy_stock.csv"
LOG = HERE / "evidence" / "tool_calls.jsonl"
FIELDS = ["item", "strength", "form", "quantity", "unit_price_ghs", "expiry_date"]


def load() -> list[dict]:
    with open(DATA, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(rows: list[dict]) -> None:
    tmp = DATA.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, DATA)                 # atomic: never leaves a half-written CSV


def _summary(result) -> str:
    if isinstance(result, list):
        names = ", ".join(f"{r['item']} {r['strength']}" for r in result[:3])
        more = " ..." if len(result) > 3 else ""
        return f"{len(result)} row(s)" + (f": {names}{more}" if result else "")
    if isinstance(result, dict):
        return str(result.get("message") or result)[:200]
    return str(result)[:200]


def logged(fn):
    """Step 5: append one JSON line per tool call (time, tool, args, result, duration)."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        summary = ""
        try:
            result = fn(*args, **kwargs)
            summary = _summary(result)
            return result
        except Exception as e:
            summary = f"ERROR: {e}"
            raise
        finally:
            LOG.parent.mkdir(exist_ok=True)
            entry = {"timestamp": datetime.now().isoformat(timespec="seconds"),
                     "tool": fn.__name__, "arguments": kwargs or list(args),
                     "result_summary": summary,
                     "duration_ms": round((time.perf_counter() - start) * 1000, 2)}
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
    return wrapper


def _match(rows, item, strength=""):
    rows = [r for r in rows if item.strip().lower() in r["item"].lower()]
    if strength:
        rows = [r for r in rows if strength.strip().lower() in r["strength"].lower()]
    return rows


# ---------------------------------------------------------------- read tools (percepts)

@mcp.tool()
@logged
def check_stock(item: str, strength: str = "") -> list[dict]:
    """Look up a medicine by name (and optionally strength) in the pharmacy's stock.

    Use this for "do we have X?" or "how many X are left?" questions.
    For "what does it cost?" questions use quote_price instead.
    item: part of the medicine name, e.g. "amoxicillin". strength: e.g. "500mg"; leave
    empty to see every strength. Returns matching rows with item, strength, form,
    quantity (packs in stock), unit_price_ghs and expiry_date. An empty list means
    the pharmacy does not stock it. quantity "0" means stocked but sold out.
    """
    return _match(load(), item, strength)


@mcp.tool()
@logged
def search_items(query: str) -> list[dict]:
    """Search the stock when you are not sure of the exact medicine name.

    Matches the query (case-insensitive) against item name, strength and form,
    e.g. "syrup", "inhaler", "artemether". Returns the matching stock rows.
    """
    q = query.strip().lower()
    return [r for r in load()
            if q in r["item"].lower() or q in r["strength"].lower() or q in r["form"].lower()]


@mcp.tool()
@logged
def list_expiring(days: int) -> list[dict]:
    """List items that expire within the next `days` days, soonest first.

    Also includes items that have ALREADY expired (days_left is negative); these must
    not be sold. Each row has item, strength, quantity, expiry_date, days_left, expired.
    """
    today = date.today()
    out = []
    for r in load():
        left = (date.fromisoformat(r["expiry_date"]) - today).days
        if left <= days:
            out.append({"item": r["item"], "strength": r["strength"],
                        "quantity": r["quantity"], "expiry_date": r["expiry_date"],
                        "days_left": left, "expired": left < 0})
    return sorted(out, key=lambda r: r["days_left"])


@mcp.tool()
@logged
def quote_price(item: str, strength: str, qty: int) -> dict:
    """Work out what `qty` packs of one item cost, WITHOUT selling anything.

    Use this for "what do 2 packs of X cost?" questions instead of doing the
    arithmetic yourself. strength may be "" if you don't know it; if several
    strengths or forms match, the result gives the total for each option.
    """
    rows = _match(load(), item, strength)
    if not rows:
        return {"ok": False, "message": f"We do not stock '{item} {strength}'."}
    if len(rows) > 1:
        options = [{"item": r["item"], "strength": r["strength"], "form": r["form"],
                    "qty": qty, "unit_price_ghs": float(r["unit_price_ghs"]),
                    "total_ghs": round(float(r["unit_price_ghs"]) * qty, 2)} for r in rows]
        text = "; ".join(f"{o['item']} {o['strength']} {o['form']}: GHS {o['total_ghs']:.2f}"
                         for o in options)
        return {"ok": False, "options": options,
                "message": f"Several items match. {qty} pack(s) would cost: {text}. "
                           f"Give the user these prices and ask which one they want."}
    r = rows[0]
    total = round(float(r["unit_price_ghs"]) * qty, 2)
    return {"ok": True, "item": r["item"], "strength": r["strength"], "qty": qty,
            "unit_price_ghs": float(r["unit_price_ghs"]), "total_ghs": total,
            "in_stock": int(r["quantity"]),
            "message": f"{qty} x {r['item']} {r['strength']} = GHS {total:.2f}"}


# ---------------------------------------------------------------- write tool (action)

@mcp.tool()
@logged
def record_sale(item: str, strength: str, qty: int) -> dict:
    """RECORD A SALE: permanently reduce the stock of one item by `qty` packs.

    This changes the stock file, so only call it when the user clearly says a sale
    has been made (e.g. "record a sale of 2 packs of paracetamol 500mg"). Never call
    it just to answer a question about price or availability.
    item and strength must identify exactly one stock row (e.g. "paracetamol", "500mg").
    qty must be a whole number of packs, 1 or more.
    The sale is refused, and nothing changes, if qty is not positive, the item is not
    found or is ambiguous, the item has expired, or there is not enough stock.
    Returns ok (true/false) and a message to relay to the user.
    """
    if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
        return {"ok": False, "message": f"Sale refused: quantity must be a whole number "
                                        f"of 1 or more (got {qty!r})."}
    rows = load()
    matches = _match(rows, item, strength)
    if not matches:
        return {"ok": False, "message": f"Sale refused: '{item} {strength}' is not in "
                                        f"the stock records."}
    if len(matches) > 1:
        options = ", ".join(f"{r['item']} {r['strength']}" for r in matches)
        return {"ok": False, "message": f"Sale refused: several items match ({options}). "
                                        f"Please give the exact strength."}
    row = matches[0]
    name = f"{row['item']} {row['strength']}"
    if date.fromisoformat(row["expiry_date"]) < date.today():
        return {"ok": False, "message": f"Sale refused: {name} expired on "
                                        f"{row['expiry_date']} and must not be sold."}
    have = int(row["quantity"])
    if qty > have:
        return {"ok": False, "message": f"Sale refused: only {have} pack(s) of {name} in "
                                        f"stock, but {qty} were requested."}
    row["quantity"] = str(have - qty)
    save(rows)
    total = round(float(row["unit_price_ghs"]) * qty, 2)
    return {"ok": True, "item": row["item"], "strength": row["strength"], "sold": qty,
            "remaining": have - qty, "total_ghs": total,
            "message": f"Sale recorded: {qty} x {name} for GHS {total:.2f}. "
                       f"{have - qty} pack(s) left."}


# ---------------------------------------------------------------- stretch: resource and prompt

@mcp.resource("stock://summary")
def stock_summary() -> str:
    """One line per item: the whole stock as read-only data the host can load."""
    return "\n".join(f"{r['item']} {r['strength']}: {r['quantity']} packs, "
                     f"GHS {r['unit_price_ghs']}, expires {r['expiry_date']}" for r in load())


@mcp.prompt()
def restock_report(threshold: int = 15) -> str:
    """A reusable prompt template asking the agent for a restock report."""
    return (f"Using the pharmacy tools, list every item with fewer than {threshold} packs "
            f"in stock and every item expiring within 60 days. Suggest what to reorder.")


if __name__ == "__main__":
    mcp.run()
