from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple, Optional

from app.core.ast_nodes import (
    Program, Stmt,
    Assign, Print, If, While, ForEach, Return, FunctionDef,
    Expr, Var, Number, String, BinOp, Call
)

# Try to render SVG via Graphviz (requires system Graphviz dot.exe)
def _render_svg_from_dot(dot: str) -> Optional[str]:
    try:
        from graphviz import Source  # pip package
        src = Source(dot)
        svg_bytes = src.pipe(format="svg")  # requires dot binary installed
        return svg_bytes.decode("utf-8", errors="replace")
    except Exception:
        return None


@dataclass
class _Node:
    id: str
    label: str
    shape: str  # "box", "diamond", "oval"


@dataclass
class _Edge:
    a: str
    b: str
    label: Optional[str] = None


class _FlowBuilder:
    def __init__(self) -> None:
        self._n = 0
        self.nodes: List[_Node] = []
        self.edges: List[_Edge] = []

    def new_id(self, prefix: str = "n") -> str:
        self._n += 1
        return f"{prefix}{self._n}"

    def add_node(self, label: str, shape: str = "box", prefix: str = "n") -> str:
        nid = self.new_id(prefix)
        self.nodes.append(_Node(nid, label, shape))
        return nid

    def add_edge(self, a: str, b: str, label: Optional[str] = None) -> None:
        self.edges.append(_Edge(a, b, label))

    def build_block(self, stmts: List[Stmt], entry: str, exit_: str) -> None:
        """
        Connect a list of statements from entry -> ... -> exit_
        """
        cur = entry
        for stmt in stmts:
            s_entry, s_exit = self.build_stmt(stmt)
            self.add_edge(cur, s_entry)
            cur = s_exit
        self.add_edge(cur, exit_)

    def build_stmt(self, stmt: Stmt) -> Tuple[str, str]:
        """
        Returns (entry_node_id, exit_node_id) for this statement subgraph.
        """
        if isinstance(stmt, Assign):
            nid = self.add_node(f"{stmt.name} = {self.expr(stmt.expr)}", "box")
            return nid, nid

        if isinstance(stmt, Print):
            nid = self.add_node(f"PRINT {self.expr(stmt.expr)}", "box")
            return nid, nid

        if isinstance(stmt, Return):
            nid = self.add_node(f"RETURN {self.expr(stmt.expr)}", "box")
            return nid, nid

        if isinstance(stmt, If):
            cond = self.add_node(f"IF {self.expr(stmt.condition)}?", "diamond")
            join = self.add_node("JOIN", "oval")

            # THEN
            then_entry = self.add_node("THEN", "oval")
            then_exit = self.add_node("THEN END", "oval")
            self.build_block(stmt.then_body, then_entry, then_exit)
            self.add_edge(cond, then_entry, "True")
            self.add_edge(then_exit, join)

            # ELSE
            else_entry = self.add_node("ELSE", "oval")
            else_exit = self.add_node("ELSE END", "oval")
            else_body = stmt.else_body if stmt.else_body is not None else []
            self.build_block(else_body, else_entry, else_exit)
            self.add_edge(cond, else_entry, "False")
            self.add_edge(else_exit, join)

            return cond, join

        if isinstance(stmt, While):
            cond = self.add_node(f"WHILE {self.expr(stmt.condition)}?", "diamond")
            body_entry = self.add_node("LOOP BODY", "oval")
            body_exit = self.add_node("LOOP END", "oval")
            after = self.add_node("AFTER WHILE", "oval")

            # True path -> body
            self.add_edge(cond, body_entry, "True")
            self.build_block(stmt.body, body_entry, body_exit)

            # Back edge to condition
            self.add_edge(body_exit, cond)

            # False path -> after
            self.add_edge(cond, after, "False")
            return cond, after

        if isinstance(stmt, ForEach):
            cond = self.add_node(f"FOR EACH {stmt.var_name} IN {self.expr(stmt.iterable)}", "diamond")
            body_entry = self.add_node("LOOP BODY", "oval")
            body_exit = self.add_node("LOOP END", "oval")
            after = self.add_node("AFTER FOR", "oval")

            # We treat the diamond like: has next item? True/False
            self.add_edge(cond, body_entry, "Next")
            self.build_block(stmt.body, body_entry, body_exit)
            self.add_edge(body_exit, cond)
            self.add_edge(cond, after, "Done")
            return cond, after

        if isinstance(stmt, FunctionDef):
            # Render function as its own mini-flow with START/END
            f_start = self.add_node(f"FUNCTION {stmt.name}({', '.join(stmt.params)})", "oval", prefix="f")
            f_end = self.add_node(f"END FUNCTION {stmt.name}", "oval", prefix="f")
            self.build_block(stmt.body, f_start, f_end)
            # Treat it as a single statement in main flow (box)
            wrapper = self.add_node(f"Define {stmt.name}()", "box", prefix="f")
            # Connect wrapper to function graph for visibility
            self.add_edge(wrapper, f_start, "defines")
            return wrapper, wrapper

        raise ValueError(f"Unsupported statement type: {type(stmt).__name__}")

    def expr(self, e: Expr) -> str:
        if isinstance(e, Var):
            return e.name
        if isinstance(e, Number):
            return str(int(e.value)) if e.value.is_integer() else str(e.value)
        if isinstance(e, String):
            return f"\"{e.value}\""
        if isinstance(e, Call):
            args = ", ".join(self.expr(a) for a in e.args)
            return f"{e.func_name}({args})"
        if isinstance(e, BinOp):
            return f"({self.expr(e.left)} {e.op} {self.expr(e.right)})"
        return "EXPR"


def _to_dot(builder: _FlowBuilder) -> str:
    # Basic DOT with shapes
    lines: List[str] = []
    lines.append("digraph Flowchart {")
    lines.append('  rankdir=TB;')
    lines.append('  node [fontname="Arial"];')
    lines.append('  edge [fontname="Arial"];')

    # Nodes
    for n in builder.nodes:
        shape = {"box": "box", "diamond": "diamond", "oval": "oval"}.get(n.shape, "box")
        label = n.label.replace('"', '\\"')
        lines.append(f'  {n.id} [label="{label}", shape={shape}];')

    # Edges
    for e in builder.edges:
        if e.label:
            lab = e.label.replace('"', '\\"')
            lines.append(f'  {e.a} -> {e.b} [label="{lab}"];')
        else:
            lines.append(f'  {e.a} -> {e.b};')

    lines.append("}")
    return "\n".join(lines)


def generate_flowchart(program: Program) -> Tuple[str, Optional[str]]:
    """
    Returns (dot, svg). svg may be None if Graphviz binary isn't available.
    """
    b = _FlowBuilder()

    start = b.add_node("START", "oval")
    end = b.add_node("END", "oval")

    # Main flow connects all top-level statements
    b.build_block(program.statements, start, end)

    dot = _to_dot(b)
    svg = _render_svg_from_dot(dot)
    return dot, svg
