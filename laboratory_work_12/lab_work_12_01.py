"""Лабораторная работа № 12. Компиляция и исполнение байткода на стековой ВМ.

Вариант 18: Функции с аргументами и возвратом значения.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
import sys
from typing import Any


# ---------------------------------------------------------------------------
# 1. Узлы AST
# ---------------------------------------------------------------------------

@dataclass
class Number:
    value: int | float


@dataclass
class Variable:
    name: str


@dataclass
class UnaryOp:
    op: str
    operand: Any


@dataclass
class BinOp:
    op: str
    left: Any
    right: Any


@dataclass
class Assign:
    name: str
    expr: Any


@dataclass
class Print:
    expr: Any


@dataclass
class If:
    condition: Any
    then_body: list[Any]
    else_body: list[Any] = field(default_factory=list)


@dataclass
class While:
    condition: Any
    body: list[Any]


# Вариант 18: узлы для функций с аргументами и возвратом значения
@dataclass
class FuncDef:
    name: str
    params: list[str]
    body: list[Any]


@dataclass
class Return:
    expr: Any | None = None


@dataclass
class FuncCall:
    name: str
    args: list[Any]


@dataclass
class ExprStmt:
    expr: Any


# ---------------------------------------------------------------------------
# 2. Лексер и парсер (рекурсивный спуск)
# ---------------------------------------------------------------------------

TOKEN_SPEC = [
    ("NUMBER",   r"\d+(?:\.\d+)?"),
    ("OP",       r"==|!=|<=|>=|[+\-*/=<>]"),
    ("LPAREN",   r"\("),
    ("RPAREN",   r"\)"),
    ("LBRACE",   r"\{"),
    ("RBRACE",   r"\}"),
    ("COMMA",    r","),
    ("SEMI",     r";"),
    ("NEWLINE",  r"\n"),
    ("COMMENT",  r"#[^\n]*"),
    ("SKIP",     r"[ \t\r]+"),
    ("IDENT",    r"[A-Za-z_А-Яа-яЁё][A-Za-z0-9_А-Яа-яЁё]*"),
    ("MISMATCH", r"."),
]

TOKEN_RE = re.compile("|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC))

KEYWORDS = {"if", "else", "while", "print", "def", "return"}


@dataclass
class Token:
    kind: str
    value: str
    pos: int


def tokenize(source: str) -> list[Token]:
    """Разбивает исходный код мини-языка на список токенов."""
    tokens: list[Token] = []
    for mo in TOKEN_RE.finditer(source):
        kind = mo.lastgroup
        value = mo.group()
        if kind in ("SKIP", "COMMENT", "NEWLINE"):
            continue
        if kind == "IDENT" and value in KEYWORDS:
            kind = value.upper()
        elif kind == "MISMATCH":
            raise SyntaxError(f"неожиданный символ {value!r} в позиции {mo.start()}")
        tokens.append(Token(kind, value, mo.start()))
    tokens.append(Token("EOF", "", len(source)))
    return tokens


class Parser:
    """Парсер рекурсивного спуска для мини-Python."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def match(self, kind: str, value: str | None = None) -> Token | None:
        tok = self.peek()
        if tok.kind == kind and (value is None or tok.value == value):
            return self.advance()
        return None

    def expect(self, kind: str, value: str | None = None) -> Token:
        tok = self.peek()
        if tok.kind == kind and (value is None or tok.value == value):
            return self.advance()
        expected = f"{kind}({value!r})" if value is not None else kind
        raise SyntaxError(
            f"ожидался токен {expected}, получен {tok.kind}({tok.value!r}) в позиции {tok.pos}"
        )

    def parse_program(self) -> list[Any]:
        stmts: list[Any] = []
        while self.peek().kind != "EOF":
            if self.match("SEMI"):
                continue
            stmts.append(self.parse_stmt())
            while self.match("SEMI"):
                pass
        return stmts

    def parse_block(self) -> list[Any]:
        self.expect("LBRACE")
        stmts: list[Any] = []
        while self.peek().kind not in ("RBRACE", "EOF"):
            if self.match("SEMI"):
                continue
            stmts.append(self.parse_stmt())
            while self.match("SEMI"):
                pass
        self.expect("RBRACE")
        return stmts

    def parse_stmt(self) -> Any:
        tok = self.peek()
        if tok.kind == "DEF":
            return self.parse_funcdef()
        if tok.kind == "RETURN":
            self.advance()
            if self.peek().kind in ("SEMI", "RBRACE", "EOF"):
                return Return(None)
            return Return(self.parse_expr())
        if tok.kind == "PRINT":
            self.advance()
            self.expect("LPAREN")
            expr = self.parse_expr()
            self.expect("RPAREN")
            return Print(expr)
        if tok.kind == "IF":
            self.advance()
            cond = self.parse_expr()
            then_body = self.parse_block()
            else_body: list[Any] = []
            if self.match("ELSE"):
                else_body = self.parse_block()
            return If(cond, then_body, else_body)
        if tok.kind == "WHILE":
            self.advance()
            cond = self.parse_expr()
            body = self.parse_block()
            return While(cond, body)
        if tok.kind == "IDENT" and self.peek(1).kind == "OP" and self.peek(1).value == "=":
            name = self.advance().value
            self.advance()  # '='
            expr = self.parse_expr()
            return Assign(name, expr)
        return ExprStmt(self.parse_expr())

    def parse_funcdef(self) -> FuncDef:
        self.expect("DEF")
        name = self.expect("IDENT").value
        self.expect("LPAREN")
        params: list[str] = []
        if self.peek().kind != "RPAREN":
            params.append(self.expect("IDENT").value)
            while self.match("COMMA"):
                params.append(self.expect("IDENT").value)
        self.expect("RPAREN")
        body = self.parse_block()
        return FuncDef(name, params, body)

    def parse_expr(self) -> Any:
        return self.parse_cmp()

    def parse_cmp(self) -> Any:
        node = self.parse_add()
        while self.peek().kind == "OP" and self.peek().value in ("==", "!=", "<", "<=", ">", ">="):
            op = self.advance().value
            right = self.parse_add()
            node = BinOp(op, node, right)
        return node

    def parse_add(self) -> Any:
        node = self.parse_mul()
        while self.peek().kind == "OP" and self.peek().value in ("+", "-"):
            op = self.advance().value
            right = self.parse_mul()
            node = BinOp(op, node, right)
        return node

    def parse_mul(self) -> Any:
        node = self.parse_unary()
        while self.peek().kind == "OP" and self.peek().value in ("*", "/"):
            op = self.advance().value
            right = self.parse_unary()
            node = BinOp(op, node, right)
        return node

    def parse_unary(self) -> Any:
        if self.peek().kind == "OP" and self.peek().value == "-":
            op = self.advance().value
            return UnaryOp(op, self.parse_unary())
        return self.parse_primary()

    def parse_primary(self) -> Any:
        tok = self.peek()
        if tok.kind == "NUMBER":
            self.advance()
            val: int | float = float(tok.value) if "." in tok.value else int(tok.value)
            return Number(val)
        if tok.kind == "IDENT":
            name = self.advance().value
            if self.match("LPAREN"):
                args: list[Any] = []
                if self.peek().kind != "RPAREN":
                    args.append(self.parse_expr())
                    while self.match("COMMA"):
                        args.append(self.parse_expr())
                self.expect("RPAREN")
                return FuncCall(name, args)
            return Variable(name)
        if self.match("LPAREN"):
            node = self.parse_expr()
            self.expect("RPAREN")
            return node
        raise SyntaxError(f"неожиданный токен {tok.kind}({tok.value!r}) в позиции {tok.pos}")


