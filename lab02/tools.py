"""Lab 2 tools (the agent's actuators): a safe calculator and a Wikipedia lookup."""
import ast
import operator as op

import requests

OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul,
       ast.Div: op.truediv, ast.USub: op.neg}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.operand))
    raise ValueError("Unsupported expression")


def calculator(expression: str) -> str:
    """Evaluate arithmetic safely with the ast module (never eval)."""
    try:
        expr = expression.replace(",", "")
        return str(_eval(ast.parse(expr, mode="eval").body))
    except Exception as e:
        return f"Error: {e}"


def wiki_lookup(title: str) -> str:
    """Return the first 800 characters of a Wikipedia page summary."""
    url = ("https://en.wikipedia.org/api/rest_v1/page/summary/"
           + title.strip().replace(" ", "_"))
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "DCIT403-lab"})
    except requests.RequestException as e:
        return f"Error: could not reach Wikipedia ({e})."
    if r.status_code != 200:
        return f"No Wikipedia page found for '{title}'."
    extract = r.json().get("extract", "")
    if len(extract) < 300:
        # Some summaries are only the first paragraph and leave out key facts
        # (e.g. "University of Ghana" has no founding year). Use the full intro.
        extract = _intro(title) or extract
    return extract[:800]


def _intro(title: str) -> str:
    """Return the plain-text introduction section of a Wikipedia page."""
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php", timeout=10,
                         headers={"User-Agent": "DCIT403-lab"},
                         params={"action": "query", "prop": "extracts", "exintro": 1,
                                 "explaintext": 1, "redirects": 1, "format": "json",
                                 "titles": title.strip()})
        pages = r.json()["query"]["pages"]
        return " ".join(next(iter(pages.values())).get("extract", "").split())
    except (requests.RequestException, ValueError, KeyError, StopIteration):
        return ""


TOOLS = {"calculator": calculator, "wiki_lookup": wiki_lookup}


if __name__ == "__main__":
    # Step 2 checkpoint: test both tools directly before connecting the model.
    print("4*185 + 3*95 =", calculator("4*185 + 3*95"))
    print("1,200 - 1025 =", calculator("1,200 - 1025"))
    print("unsafe input  =", calculator("__import__('os')"))
    print("wiki:", wiki_lookup("Bono East Region")[:200])
    print("wiki missing:", wiki_lookup("Makola Flying Yam Festival"))
