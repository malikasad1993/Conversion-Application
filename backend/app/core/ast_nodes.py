from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Program:
    statements: List["Stmt"]


class Stmt:
    pass


@dataclass
class Assign(Stmt):
    name: str
    expr: "Expr"


@dataclass
class Print(Stmt):
    expr: "Expr"


@dataclass
class If(Stmt):
    condition: "Expr"
    then_body: List["Stmt"]
    else_body: Optional[List["Stmt"]] = None


@dataclass
class While(Stmt):
    condition: "Expr"
    body: List["Stmt"]


@dataclass
class ForEach(Stmt):
    var_name: str
    iterable: "Expr"
    body: List["Stmt"]


@dataclass
class Return(Stmt):
    expr: "Expr"


@dataclass
class FunctionDef(Stmt):
    name: str
    params: List[str]
    body: List["Stmt"]


class Expr:
    pass


@dataclass
class Var(Expr):
    name: str


@dataclass
class Number(Expr):
    value: float


@dataclass
class String(Expr):
    value: str


@dataclass
class BinOp(Expr):
    left: Expr
    op: str
    right: Expr


@dataclass
class Call(Expr):
    func_name: str
    args: List[Expr]
