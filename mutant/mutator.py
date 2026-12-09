"""AST-based mutation operators. Each mutant is produced by re-parsing the
ORIGINAL source fresh, walking it in the same deterministic order as a
first counting pass, and flipping exactly one node at the target index --
not by deep-copying and hoping identity survives, and not by
reserializing with a different tool: `ast.unparse` is stdlib (Python
3.9+), so this needs no extra dependency.
"""
import ast
from dataclasses import dataclass

COMPARISON_FLIPS = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
ARITHMETIC_FLIPS = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult}
BOOLOP_FLIPS = {ast.And: ast.Or, ast.Or: ast.And}

OP_SYMBOLS = {
    ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=",
    ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.And: "and", ast.Or: "or",
}


@dataclass
class Mutant:
    mutant_id: str
    operator: str
    description: str
    lineno: int
    mutated_source: str


def _iter_candidates(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in COMPARISON_FLIPS:
            yield (node, "comparison")
        elif isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC_FLIPS:
            yield (node, "arithmetic")
        elif isinstance(node, ast.BoolOp) and type(node.op) in BOOLOP_FLIPS:
            yield (node, "logical")
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            yield (node, "boolean")
        elif isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            yield (node, "const_plus1")
            yield (node, "const_minus1")


def _apply_mutation(node, kind) -> str:
    if kind == "comparison":
        old_op, new_op = type(node.ops[0]), COMPARISON_FLIPS[type(node.ops[0])]
        node.ops[0] = new_op()
        return f"Changed `{OP_SYMBOLS[old_op]}` to `{OP_SYMBOLS[new_op]}` (line {node.lineno})"
    if kind == "arithmetic":
        old_op, new_op = type(node.op), ARITHMETIC_FLIPS[type(node.op)]
        node.op = new_op()
        return f"Changed `{OP_SYMBOLS[old_op]}` to `{OP_SYMBOLS[new_op]}` (line {node.lineno})"
    if kind == "logical":
        old_op, new_op = type(node.op), BOOLOP_FLIPS[type(node.op)]
        node.op = new_op()
        return f"Changed `{OP_SYMBOLS[old_op]}` to `{OP_SYMBOLS[new_op]}` (line {node.lineno})"
    if kind == "boolean":
        old = node.value
        node.value = not old
        return f"Changed literal `{old}` to `{not old}` (line {node.lineno})"
    if kind == "const_plus1":
        old = node.value
        node.value = old + 1
        return f"Changed constant `{old}` to `{old + 1}` (line {node.lineno})"
    if kind == "const_minus1":
        old = node.value
        node.value = old - 1
        return f"Changed constant `{old}` to `{old - 1}` (line {node.lineno})"
    raise ValueError(f"unknown mutation kind: {kind}")


def generate_mutants(source: str) -> list:
    base_tree = ast.parse(source)
    candidate_kinds = [kind for _, kind in _iter_candidates(base_tree)]

    mutants = []
    for idx, kind in enumerate(candidate_kinds):
        tree = ast.parse(source)
        node, _ = list(_iter_candidates(tree))[idx]
        description = _apply_mutation(node, kind)
        ast.fix_missing_locations(tree)
        mutated_source = ast.unparse(tree)
        mutants.append(Mutant(mutant_id=f"M{idx + 1}", operator=kind, description=description,
                               lineno=node.lineno, mutated_source=mutated_source))
    return mutants