def parse(tokens: list[Token]) -> list[Any]:
    return Parser(tokens).parse_program()


# ---------------------------------------------------------------------------
# 3. Интерпретатор AST (для сравнения с ВМ и замеров)
# ---------------------------------------------------------------------------

class _ReturnSignal(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


def eval_ast(statements: list[Any], output: list[Any] | None = None) -> list[Any]:
    """Исполняет AST напрямую рекурсивным обходом дерева."""
    globals_env: dict[str, Any] = {}
    functions: dict[str, FuncDef] = {}
    out: list[Any] = [] if output is None else output

    def eval_expr(node: Any, locals_env: dict[str, Any] | None) -> Any:
        match node:
            case Number(value):
                return value
            case Variable(name):
                if locals_env is not None and name in locals_env:
                    return locals_env[name]
                if name in globals_env:
                    return globals_env[name]
                raise NameError(f"необъявленная переменная: {name}")
            case UnaryOp("-", operand):
                return -eval_expr(operand, locals_env)
            case BinOp(op, left, right):
                lv = eval_expr(left, locals_env)
                rv = eval_expr(right, locals_env)
                match op:
                    case "+":  return lv + rv
                    case "-":  return lv - rv
                    case "*":  return lv * rv
                    case "/":  return lv / rv
                    case "==": return lv == rv
                    case "!=": return lv != rv
                    case "<":  return lv < rv
                    case "<=": return lv <= rv
                    case ">":  return lv > rv
                    case ">=": return lv >= rv
                    case _:    raise ValueError(f"неизвестная операция: {op}")
            case FuncCall(name, args):
                if name not in functions:
                    raise NameError(f"неизвестная функция: {name}")
                func = functions[name]
                if len(args) != len(func.params):
                    raise TypeError(
                        f"функция {name} ожидает {len(func.params)} арг., получено {len(args)}"
                    )
                arg_vals = [eval_expr(a, locals_env) for a in args]
                call_env = dict(zip(func.params, arg_vals))
                try:
                    for stmt in func.body:
                        exec_stmt(stmt, call_env)
                except _ReturnSignal as sig:
                    return sig.value
                return None
            case _:
                raise TypeError(f"неизвестный узел выражения: {node!r}")

    def exec_stmt(node: Any, locals_env: dict[str, Any] | None) -> None:
        match node:
            case Assign(name, expr):
                val = eval_expr(expr, locals_env)
                if locals_env is not None:
                    locals_env[name] = val
                else:
                    globals_env[name] = val
            case Print(expr):
                val = eval_expr(expr, locals_env)
                out.append(val)
            case If(condition, then_body, else_body):
                branch = then_body if eval_expr(condition, locals_env) else else_body
                for stmt in branch:
                    exec_stmt(stmt, locals_env)
            case While(condition, body):
                while eval_expr(condition, locals_env):
                    for stmt in body:
                        exec_stmt(stmt, locals_env)
            case FuncDef(name, _, _):
                functions[name] = node
            case Return(expr):
                val = None if expr is None else eval_expr(expr, locals_env)
                raise _ReturnSignal(val)
            case ExprStmt(expr):
                eval_expr(expr, locals_env)
            case _:
                raise TypeError(f"неизвестный оператор: {node!r}")

    for stmt in statements:
        exec_stmt(stmt, None)
    return out


# ---------------------------------------------------------------------------
# 4. Компилятор AST -> байткод стековой ВМ
# ---------------------------------------------------------------------------

@dataclass
class Instruction:
    op: str
    arg: int | None = None


@dataclass
class FuncInfo:
    name: str
    entry: int
    arity: int
    params: list[str]
    locals: dict[str, int]


_BIN_OPS = {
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
    """Компилирует AST в байткод стековой ВМ.

    Инвариант: после компиляции любого узла-выражения
    на стеке вычислений остаётся ровно одно значение.
    """

    def __init__(self) -> None:
        self.code: list[Instruction] = []
        self.consts: list[int | float | None] = []   # пул констант
        self.names: dict[str, int] = {}              # имя глобальной -> индекс
        self.functions: dict[str, FuncInfo] = {}     # имя функции -> метаданные
        self.func_table: list[FuncInfo] = []         # индекс функции -> FuncInfo
        self._func_indices: dict[str, int] = {}      # имя функции -> индекс
        self._current_locals: dict[str, int] | None = None

    def emit(self, op: str, arg: int | None = None) -> int:
        """Добавляет инструкцию и возвращает её индекс (для патчей)."""
        self.code.append(Instruction(op, arg))
        return len(self.code) - 1

    def const_index(self, value: int | float | None) -> int:
        for i, c in enumerate(self.consts):
            if type(c) is type(value) and c == value:
                return i
        self.consts.append(value)
        return len(self.consts) - 1

    def var_index(self, name: str) -> int:
        if name not in self.names:
            self.names[name] = len(self.names)
        return self.names[name]

    def _local_index(self, name: str) -> int:
        assert self._current_locals is not None
        if name not in self._current_locals:
            self._current_locals[name] = len(self._current_locals)
        return self._current_locals[name]

    # --- компиляция выражений ---
    def compile_expr(self, node: Any) -> None:
        match node:
            case Number(value):
                self.emit("LOAD_CONST", self.const_index(value))
            case Variable(name):
                if self._current_locals is not None and name in self._current_locals:
                    self.emit("LOAD_LOCAL", self._current_locals[name])
                else:
                    self.emit("LOAD_VAR", self.var_index(name))
            case UnaryOp("-", operand):
                self.compile_expr(operand)
                self.emit("UMINUS")
            case BinOp(op, left, right):
                # дети компилируются слева направо: операнды ложатся
                # на стек в правильном порядке (левый ниже правого)
                self.compile_expr(left)
                self.compile_expr(right)
                if op not in _BIN_OPS:
                    raise ValueError(f"неизвестная бинарная операция: {op}")
                self.emit(_BIN_OPS[op])
            case FuncCall(name, args):
                if name not in self._func_indices:
                    raise NameError(f"неизвестная функция: {name}")
                func_idx = self._func_indices[name]
                info = self.func_table[func_idx]
                if len(args) != info.arity:
                    raise TypeError(
                        f"функция {name} ожидает {info.arity} арг., получено {len(args)}"
                    )
                for arg_expr in args:
                    self.compile_expr(arg_expr)
                self.emit("CALL", func_idx)
            case _:
                raise TypeError(f"неизвестный узел: {node!r}")

    # --- компиляция операторов ---
    def compile_stmt(self, node: Any) -> None:
        match node:
            case Assign(name, expr):
                self.compile_expr(expr)
                if self._current_locals is not None:
                    self.emit("STORE_LOCAL", self._local_index(name))
                else:
                    self.emit("STORE_VAR", self.var_index(name))
            case Print(expr):
                self.compile_expr(expr)
                self.emit("PRINT")
            case If(condition, then_body, else_body):
                # если условие ложно — прыгаем через then-ветку
                self.compile_expr(condition)
                patch_then = self.emit("JUMP_IF_FALSE")
                for stmt in then_body:
                    self.compile_stmt(stmt)
                if else_body:
                    patch_end = self.emit("JUMP_FWD")   # else-ветка прыгает в конец
                    self.code[patch_then].arg = len(self.code)   # патч № 1
                    for stmt in else_body:
                        self.compile_stmt(stmt)
                    self.code[patch_end].arg = len(self.code)    # патч № 2
                else:
                    self.code[patch_then].arg = len(self.code)
            case While(condition, body):
                loop_start = len(self.code)          # точка возврата
                self.compile_expr(condition)
                patch_exit = self.emit("JUMP_IF_FALSE")
                for stmt in body:
                    self.compile_stmt(stmt)
                self.emit("LOOP", loop_start)        # прыжок назад
                self.code[patch_exit].arg = len(self.code)
            case FuncDef(name, params, body):
                if self._current_locals is not None:
                    raise SyntaxError("вложенные определения функций не поддерживаются")
                # перепрыгиваем тело функции при основном исполнении
                patch_skip = self.emit("JUMP_FWD")
                entry = len(self.code)
                locals_map: dict[str, int] = {p: i for i, p in enumerate(params)}
                info = FuncInfo(
                    name=name,
                    entry=entry,
                    arity=len(params),
                    params=list(params),
                    locals=locals_map,
                )
                func_idx = len(self.func_table)
                self.func_table.append(info)
                self._func_indices[name] = func_idx
                self.functions[name] = info

                prev_locals = self._current_locals
                self._current_locals = locals_map
                for stmt in body:
                    self.compile_stmt(stmt)
                # неявный возврат None, если return не встретился
                self.emit("LOAD_CONST", self.const_index(None))
                self.emit("RET")
                self._current_locals = prev_locals

                self.code[patch_skip].arg = len(self.code)
            case Return(expr):
                if self._current_locals is None:
                    raise SyntaxError("оператор return вне функции")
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


def compile_program(source: str) -> Compiler:
    """Лексический, синтаксический анализ и компиляция исходного текста."""
    statements = parse(tokenize(source))
    compiler = Compiler()
    for stmt in statements:
        compiler.compile_stmt(stmt)
    compiler.emit("HALT")
    return compiler


# ---------------------------------------------------------------------------
# 5. Виртуальная машина (стековая ВМ с поддержкой кадров вызовов)
# ---------------------------------------------------------------------------

_UNSET = object()
MAX_CALL_DEPTH = 1000


def run(compiler: Compiler, capture_output: list[Any] | None = None) -> list[Any]:
    """Исполняет скомпилированный байткод на стековой ВМ."""
    stack: list[Any] = []                            # стек вычислений
    variables: list[Any] = [_UNSET] * len(compiler.names)
    call_stack: list[tuple[int, list[Any]]] = []     # стек кадров: (return_ip, locals)
    code = compiler.code
    consts = compiler.consts
    func_table = compiler.func_table
    ip = 0                                           # instruction pointer
    output: list[Any] = [] if capture_output is None else capture_output

    while ip < len(code):
        instr = code[ip]
        ip += 1                                      # по умолчанию — следующая инструкция
        op, arg = instr.op, instr.arg

        match op:
            case "LOAD_CONST":
                stack.append(consts[arg])
            case "LOAD_VAR":
                val = variables[arg]
                if val is _UNSET:
                    name = next((k for k, v in compiler.names.items() if v == arg), f"#{arg}")
                    raise NameError(f"чтение необъявленной переменной: {name}")
                stack.append(val)
            case "STORE_VAR":
                variables[arg] = stack.pop()
            case "LOAD_LOCAL":
                val = call_stack[-1][1][arg]
                if val is _UNSET:
                    raise NameError(f"чтение неинициализированной локальной переменной #{arg}")
                stack.append(val)
            case "STORE_LOCAL":
                call_stack[-1][1][arg] = stack.pop()
            case "POP":
                stack.pop()
            case "UMINUS":
                stack.append(-stack.pop())
            case "ADD":
                right = stack.pop()
                left = stack.pop()
                stack.append(left + right)
            case "SUB":
                right = stack.pop()
                left = stack.pop()
                stack.append(left - right)
            case "MUL":
                right = stack.pop()
                left = stack.pop()
                stack.append(left * right)
            case "DIV":
                right = stack.pop()
                left = stack.pop()
                stack.append(left / right)
            case "EQ":
                right = stack.pop()
                left = stack.pop()
                stack.append(left == right)
            case "NE":
                right = stack.pop()
                left = stack.pop()
                stack.append(left != right)
            case "LT":
                right = stack.pop()
                left = stack.pop()
                stack.append(left < right)
            case "LE":
                right = stack.pop()
                left = stack.pop()
                stack.append(left <= right)
            case "GT":
                right = stack.pop()
                left = stack.pop()
                stack.append(left > right)
            case "GE":
                right = stack.pop()
                left = stack.pop()
                stack.append(left >= right)
            case "JUMP_IF_FALSE":
                if not stack.pop():
                    ip = arg
            case "JUMP_FWD" | "LOOP":
                ip = arg
            case "CALL":
                if len(call_stack) >= MAX_CALL_DEPTH:
                    raise RecursionError("превышена максимальная глубина вызовов ВМ")
                info = func_table[arg]
                locals_buf: list[Any] = [_UNSET] * len(info.locals)
                # аргументы снимаются со стека справа налево
                for i in range(info.arity - 1, -1, -1):
                    locals_buf[i] = stack.pop()
                call_stack.append((ip, locals_buf))
                ip = info.entry
            case "RET":
                ret_val = stack.pop()
                ret_ip, _ = call_stack.pop()
                ip = ret_ip
                stack.append(ret_val)
            case "PRINT":
                val = stack.pop()
                output.append(val)
                if capture_output is None:
                    print(val)
            case "HALT":
                if stack:
                    raise RuntimeError(
                        f"нарушен инвариант стека после HALT: осталось элементов {len(stack)}"
                    )
                if call_stack:
                    raise RuntimeError("стек кадров вызовов не пуст после HALT")
                break
            case _:
                raise RuntimeError(f"неизвестная инструкция: {op}")

    return output


# ---------------------------------------------------------------------------
# 6. Дизассемблер
# ---------------------------------------------------------------------------

def disasm(compiler: Compiler, annotate: bool = False) -> str:
    """Возвращает читаемый листинг байткода (аналог dis)."""
    rev_names = {v: k for k, v in compiler.names.items()}
    entries = {f.entry: f.name for f in compiler.func_table}
    lines: list[str] = []
    for index, instr in enumerate(compiler.code):
        arg = "" if instr.arg is None else f"  {instr.arg}"
        line = f"{index:2d}  {instr.op:<14}{arg}"
        if annotate:
            comment = ""
            if index in entries:
                comment = f"def {entries[index]}()"
            elif instr.op == "LOAD_CONST" and instr.arg is not None:
                comment = repr(compiler.consts[instr.arg])
            elif instr.op in ("LOAD_VAR", "STORE_VAR") and instr.arg is not None:
                comment = rev_names.get(instr.arg, "")
            elif instr.op == "CALL" and instr.arg is not None:
                f = compiler.func_table[instr.arg]
                comment = f"{f.name}({', '.join(f.params)})"
            if comment:
                line = f"{line:<26}; {comment}"
        lines.append(line)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 7. Точка входа: файл или REPL
# ---------------------------------------------------------------------------

def main() -> None:
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            source = f.read()
        compiler = compile_program(source)
        print("=== Листинг байткода ===")
        print(disasm(compiler, annotate=True))
        print("=== Вывод ВМ ===")
        run(compiler)
        return

    print("Мини-Python REPL (вариант 18: функции). Пустая строка — выход.")
    while True:
        try:
            line = input(">>> ")
        except EOFError:
            break
        if not line.strip():
            break
        try:
            compiler = compile_program(line)
            print(disasm(compiler, annotate=True))
            run(compiler)
        except Exception as exc:
            print(f"Ошибка: {exc}")


if __name__ == "__main__":
    main()
