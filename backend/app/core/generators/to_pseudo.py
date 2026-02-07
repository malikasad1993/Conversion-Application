from typing import List
from app.core.ast_nodes import (
    Program, Stmt, Assign, Print, If, While, ForEach, Return, FunctionDef,
    Expr, Var, Number, String, BinOp, Call
)

# Operator precedence (higher = binds tighter)
_PRECEDENCE = {
    "==": 1, "!=": 1, ">": 1, "<": 1, ">=": 1, "<=": 1,
    "+": 2, "-": 2,
    "*": 3, "/": 3,
}

def generate_pseudocode(program: Program) -> str:
    lines: List[str] = []
    for s in program.statements:
        _emit_stmt(s, lines, indent=0)
    return "\n".join(lines).rstrip() + "\n"


def _emit_stmt(stmt: Stmt, out: List[str], indent: int) -> None:
    pad = "  " * indent

    if isinstance(stmt, FunctionDef):
        params = ", ".join(stmt.params)
        out.append(f"{pad}FUNCTION {stmt.name}({params})")
        _emit_block(stmt.body, out, indent + 1)
        out.append(f"{pad}END FUNCTION")
        return

    if isinstance(stmt, Assign):
        out.append(f"{pad}{stmt.name} = {format_expr(stmt.expr)}")
        return

    if isinstance(stmt, Print):
        out.append(f"{pad}PRINT {format_expr(stmt.expr)}")
        return

    if isinstance(stmt, Return):
        out.append(f"{pad}RETURN {format_expr(stmt.expr)}")
        return

    if isinstance(stmt, If):
        out.append(f"{pad}IF {format_expr(stmt.condition)}")
        _emit_block(stmt.then_body, out, indent + 1)
        if stmt.else_body is not None:
            out.append(f"{pad}ELSE")
            _emit_block(stmt.else_body, out, indent + 1)
        out.append(f"{pad}END IF")
        return

    if isinstance(stmt, While):
        out.append(f"{pad}WHILE {format_expr(stmt.condition)}")
        _emit_block(stmt.body, out, indent + 1)
        out.append(f"{pad}END WHILE")
        return

    if isinstance(stmt, ForEach):
        out.append(f"{pad}FOR EACH {stmt.var_name} IN {format_expr(stmt.iterable)}")
        _emit_block(stmt.body, out, indent + 1)
        out.append(f"{pad}END FOR")
        return

    raise ValueError(f"Unsupported statement type: {type(stmt).__name__}")


def _emit_block(stmts: List[Stmt], out: List[str], indent: int) -> None:
    if not stmts:
        out.append(("  " * indent) + 'PRINT "TODO"')
        return
    for s in stmts:
        _emit_stmt(s, out, indent)


def format_expr(expr: Expr, parent_prec: int = 0) -> str:
    """
    Minimal parentheses formatter using operator precedence.
    """
    if isinstance(expr, Var):
        return expr.name

    if isinstance(expr, Number):
        if expr.value.is_integer():
            return str(int(expr.value))
        return str(expr.value)

    if isinstance(expr, String):
        escaped = expr.value.replace("\\", "\\\\").replace('"', '\\"')
        return f"\"{escaped}\""

    if isinstance(expr, Call):
        args = ", ".join(format_expr(a, 0) for a in expr.args)
        return f"{expr.func_name}({args})"

    if isinstance(expr, BinOp):
        my_prec = _PRECEDENCE.get(expr.op, 0)
        left = format_expr(expr.left, my_prec)
        right = format_expr(expr.right, my_prec + 1)  # helps keep a-b-c stable
        s = f"{left} {expr.op} {right}"
        if my_prec < parent_prec:
            return f"({s})"
        return s

    raise ValueError(f"Unsupported expression type: {type(expr).__name__}")
