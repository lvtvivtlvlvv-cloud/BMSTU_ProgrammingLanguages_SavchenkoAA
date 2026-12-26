import os
import sys

KEYWORDS = {"программа", "если", "иначе", "пока", "печать", "возврат",
            "целое", "цел", "вещ", "вещественное", "строка"}
SINGLE_OPS = set("+-*/%=<>!&|")
SEPARATORS = set("(){}[],;.:")
DOUBLE_OPS = {"==", "!=", "<=", ">=", "+=", "-=", "&&", "||", "++"}
TYPES = ("целое", "цел", "вещ", "вещественное", "строка")


class LexError(Exception):
    def __init__(self, message, line, col):
        self.message = message
        self.line = line
        self.col = col

    def __str__(self):
        return "LexError [{}:{}]: {}".format(self.line, self.col, self.message)


class ParseError(Exception):
    def __init__(self, message, token):
        self.message = message
        self.token = token

    def __str__(self):
        return "ParseError [{}:{}]: {}".format(self.token.line, self.token.col, self.message)


class Token:
    def __init__(self, kind, value, line, col):
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col


class Lexer:
    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1

    def advance(self):
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def peek(self, offset=0):
        idx = self.pos + offset
        if idx < len(self.source):
            return self.source[idx]
        return ""

    def tokenize(self):
        tokens = []
        while self.pos < len(self.source):
            ch = self.peek()
            if ch in " \t\r\n":
                self.advance()
            elif ch == "/" and self.peek(1) == "/":
                while self.peek() and self.peek() != "\n":
                    self.advance()
            elif ch == "/" and self.peek(1) == "*":
                start_line, start_col = self.line, self.col
                self.advance()
                self.advance()
                while self.peek():
                    if self.peek() == "*" and self.peek(1) == "/":
                        self.advance()
                        self.advance()
                        break
                    self.advance()
                else:
                    raise LexError("незакрытый комментарий", start_line, start_col)
            elif ch.isdigit() or (ch == "." and self.peek(1).isdigit()):
                tokens.append(self.read_number())
            elif ch.isalpha() or ch == "_":
                tokens.append(self.read_word())
            elif ch == '"':
                tokens.append(self.read_string())
            elif ch in SINGLE_OPS:
                start_line, start_col = self.line, self.col
                first = self.advance()
                if self.peek() and first + self.peek() in DOUBLE_OPS:
                    first += self.advance()
                tokens.append(Token("OP", first, start_line, start_col))
            elif ch in SEPARATORS:
                start_line, start_col = self.line, self.col
                tokens.append(Token("SEP", self.advance(), start_line, start_col))
            else:
                raise LexError("недопустимый символ " + repr(ch), self.line, self.col)
        tokens.append(Token("EOF", "", self.line, self.col))
        return tokens

    def read_word(self):
        start_line, start_col, start_pos = self.line, self.col, self.pos
        while self.peek() and (self.peek().isalnum() or self.peek() == "_"):
            self.advance()
        value = self.source[start_pos:self.pos]
        if value in KEYWORDS:
            return Token("KW", value, start_line, start_col)
        return Token("ID", value, start_line, start_col)

    def read_digits(self, alphabet):
        digits_in_group = 0
        while True:
            ch = self.peek()
            if ch and ch in alphabet:
                self.advance()
                digits_in_group += 1
            elif ch == "_":
                err_line, err_col = self.line, self.col
                if digits_in_group == 0:
                    raise LexError("разделитель в начале числа", err_line, err_col)
                if not self.peek(1) or self.peek(1) not in alphabet:
                    raise LexError("после _ нужна цифра", err_line, err_col)
                self.advance()
                digits_in_group = 0
            else:
                break

    def read_number(self):
        start_line, start_col, start_pos = self.line, self.col, self.pos
        if self.peek() == "0" and self.peek(1) and self.peek(1) in "xXbB":
            prefix = self.advance() + self.advance()
            alphabet = "0123456789abcdefABCDEF" if prefix.lower() == "0x" else "01"
            if not self.peek() or self.peek() not in alphabet:
                raise LexError("после " + prefix + " нужна цифра", self.line, self.col)
            self.read_digits(alphabet)
        else:
            self.read_digits("0123456789")
            if self.peek() == "." and self.peek(1).isdigit():
                self.advance()
                self.read_digits("0123456789")
            if self.peek() and self.peek() in "eE":
                self.advance()
                if self.peek() and self.peek() in "+-":
                    self.advance()
                if not self.peek().isdigit():
                    raise LexError("в экспоненте нужна цифра", self.line, self.col)
                self.read_digits("0123456789")
        value = self.source[start_pos:self.pos]
        if any(ch in ".eE" for ch in value):
            return Token("FLOAT", value, start_line, start_col)
        return Token("INT", value, start_line, start_col)

    def read_string(self):
        start_line, start_col = self.line, self.col
        self.advance()
        chars = []
        escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
        while True:
            ch = self.peek()
            if not ch:
                raise LexError("строка не закрыта", start_line, start_col)
            if ch == "\n":
                raise LexError("перевод строки в строке", self.line, self.col)
            if ch == '"':
                self.advance()
                return Token("STR", "".join(chars), start_line, start_col)
            if ch == "\\":
                self.advance()
                esc = self.peek()
                if esc not in escapes:
                    raise LexError("неверная escape-последовательность", self.line, self.col)
                chars.append(escapes[esc])
                self.advance()
            else:
                chars.append(self.advance())


