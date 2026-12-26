import os
import sys

from lexer import Lexer
from tokens import LexError


def print_tokens(tokens):
    fmt = "{:>4}  {:<6}  {:<28}  {:>6}  {:>7}"
    print(fmt.format("N", "Тип", "Значение", "Строка", "Столбец"))
    print("-" * 62)
    for i, token in enumerate(tokens, 1):
        print(fmt.format(i, token.kind, repr(token.value), token.line, token.col))


def main():
    default_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "programm.bmstu")
    path = sys.argv[1] if len(sys.argv) > 1 else default_file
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
