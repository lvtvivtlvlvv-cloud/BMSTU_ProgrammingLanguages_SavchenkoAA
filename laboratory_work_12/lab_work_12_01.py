from dataclasses import dataclass
import re
import sys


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


TOKEN_RE = re.compile(
    r"(?P<NUMBER>\d+(?:\.\d+)?)"
    r"|(?P<OP>==|!=|<=|>=|[+\-*/=<>])"
    r"|(?P<LPAREN>\()"
    r"|(?P<RPAREN>\))"
    r"|(?P<LBRACE>\{)"
    r"|(?P<RBRACE>\})"
    r"|(?P<COMMA>,)"
    r"|(?P<SEMI>;)"
    r"|(?P<SKIP>[ \t\r\n]+)"
    r"|(?P<COMMENT>#[^\n]*)"
    r"|(?P<IDENT>[A-Za-z_А-Яа-яЁё][A-Za-z0-9_А-Яа-яЁё]*)"
    r"|(?P<BAD>.)"
)

KEYWORDS = {"if", "else", "while", "print", "def", "return"}


def tokenize(source):
    tokens = []
    for m in TOKEN_RE.finditer(source):
        kind = m.lastgroup
        val = m.group()
        if kind in ("SKIP", "COMMENT"):
            continue
        if kind == "IDENT" and val in KEYWORDS:
            kind = val.upper()
        elif kind == "BAD":
            raise SyntaxError(f"неизвестный символ {val!r}")
        tokens.append((kind, val))
    tokens.append(("EOF", ""))
    return tokens


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    def peek(self, k=0):
        idx = self.i + k
        return self.tokens[idx] if idx < len(self.tokens) else ("EOF", "")

    def next(self):
        tok = self.tokens[self.i]
        self.i += 1
        return tok

    def match(self, kind, val=None):
        tk, tv = self.peek()
        if tk == kind and (val is None or tv == val):
            return self.next()
        return None

    def expect(self, kind, val=None):
        tok = self.match(kind, val)
        if tok is None:
            raise SyntaxError(f"ожидалось {kind} {val or ''}, получено {self.peek()}")
        return tok

    def parse_program(self):
        out = []
        while self.peek()[0] != "EOF":
            while self.match("SEMI"):
                pass
            if self.peek()[0] == "EOF":
                break
            out.append(self.parse_stmt())
            while self.match("SEMI"):
                pass
        return out

    def parse_block(self):
        self.expect("LBRACE")
        out = []
        while self.peek()[0] not in ("RBRACE", "EOF"):
            while self.match("SEMI"):
                pass
            if self.peek()[0] in ("RBRACE", "EOF"):
                break
            out.append(self.parse_stmt())
            while self.match("SEMI"):
                pass
        self.expect("RBRACE")
        return out

    def parse_stmt(self):
        tk = self.peek()[0]
        if tk == "DEF":
            self.next()
            name = self.expect("IDENT")[1]
            self.expect("LPAREN")
            params = []
            if self.peek()[0] != "RPAREN":
                params.append(self.expect("IDENT")[1])
                while self.match("COMMA"):
                    params.append(self.expect("IDENT")[1])
            self.expect("RPAREN")
            return FuncDef(name, params, self.parse_block())
        if tk == "RETURN":
            self.next()
            if self.peek()[0] in ("SEMI", "RBRACE", "EOF"):
                return Return(None)
            return Return(self.parse_expr())
        if tk == "PRINT":
            self.next()
            self.expect("LPAREN")
            e = self.parse_expr()
            self.expect("RPAREN")
            return Print(e)
        if tk == "IF":
            self.next()
            cond = self.parse_expr()
            then_b = self.parse_block()
            else_b = self.parse_block() if self.match("ELSE") else []
            return If(cond, then_b, else_b)
        if tk == "WHILE":
            self.next()
            cond = self.parse_expr()
            return While(cond, self.parse_block())
        if tk == "IDENT" and self.peek(1) == ("OP", "="):
            name = self.next()[1]
            self.next()
            return Assign(name, self.parse_expr())
        return ExprStmt(self.parse_expr())

    def parse_expr(self):
        node = self.parse_add()
        while self.peek()[0] == "OP" and self.peek()[1] in ("==", "!=", "<", "<=", ">", ">="):
            op = self.next()[1]
            node = BinOp(op, node, self.parse_add())
        return node

    def parse_add(self):
        node = self.parse_mul()
        while self.peek()[0] == "OP" and self.peek()[1] in ("+", "-"):
            op = self.next()[1]
            node = BinOp(op, node, self.parse_mul())
        return node

    def parse_mul(self):
        node = self.parse_unary()
        while self.peek()[0] == "OP" and self.peek()[1] in ("*", "/"):
            op = self.next()[1]
            node = BinOp(op, node, self.parse_unary())
        return node

    def parse_unary(self):
        if self.peek() == ("OP", "-"):
            self.next()
            return UnaryOp("-", self.parse_unary())
        return self.parse_primary()

    def parse_primary(self):
        tk, tv = self.peek()
        if tk == "NUMBER":
            self.next()
            return Number(float(tv) if "." in tv else int(tv))
        if tk == "IDENT":
            name = self.next()[1]
            if self.match("LPAREN"):
                args = []
                if self.peek()[0] != "RPAREN":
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
        raise SyntaxError(f"неожиданный токен {self.peek()}")


def parse(tokens):
    return Parser(tokens).parse_program()


