from dataclasses import dataclass

from ast_nodes import (
    Assign,
    BinOp,
    ExprStmt,
    FuncCall,
    FuncDef,
    If,
    Number,
    Print,
    Return,
    UnaryOp,
    Variable,
    While,
)
from frontend import parse, tokenize


@dataclass
class Instruction:
    op: str
    arg: object = None


OPS = {
    "+": "ADD",
    "-": "SUB",
    "*": "MUL",
    "/": "DIV",
    "==": "EQ",
    "!=": "NE",
    "<": "LT",
    "<=": "LE",
    ">": "GT",
    ">=": "GE",
}


class Compiler:
    def __init__(self):
        self.code = []
        self.consts = []
        self.names = {}
        self.funcs = []
        self.func_idx = {}
        self.locals = None

    def emit(self, op, arg=None):
        self.code.append(Instruction(op, arg))
        return len(self.code) - 1

    def const_index(self, value):
        for i, c in enumerate(self.consts):
            if type(c) is type(value) and c == value:
                return i
        self.consts.append(value)
        return len(self.consts) - 1

    def var_index(self, name):
        if name not in self.names:
            self.names[name] = len(self.names)
        return self.names[name]

    def local_index(self, name):
        if name not in self.locals:
            self.locals[name] = len(self.locals)
        return self.locals[name]

    def compile_expr(self, node):
        match node:
            case Number(value):
                self.emit("LOAD_CONST", self.const_index(value))
            case Variable(name):
                if self.locals is not None and name in self.locals:
                    self.emit("LOAD_LOCAL", self.locals[name])
                else:
                    self.emit("LOAD_VAR", self.var_index(name))
            case UnaryOp("-", operand):
                self.compile_expr(operand)
                self.emit("UMINUS")
            case BinOp(op, left, right):
                self.compile_expr(left)
                self.compile_expr(right)
                self.emit(OPS[op])
            case FuncCall(name, args):
                if name not in self.func_idx:
                    raise NameError(f"неизвестная функция: {name}")
                idx = self.func_idx[name]
                if len(args) != self.funcs[idx][1]:
                    raise TypeError(f"{name}: неверное число аргументов")
                for a in args:
                    self.compile_expr(a)
                self.emit("CALL", idx)
            case _:
                raise TypeError(f"неизвестный узел: {node!r}")

    def compile_stmt(self, node):
        match node:
            case Assign(name, expr):
                self.compile_expr(expr)
                if self.locals is not None:
                    self.emit("STORE_LOCAL", self.local_index(name))
                else:
                    self.emit("STORE_VAR", self.var_index(name))
            case Print(expr):
                self.compile_expr(expr)
                self.emit("PRINT")
            case If(cond, then_b, else_b):
                self.compile_expr(cond)
                p1 = self.emit("JUMP_IF_FALSE")
                for s in then_b:
                    self.compile_stmt(s)
                if else_b:
                    p2 = self.emit("JUMP_FWD")
                    self.code[p1].arg = len(self.code)
                    for s in else_b:
                        self.compile_stmt(s)
                    self.code[p2].arg = len(self.code)
                else:
                    self.code[p1].arg = len(self.code)
            case While(cond, body):
                start = len(self.code)
                self.compile_expr(cond)
                p = self.emit("JUMP_IF_FALSE")
                for s in body:
                    self.compile_stmt(s)
                self.emit("LOOP", start)
                self.code[p].arg = len(self.code)
            case FuncDef(name, params, body):
                skip = self.emit("JUMP_FWD")
                entry = len(self.code)
                loc = {p: i for i, p in enumerate(params)}
                idx = len(self.funcs)
                self.funcs.append([entry, len(params), 0, name])
                self.func_idx[name] = idx
                self.locals = loc
                for s in body:
                    self.compile_stmt(s)
                self.emit("LOAD_CONST", self.const_index(None))
                self.emit("RET")
                self.funcs[idx][2] = len(loc)
                self.locals = None
                self.code[skip].arg = len(self.code)
            case Return(expr):
                if self.locals is None:
                    raise SyntaxError("return вне функции")
                if expr is None:
                    self.emit("LOAD_CONST", self.const_index(None))
                else:
                    self.compile_expr(expr)
                self.emit("RET")
            case ExprStmt(expr):
                self.compile_expr(expr)
                self.emit("POP")
            case _:
                raise TypeError(f"неизвестный оператор: {node!r}")


def compile_program(source):
    compiler = Compiler()
    for stmt in parse(tokenize(source)):
        compiler.compile_stmt(stmt)
    compiler.emit("HALT")
    return compiler
