import re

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
    for match in TOKEN_RE.finditer(source):
        kind = match.lastgroup
        val = match.group()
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
            expr = self.parse_expr()
            self.expect("RPAREN")
            return Print(expr)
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