class ReturnValue(Exception):
    def __init__(self, value):
        self.value = value


def eval_ast(stmts):
    globs = {}
    funcs = {}
    out = []

    def calc(node, loc):
        match node:
            case Number(v):
                return v
            case Variable(name):
                if loc is not None and name in loc:
                    return loc[name]
                if name in globs:
                    return globs[name]
                raise NameError(name)
            case UnaryOp("-", x):
                return -calc(x, loc)
            case BinOp(op, l, r):
                a, b = calc(l, loc), calc(r, loc)
                return {
                    "+": lambda: a + b,
                    "-": lambda: a - b,
                    "*": lambda: a * b,
                    "/": lambda: a / b,
                    "==": lambda: a == b,
                    "!=": lambda: a != b,
                    "<": lambda: a < b,
                    "<=": lambda: a <= b,
                    ">": lambda: a > b,
                    ">=": lambda: a >= b,
                }[op]()
            case FuncCall(name, args):
                fn = funcs[name]
                if len(args) != len(fn.params):
                    raise TypeError(f"{name}: неверное число аргументов")
                env = {p: calc(a, loc) for p, a in zip(fn.params, args)}
                try:
                    for s in fn.body:
                        exec_s(s, env)
                except ReturnValue as rv:
                    return rv.value
                return None

    def exec_s(node, loc):
        match node:
            case Assign(name, expr):
                v = calc(expr, loc)
                if loc is not None:
                    loc[name] = v
                else:
                    globs[name] = v
            case Print(expr):
                out.append(calc(expr, loc))
            case If(cond, then_b, else_b):
                for s in (then_b if calc(cond, loc) else else_b):
                    exec_s(s, loc)
            case While(cond, body):
                while calc(cond, loc):
                    for s in body:
                        exec_s(s, loc)
            case FuncDef(name, _, _):
                funcs[name] = node
            case Return(expr):
                raise ReturnValue(None if expr is None else calc(expr, loc))
            case ExprStmt(expr):
                calc(expr, loc)

    for s in stmts:
        exec_s(s, None)
    return out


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
    c = Compiler()
    for s in parse(tokenize(source)):
        c.compile_stmt(s)
    c.emit("HALT")
    return c


UNSET = object()


def run(compiler, out=None):
    stack = []
    vars_ = [UNSET] * len(compiler.names)
    frames = []
    code = compiler.code
    consts = compiler.consts
    funcs = compiler.funcs
    ip = 0
    show = out is None
    if out is None:
        out = []

    while ip < len(code):
        instr = code[ip]
        ip += 1
        op, arg = instr.op, instr.arg

        match op:
            case "LOAD_CONST":
                stack.append(consts[arg])
            case "LOAD_VAR":
                if vars_[arg] is UNSET:
                    raise NameError(f"переменная #{arg} не задана")
                stack.append(vars_[arg])
            case "STORE_VAR":
                vars_[arg] = stack.pop()
            case "LOAD_LOCAL":
                v = frames[-1][1][arg]
                if v is UNSET:
                    raise NameError(f"локальная переменная #{arg} не задана")
                stack.append(v)
            case "STORE_LOCAL":
                frames[-1][1][arg] = stack.pop()
            case "POP":
                stack.pop()
            case "UMINUS":
                stack.append(-stack.pop())
            case "ADD" | "SUB" | "MUL" | "DIV" | "EQ" | "NE" | "LT" | "LE" | "GT" | "GE":
                r = stack.pop()
                l = stack.pop()
                if op == "ADD":
                    stack.append(l + r)
                elif op == "SUB":
                    stack.append(l - r)
                elif op == "MUL":
                    stack.append(l * r)
                elif op == "DIV":
                    stack.append(l / r)
                elif op == "EQ":
                    stack.append(l == r)
                elif op == "NE":
                    stack.append(l != r)
                elif op == "LT":
                    stack.append(l < r)
                elif op == "LE":
                    stack.append(l <= r)
                elif op == "GT":
                    stack.append(l > r)
                elif op == "GE":
                    stack.append(l >= r)
            case "JUMP_IF_FALSE":
                if not stack.pop():
                    ip = arg
            case "JUMP_FWD" | "LOOP":
                ip = arg
            case "CALL":
                entry, arity, nloc, _ = funcs[arg]
                loc = [UNSET] * nloc
                for i in range(arity - 1, -1, -1):
                    loc[i] = stack.pop()
                frames.append((ip, loc))
                ip = entry
            case "RET":
                val = stack.pop()
                ip, _ = frames.pop()
                stack.append(val)
            case "PRINT":
                val = stack.pop()
                out.append(val)
                if show:
                    print(val)
            case "HALT":
                if stack:
                    raise RuntimeError("стек не пуст после HALT")
                break
            case _:
                raise RuntimeError(f"неизвестная инструкция: {op}")

    return out


def disasm(compiler):
    lines = []
    for i, instr in enumerate(compiler.code):
        arg = "" if instr.arg is None else f"  {instr.arg}"
        lines.append(f"{i:2d}  {instr.op:<14}{arg}")
    return "\n".join(lines)


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            c = compile_program(f.read())
        print(disasm(c))
        print("---")
        run(c)
        return

    while True:
        try:
            line = input(">>> ")
        except EOFError:
            break
        if not line.strip():
            break
        try:
            c = compile_program(line)
            print(disasm(c))
            run(c)
        except Exception as e:
            print("Ошибка:", e)


if __name__ == "__main__":
    main()