class Node:
    def __init__(self, kind, **fields):
        self.kind = kind
        for name, value in fields.items():
            setattr(self, name, value)


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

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
        expr = None
        if self.match("OP", "="):
            expr = self.parse_expr()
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
        expr = None
        if not self.check("SEP", ";"):
            expr = self.parse_expr()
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


def print_ast(node, depth=0):
    indent = "   " * depth
    kind = node.kind
    if kind == "C":
        print(indent + "C[" + str(node.value) + "]")
    elif kind == "S":
        print(indent + "S[" + node.value + "]")
    elif kind == "V":
        print(indent + "V[" + node.name + "]")
    elif kind == "E":
        print(indent + "E[" + node.op + "]")
        print_ast(node.left, depth + 1)
        print_ast(node.right, depth + 1)
    elif kind == "U":
        print(indent + "U[" + node.op + "]")
        print_ast(node.operand, depth + 1)
    elif kind == "P":
        print(indent + "P[" + node.name + "]")
        for stmt in node.body:
            print_ast(stmt, depth + 1)
    elif kind == "D":
        print(indent + "D[" + node.name + ":" + node.type + "]")
        if node.expr:
            print_ast(node.expr, depth + 1)
    elif kind == "A":
        print(indent + "A[" + node.name + node.op + "]")
        print_ast(node.expr, depth + 1)
    elif kind == "I":
        print(indent + "I")
        print_ast(node.cond, depth + 1)
        for stmt in node.then_body:
            print_ast(stmt, depth + 1)
        for stmt in node.else_body:
            print_ast(stmt, depth + 1)
    elif kind == "W":
        print(indent + "W")
        print_ast(node.cond, depth + 1)
        for stmt in node.body:
            print_ast(stmt, depth + 1)
    elif kind == "O":
        print(indent + "O")
        for arg in node.args:
            print_ast(arg, depth + 1)
    elif kind == "R":
        print(indent + "R")
        if node.expr:
            print_ast(node.expr, depth + 1)
    elif kind == "B":
        print(indent + "B")
        for stmt in node.body:
            print_ast(stmt, depth + 1)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "example.src")
    try:
        source = open(path, encoding="utf-8").read()
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse_program()
    except (LexError, ParseError) as err:
        print(err)
        return 1
    print_ast(ast)
    return 0


if __name__ == "__main__":
    sys.exit(main())
