from dataclasses import dataclass


@dataclass
class Number:
    value: object


@dataclass
class Variable:
    name: str


@dataclass
class UnaryOp:
    op: str
    operand: object


@dataclass
class BinOp:
    op: str
    left: object
    right: object


@dataclass
class Assign:
    name: str
    expr: object


@dataclass
class Print:
    expr: object


@dataclass
class If:
    condition: object
    then_body: list
    else_body: list


@dataclass
class While:
    condition: object
    body: list


@dataclass
class FuncDef:
    name: str
    params: list
    body: list


@dataclass
class Return:
    expr: object = None


@dataclass
class FuncCall:
    name: str
    args: list


@dataclass
class ExprStmt:
    expr: object
