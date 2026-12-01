"""Compare selected syntactic source coordinates against an independent AST."""
import ast
import csv
from pathlib import Path
import sys

OPERATIONS = {"request", "getresponse", "close", "connect", "shutdown",
              "readline", "read1", "monotonic"}


def operation(node):
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
        return None
    name = node.func.attr
    if name in OPERATIONS:
        return name
    if name == "callback" and node.args:
        argument = node.args[0]
        if isinstance(argument, ast.Attribute) and argument.attr == "close":
            return "register-close"
    return None


def expected(path):
    tree = ast.parse(path.read_text())
    return {(node.lineno, kind) for node in ast.walk(tree)
            if (kind := operation(node)) is not None}


def verify(source, result):
    with result.open(newline="") as stream:
        observed = {(int(row["line"]), row["operation"]) for row in csv.DictReader(stream)
                    if Path(row["path"]).name == source.name}
    wanted = expected(source)
    if observed != wanted or not wanted:
        raise ValueError(f"{source.name}: missing={wanted-observed}, extra={observed-wanted}")
    print(f"{source.name}: {len(wanted)} exact line/operation coordinates")
    return wanted


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
