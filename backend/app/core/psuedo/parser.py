from pathlib import Path
from lark import Lark, Transformer

from app.core.ast_nodes import (
    Program, Assign, Print, If, While, ForEach, Return, FunctionDef,
    Var, Number, String, BinOp, Call
)

GRAMMAR_PATH = Path(__file__).with_name("grammar.lark")

_parser = Lark(
    GRAMMAR_PATH.read_text(encoding="utf-8"),
    parser="lalr",
    propagate_positions=False,
    maybe_placeholders=False,
)


class _ToAst(Transformer):
    def program(self, items):
        return Program(statements=list(items))

    def assign(self, items):
        name_token, expr = items
        return Assign(name=str(name_token), expr=expr)

    def print_stmt(self, items):
        (expr,) = items
        return Print(expr=expr)

    def return_stmt(self, items):
        (expr,) = items
        return Return(expr=expr)

    def if_stmt(self, items):
        condition = items[0]
        rest = items[1:]

        else_body = None
        if rest and isinstance(rest[-1], list) and len(rest[-1]) == 2 and rest[-1][0] == "__ELSE__":
            else_body = rest[-1][1]
            rest = rest[:-1]

        then_body = list(rest)
        return If(condition=condition, then_body=then_body, else_body=else_body)

    def else_block(self, items):
        return ["__ELSE__", list(items)]

    def while_stmt(self, items):
        condition = items[0]
        body = list(items[1:])
        return While(condition=condition, body=body)

    def for_each_stmt(self, items):
        var_name = str(items[0])
        iterable = items[1]
        body = list(items[2:])
        return ForEach(var_name=var_name, iterable=iterable, body=body)

    def func_def(self, items):
        # items: NAME, optional params(list), body...
        name = str(items[0])

        params = []
        idx = 1
        if len(items) > 1 and isinstance(items[1], list) and all(isinstance(x, str) for x in items[1]):
            params = items[1]
            idx = 2

        body = list(items[idx:])
        return FunctionDef(name=name, params=params, body=body)

    def params(self, items):
        return [str(x) for x in items]

    def call(self, items):
        # items: NAME, optional args(list)
        func_name = str(items[0])
        args = []
        if len(items) > 1 and isinstance(items[1], list):
            args = items[1]
        return Call(func_name=func_name, args=args)

    def args(self, items):
        return list(items)

    def var(self, items):
        (name_token,) = items
        return Var(name=str(name_token))

    def number(self, items):
        (num_token,) = items
        return Number(value=float(num_token))

    def string(self, items):
        (s_token,) = items
        raw = str(s_token)  # includes quotes
        return String(value=raw[1:-1])

    def binop(self, items):
        left, op_token, right = items
        return BinOp(left=left, op=str(op_token), right=right)


def parse_pseudocode(text: str) -> Program:
    if not text or not text.strip():
        raise ValueError("Pseudocode is empty.")
    try:
        tree = _parser.parse(text.strip())
        return _ToAst().transform(tree)
    except Exception as e:
        raise ValueError(f"Invalid pseudocode format: {e}")
