from ast_nodes import Node
from lexer import TYPES


class ParseError(Exception):
    def __init__(self, message, token):
        self.message = message
        self.token = token

    def __str__(self):
        return f"ParseError [{self.token.line}:{self.token.col}]: {self.message}"


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0):
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else self.tokens[-1]

    def advance(self):
        token = self.tokens[self.pos]
        if token.kind != "EOF":
            self.pos += 1
        return token

    def check(self, kind, value=None):
        token = self.tokens[self.pos]
        if token.kind != kind:
            return False
        if value is not None and token.value != value:
            return False
        return True

    def match(self, kind, value=None):
        if self.check(kind, value):
            return self.advance()
        return None

    def expect(self, kind, value=None):
        if not self.check(kind, value):
            raise ParseError("ожидалось " + (value if value else kind), self.tokens[self.pos])
        return self.advance()

    def parse_program(self):
        self.expect("KW", "программа")
        name = self.expect("ID").value
        self.expect("SEP", "{")
        body = []
        while not self.check("SEP", "}") and not self.check("EOF"):
            body.append(self.parse_stmt())
        self.expect("SEP", "}")
        end_token = self.tokens[self.pos]
        if end_token.value != "конец":
            raise ParseError("ожидалось конец", end_token)
        self.advance()
        return Node("P", name=name, body=body)

    def parse_stmt(self):
        token = self.tokens[self.pos]
        if token.kind == "KW":
            if token.value == "если":
                return self.parse_if()
            if token.value == "пока":
                return self.parse_while()
            if token.value == "печать":
                return self.parse_print()
            if token.value == "возврат":
                return self.parse_return()
        if token.kind == "SEP" and token.value == "{":
            return self.parse_block()
        if token.kind == "ID":
            if self.peek(1).value == ":":
                return self.parse_decl()
            return self.parse_assign()
        raise ParseError("ожидался оператор", token)

    def parse_decl(self):
        name = self.expect("ID").value
        self.expect("SEP", ":")
        type_token = self.tokens[self.pos]
        if type_token.kind != "KW" or type_token.value not in TYPES:
            raise ParseError("ожидался тип", type_token)
        self.advance()
        expr = self.parse_expr() if self.match("OP", "=") else None
        self.expect("SEP", ";")
        return Node("D", name=name, type=type_token.value, expr=expr)

    def parse_assign(self):
        name = self.expect("ID").value
        op_token = self.tokens[self.pos]
        if op_token.kind != "OP" or op_token.value not in ("=", "+=", "-="):
            raise ParseError("ожидался =, += или -=", op_token)
        self.advance()
        expr = self.parse_expr()
        self.expect("SEP", ";")
        return Node("A", name=name, op=op_token.value, expr=expr)

    def parse_if(self):
        self.expect("KW", "если")
        condition = self.parse_expr()
        self.expect("SEP", "{")
        then_body = []
        while not self.check("SEP", "}") and not self.check("EOF"):
            then_body.append(self.parse_stmt())
        self.expect("SEP", "}")
        else_body = []
        if self.match("KW", "иначе"):
            self.expect("SEP", "{")
            while not self.check("SEP", "}") and not self.check("EOF"):
                else_body.append(self.parse_stmt())
            self.expect("SEP", "}")
        return Node("I", cond=condition, then_body=then_body, else_body=else_body)

    def parse_while(self):
        self.expect("KW", "пока")
        condition = self.parse_expr()
        self.expect("SEP", "{")
        body = []
        while not self.check("SEP", "}") and not self.check("EOF"):
            body.append(self.parse_stmt())
        self.expect("SEP", "}")
        return Node("W", cond=condition, body=body)

    def parse_print(self):
        self.expect("KW", "печать")
        args = []
        if self.match("SEP", "("):
            args.append(self.parse_expr())
            while self.match("SEP", ","):
                args.append(self.parse_expr())
            self.expect("SEP", ")")
        self.expect("SEP", ";")
        return Node("O", args=args)

    def parse_return(self):
        self.expect("KW", "возврат")
        expr = None if self.check("SEP", ";") else self.parse_expr()
        self.expect("SEP", ";")
        return Node("R", expr=expr)

    def parse_block(self):
        self.expect("SEP", "{")
        stmts = []
        while not self.check("SEP", "}") and not self.check("EOF"):
            stmts.append(self.parse_stmt())
        self.expect("SEP", "}")
        return Node("B", body=stmts)

    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.match("OP", "||"):
            left = Node("E", op="||", left=left, right=self.parse_and())
        return left

    def parse_and(self):
        left = self.parse_cmp()
        while self.match("OP", "&&"):
            left = Node("E", op="&&", left=left, right=self.parse_cmp())
        return left

    def parse_cmp(self):
        left = self.parse_add()
        while (self.tokens[self.pos].kind == "OP"
               and self.tokens[self.pos].value in ("==", "!=", "<", ">", "<=", ">=")):
            op = self.advance().value
            left = Node("E", op=op, left=left, right=self.parse_add())
        return left

    def parse_add(self):
        left = self.parse_mul()
        while self.tokens[self.pos].kind == "OP" and self.tokens[self.pos].value in ("+", "-"):
            op = self.advance().value
            left = Node("E", op=op, left=left, right=self.parse_mul())
        return left

    def parse_mul(self):
        left = self.parse_unary()
        while self.tokens[self.pos].kind == "OP" and self.tokens[self.pos].value in ("*", "/", "%"):
            op = self.advance().value
            left = Node("E", op=op, left=left, right=self.parse_unary())
        return left

    def parse_unary(self):
        token = self.tokens[self.pos]
        if token.kind == "OP" and token.value in ("!", "-", "+"):
            self.advance()
            return Node("U", op=token.value, operand=self.parse_unary())
        return self.parse_primary()

    def parse_primary(self):
        token = self.tokens[self.pos]
        if token.kind == "INT":
            self.advance()
            raw = token.value.replace("_", "")
            if raw.lower().startswith("0x"):
                return Node("C", value=int(raw, 16))
            if raw.lower().startswith("0b"):
                return Node("C", value=int(raw, 2))
            return Node("C", value=int(raw, 10))
        if token.kind == "FLOAT":
            self.advance()
            return Node("C", value=float(token.value.replace("_", "")))
        if token.kind == "STR":
            self.advance()
            return Node("S", value=token.value)
        if token.kind == "ID":
            self.advance()
            return Node("V", name=token.value)
        if token.kind == "SEP" and token.value == "(":
            self.advance()
            expr = self.parse_expr()
            self.expect("SEP", ")")
            return expr
        raise ParseError("ожидалось выражение", token)
