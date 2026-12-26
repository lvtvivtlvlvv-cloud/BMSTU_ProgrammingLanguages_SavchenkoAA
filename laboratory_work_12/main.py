import os
import sys

from compiler import compile_program
from disasm import disasm
from vm import run


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            compiler = compile_program(f.read())
        print(disasm(compiler))
        print("---")
        run(compiler)
        return

    default_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "example.src")
    if os.path.exists(default_file):
        with open(default_file, encoding="utf-8") as f:
            compiler = compile_program(f.read())
        print(disasm(compiler))
        print("---")
        run(compiler)
        return

    while True:
        try:
            line = input(">>> ")
        except EOFError:
            break
        if not line.strip():
            break
        try:
            compiler = compile_program(line)
            print(disasm(compiler))
            run(compiler)
        except Exception as err:
            print("Ошибка:", err)


if __name__ == "__main__":
    main()
