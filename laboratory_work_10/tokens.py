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
        return f"LexError [{self.line}:{self.col}]: {self.message}"


class Token:
    def __init__(self, kind, value, line, col):
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return f"{self.kind}:{self.value}@{self.line}:{self.col}"
