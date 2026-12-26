import sys

KEYWORDS = {"если", "иначе", "пока", "возврат", "функция", "истина", "ложь", "программа"}
SINGLE_OPS = set("+-*/%=<>!&|")
SEPARATORS = set("(){}[],;.:")
DOUBLE_OPS = {"==", "!=", "<=", ">=", "+=", "-=", "&&", "||", "++"}


class LexError(Exception):
    def __init__(self, message, line, col):
        self.message = message
        self.line = line
        self.col = col

    def __str__(self):
        return "LexError [{}:{}]: {}".format(self.line, self.col, self.message)


class Token:
    def __init__(self, kind, value, line, col):
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return "{}:{}@{}:{}".format(self.kind, self.value, self.line, self.col)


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
                self.skip_line_comment()
            elif ch == "/" and self.peek(1) == "*":
                self.skip_block_comment()
            elif ch.isdigit() or (ch == "." and self.peek(1).isdigit()):
                tokens.append(self.read_number())
            elif ch.isalpha() or ch == "_":
                tokens.append(self.read_word())
            elif ch == '"':
                tokens.append(self.read_string())
            elif ch in SINGLE_OPS:
                tokens.append(self.read_operator())
            elif ch in SEPARATORS:
                tokens.append(Token("SEP", self.advance(), self.line, self.col - 1))
            else:
                raise LexError("недопустимый символ " + repr(ch), self.line, self.col)
        tokens.append(Token("EOF", "", self.line, self.col))
        return tokens

    def skip_line_comment(self):
        while self.peek() and self.peek() != "\n":
            self.advance()

    def skip_block_comment(self):
        start_line, start_col = self.line, self.col
        self.advance()
        self.advance()
        while self.peek():
            if self.peek() == "*" and self.peek(1) == "/":
                self.advance()
                self.advance()
                return
            self.advance()
        raise LexError("незакрытый комментарий", start_line, start_col)

    def read_operator(self):
        start_line, start_col = self.line, self.col
        first = self.advance()
        if self.peek() and first + self.peek() in DOUBLE_OPS:
            second = self.advance()
            return Token("OP", first + second, start_line, start_col)
        return Token("OP", first, start_line, start_col)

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


def print_tokens(tokens):
    fmt = "{:>4}  {:<6}  {:<28}  {:>6}  {:>7}"
    print(fmt.format("N", "Тип", "Значение", "Строка", "Столбец"))
    print("-" * 62)
    for i, token in enumerate(tokens, 1):
        print(fmt.format(i, token.kind, repr(token.value), token.line, token.col))


def main():
    import os
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "programm.bmstu")
    try:
        source = open(path, encoding="utf-8").read()
        tokens = Lexer(source).tokenize()
    except LexError as err:
        print(err)
        return 1
    print_tokens(tokens)
    return 0


if __name__ == "__main__":
    sys.exit(main())
