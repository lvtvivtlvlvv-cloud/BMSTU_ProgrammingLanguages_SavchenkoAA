import os
import sys

from ast_nodes import print_ast
from lexer import LexError, Lexer
from parser import ParseError, Parser


def main():
    default_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "example.src")
    path = sys.argv[1] if len(sys.argv) > 1 else default_file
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
