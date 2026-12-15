"""Simulated tools for the tool-use category, and the text protocol every model uses.

Provider-neutral on purpose: instead of each vendor's native tool API, the model calls a tool by
replying with ONE line of JSON, {"tool": "<name>", "input": "<text>"}, and the harness answers
with "TOOL RESULT: ...". Every model, local or cloud, gets exactly the same protocol.
"""
from __future__ import annotations

import ast
import json
import operator
import re

PROTOCOL = """You can use these tools:
{tool_list}

To call a tool, reply with exactly one line of JSON and nothing else, for example:
{{"tool": "calculator", "input": "12 * (3 + 4)"}}
You will get back a message starting with "TOOL RESULT:". Call one tool per message.
Use the tools instead of guessing: do not invent values a tool could look up or calculate.
When you are done, reply with a line: FINAL ANSWER: <answer>"""

TOOL_DOCS = {
    "calculator": "calculator: evaluates arithmetic. Input: an expression using numbers, + - * / ** ( ) and round(x, n).",
    "lookup": "lookup: looks up a key in the company database. Input: the exact key, e.g. \"price:SKU-1042\".",
    "convert": "convert: converts units. Input: \"<number> <from> to <to>\", e.g. \"5 km to mi\". "
               "Units: km, mi, m, ft, kg, lb, c, f, l, gal.",
}

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Mod: operator.mod,
        ast.FloorDiv: operator.floordiv}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("round", "abs") \
            and not node.keywords:
        args = [_eval(a) for a in node.args]
        return round(*args) if node.func.id == "round" else abs(*args)
    raise ValueError("unsupported expression")


def calculator(expr: str, _test) -> str:
    expr = expr.replace("×", "*").replace("÷", "/").replace("^", "**").replace(",", "")
    try:
        val = _eval(ast.parse(expr.strip(), mode="eval"))
    except Exception as e:
        return f"error: {e}"
    if isinstance(val, float):
        val = round(val, 10)
        if val.is_integer():
            val = int(val)
    return str(val)


def lookup(key: str, test) -> str:
    table = test.meta.get("lookup_table", {})
    k = key.strip().strip('"')
    if k in table:
        return str(table[k])
    low = {str(a).lower(): v for a, v in table.items()}
    return str(low[k.lower()]) if k.lower() in low else f"error: no entry for '{k}'"


_CONV = {("km", "mi"): 0.621371, ("mi", "km"): 1.609344, ("m", "ft"): 3.28084, ("ft", "m"): 0.3048,
         ("kg", "lb"): 2.20462, ("lb", "kg"): 0.453592, ("l", "gal"): 0.264172, ("gal", "l"): 3.78541}


def convert(text: str, _test) -> str:
    m = re.match(r"\s*(-?[\d.]+)\s*([a-z]+)\s+to\s+([a-z]+)\s*$", text.lower())
    if not m:
        return "error: use '<number> <from> to <to>'"
    v, a, b = float(m.group(1)), m.group(2), m.group(3)
    if (a, b) == ("c", "f"):
        out = v * 9 / 5 + 32
    elif (a, b) == ("f", "c"):
        out = (v - 32) * 5 / 9
    elif (a, b) in _CONV:
        out = v * _CONV[(a, b)]
    else:
        return f"error: cannot convert {a} to {b}"
    return f"{round(out, 4)} {b}"


TOOLS = {"calculator": calculator, "lookup": lookup, "convert": convert}


def protocol_text(tool_names: list[str]) -> str:
    return PROTOCOL.format(tool_list="\n".join(f"- {TOOL_DOCS[n]}" for n in tool_names))


def parse_call(text: str) -> dict | None:
    """A tool call is a JSON object with "tool" and "input"; tolerate code fences around it."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    for candidate in [t] + re.findall(r"\{[^{}]*\}", t):
        try:
            obj = json.loads(candidate)
        except (json.JSONDecodeError, TypeError):
            continue
        if isinstance(obj, dict) and "tool" in obj:
            return {"tool": str(obj["tool"]), "input": str(obj.get("input", "")),
                    "clean": candidate == t}  # clean = the message was only the JSON line
    return None


def run_tool(call: dict, test) -> str:
    fn = TOOLS.get(call["tool"])
    if not fn or call["tool"] not in test.meta.get("tools", []):
        return f"error: unknown tool '{call['tool']}'"
    return fn(call["input"], test)
