import ast
from typing import List

from app.core.ast_nodes import (
    Program, Stmt, Assign, Print, If, While, ForEach, Return, FunctionDef,
    Expr, Var, Number, String, BinOp, Call
)


class _Unsupported(ValueError):
    pass


def parse_python(source: str) -> Program:
    if not source or not source.strip():
        raise ValueError("Python source is empty.")

    try:
        tree = ast.parse(source)
        stmts = [_stmt(s) for s in tree.body]
        return Program(statements=stmts)
    except _Unsupported as e:
        raise ValueError(str(e))
    except SyntaxError as e:
        raise ValueError(f"Invalid Python syntax: {e.msg} (line {e.lineno})")


def _stmt(s: ast.stmt) -> Stmt:
    # x = expr
    if isinstance(s, ast.Assign):
        if len(s.targets) != 1 or not isinstance(s.targets[0], ast.Name):
            raise _Unsupported("Only simple assignments like: x = expr are supported.")
        return Assign(name=s.targets[0].id, expr=_expr(s.value))

    # print(expr)
    if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call):
        call = s.value
        if isinstance(call.func, ast.Name) and call.func.id == "print":
            if len(call.args) != 1:
                raise _Unsupported("Only print() with one argument is supported.")
            return Print(expr=_expr(call.args[0]))
        # other expression statements not supported (e.g., foo())
        raise _Unsupported("Only print(expr) as a standalone expression is supported.")

    # if ... else ...
    if isinstance(s, ast.If):
        cond = _expr(s.test)
        then_body = [_stmt(x) for x in s.body]
        else_body = [_stmt(x) for x in s.orelse] if s.orelse else None
        return If(condition=cond, then_body=then_body, else_body=else_body)

    # while ...
    if isinstance(s, ast.While):
        cond = _expr(s.test)
        body = [_stmt(x) for x in s.body]
        return While(condition=cond, body=body)

    # for x in iterable:
    if isinstance(s, ast.For):
        if not isinstance(s.target, ast.Name):
            raise _Unsupported("Only for loops with a single variable are supported: for x in y")
        if s.orelse:
            raise _Unsupported("for-else is not supported.")
        var_name = s.target.id
        iterable = _expr(s.iter)
        body = [_stmt(x) for x in s.body]
        return ForEach(var_name=var_name, iterable=iterable, body=body)

    # def name(params): ...
    if isinstance(s, ast.FunctionDef):
        if s.decorator_list:
            raise _Unsupported("Decorators are not supported.")
        params: List[str] = []
        for a in s.args.args:
            params.append(a.arg)
        if s.args.vararg or s.args.kwarg or s.args.kwonlyargs or s.args.defaults:
            raise _Unsupported("Only simple function parameters are supported (no defaults, *args, **kwargs).")
        body = [_stmt(x) for x in s.body]
        return FunctionDef(name=s.name, params=params, body=body)

    # return expr
    if isinstance(s, ast.Return):
        if s.value is None:
            raise _Unsupported("return without a value is not supported.")
        return Return(expr=_expr(s.value))

    raise _Unsupported(f"Unsupported Python statement: {type(s).__name__}")


def _expr(e: ast.expr) -> Expr:
    # variable
    if isinstance(e, ast.Name):
        return Var(name=e.id)

    # number / string
    if isinstance(e, ast.Constant):
        if isinstance(e.value, (int, float)):
            return Number(value=float(e.value))
        if isinstance(e.value, str):
            return String(value=e.value)
        raise _Unsupported("Only number and string constants are supported.")

    # binary operations + - * /
    if isinstance(e, ast.BinOp):
        op = _binop(e.op)
        return BinOp(left=_expr(e.left), op=op, right=_expr(e.right))

    # comparisons: == != < <= > >= (single comparator)
    if isinstance(e, ast.Compare):
        if len(e.ops) != 1 or len(e.comparators) != 1:
            raise _Unsupported("Chained comparisons are not supported (e.g., 1 < x < 10).")
        op = _cmpop(e.ops[0])
        return BinOp(left=_expr(e.left), op=op, right=_expr(e.comparators[0]))

    # function call: name(args...)
    if isinstance(e, ast.Call):
        if not isinstance(e.func, ast.Name):
            raise _Unsupported("Only simple calls like foo(a, b) are supported.")
        return Call(func_name=e.func.id, args=[_expr(a) for a in e.args])

    # parenthesis doesn't exist as node; handled by recursion
    raise _Unsupported(f"Unsupported Python expression: {type(e).__name__}")


def _binop(op: ast.operator) -> str:
    if isinstance(op, ast.Add):
        return "+"
    if isinstance(op, ast.Sub):
        return "-"
    if isinstance(op, ast.Mult):
        return "*"
    if isinstance(op, ast.Div):
        return "/"
    raise _Unsupported(f"Unsupported binary operator: {type(op).__name__}")


def _cmpop(op: ast.cmpop) -> str:
    if isinstance(op, ast.Eq):
        return "=="
    if isinstance(op, ast.NotEq):
        return "!="
    if isinstance(op, ast.Lt):
        return "<"
    if isinstance(op, ast.LtE):
        return "<="
    if isinstance(op, ast.Gt):
        return ">"
    if isinstance(op, ast.GtE):
        return ">="
    raise _Unsupported(f"Unsupported comparison operator: {type(op).__name__}")
