"""Literal declaration shape hints, not runtime binding or value proofs."""
import ast
from collections import Counter


def literal(node):
    if isinstance(node, ast.Constant):
        return True
    return isinstance(node, (ast.List, ast.Tuple)) and all(literal(x) for x in node.elts)


def shapes(raw, ranges):
    tree = ast.parse(raw.decode('utf-8'))
    nodes = list(ast.walk(tree))
    stores = Counter(n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store))
    result = []
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target, value = node.targets[0], node.value
        if not isinstance(target, ast.Name) or stores[target.id] != 1:
            continue
        if not isinstance(value, (ast.List, ast.Tuple)) or not literal(value):
            continue
        if any(start <= node.end_lineno and node.lineno <= end for start, end in ranges):
            continue
        uses = sorted({n.lineno for n in nodes if isinstance(n, ast.Name)
                       and isinstance(n.ctx, ast.Load) and n.id == target.id
                       and any(start <= n.lineno <= end for start, end in ranges)})
        if uses:
            result.append(dict(name=target.id, declaration=[node.lineno, node.end_lineno],
                               uses=uses, kind=type(value).__name__.lower(), items=len(value.elts),
                               row_arities=[len(x.elts) for x in value.elts]
                               if all(isinstance(x, (ast.List, ast.Tuple)) for x in value.elts) else None))
    return result
