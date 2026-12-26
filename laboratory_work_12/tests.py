import random
import time
import unittest

from compiler import Compiler, Instruction, compile_program
from disasm import disasm
from frontend import eval_ast, parse, tokenize
from vm import run


def run_vm(src):
    return run(compile_program(src), out=[])


def run_ast(src):
    return eval_ast(parse(tokenize(src)))


class TestLab12(unittest.TestCase):
    def test_ref_listing(self):
        compiler = compile_program("x = 3; print(x * x + 1)")
        self.assertEqual(compiler.code, [
            Instruction("LOAD_CONST", 0),
            Instruction("STORE_VAR", 0),
            Instruction("LOAD_VAR", 0),
            Instruction("LOAD_VAR", 0),
            Instruction("MUL"),
            Instruction("LOAD_CONST", 1),
            Instruction("ADD"),
            Instruction("PRINT"),
            Instruction("HALT"),
        ])
        self.assertEqual(run(compiler, out=[]), [10])

    def test_ops(self):
        self.assertEqual(run_vm("a = 10; b = 3; print(a - b); print(b - a); print(20 / 4); print(-a)"), [7, -7, 5.0, -10])

    def test_if_while(self):
        src = """
        i = 0; s = 0
        while i < 4 {
            j = 0
            while j < 3 { s = s + 1; j = j + 1 }
            i = i + 1
        }
        if s == 12 { print(1) } else { print(0) }
        """
        self.assertEqual(run_vm(src), [1])

    def test_errors(self):
        with self.assertRaises(ZeroDivisionError):
            run_vm("x = 1 / 0")
        with self.assertRaises(NameError):
            run_vm("print(nope)")
        compiler = Compiler()
        compiler.emit("LOAD_CONST", compiler.const_index(5))
        compiler.emit("HALT")
        with self.assertRaises(RuntimeError):
            run(compiler, out=[])

    def test_funcs(self):
        src = """
        x = 100
        def add(a, b) { return a + b }
        def f(x) { x = x + 1; return x }
        def fact(n) {
            if n <= 1 { return 1 }
            return n * fact(n - 1)
        }
        def noop() { a = 1 }
        print(add(3, 4))
        print(f(5))
        print(x)
        print(fact(6))
        print(noop())
        """
        self.assertEqual(run_vm(src), [7, 6, 100, 720, None])

    def test_func_errors(self):
        with self.assertRaises(TypeError):
            run_vm("def f(a, b) { return a + b }; print(f(1))")
        with self.assertRaises(SyntaxError):
            run_vm("return 1")

    def test_50_random(self):
        rng = random.Random(18)

        def expr(vs, d=0):
            if d >= 2 or rng.random() < 0.4:
                return rng.choice(vs) if vs and rng.random() < 0.5 else str(rng.randint(1, 9))
            return f"({expr(vs, d + 1)} {rng.choice(['+', '-', '*'])} {expr(vs, d + 1)})"

        for _ in range(50):
            src = "\n".join([
                f"def fn(a, b) {{ return {expr(['a', 'b'])} }}",
                f"x = {rng.randint(1, 10)}; y = {rng.randint(1, 10)}",
                f"z = fn({rng.randint(1, 5)}, {rng.randint(1, 5)})",
                f"if x < y {{ z = z + 1 }} else {{ z = z - 1 }}",
                f"i = 0; while i < {rng.randint(2, 6)} {{ z = z + fn(i, 1); i = i + 1 }}",
                "print(z)",
            ])
            self.assertEqual(run_vm(src), run_ast(src))


def bench(n=2000, k=5):
    src = f"""
def step(a, b) {{ return a + b * 2 }}
i = 1
s = 0
while i <= {n} {{
    s = step(s, i)
    i = i + 1
}}
print(s)
"""
    stmts = parse(tokenize(src))
    compiler = compile_program(src)

    def py_run():
        def step(a, b):
            return a + b * 2
        i = 1
        s = 0
        while i <= n:
            s = step(s, i)
            i = i + 1
        return s

    t_py = t_ast = t_vm = 0.0
    for _ in range(k):
        t = time.perf_counter(); r1 = py_run(); t_py += time.perf_counter() - t
        t = time.perf_counter(); r2 = eval_ast(stmts)[0]; t_ast += time.perf_counter() - t
        t = time.perf_counter(); r3 = run(compiler, out=[])[0]; t_vm += time.perf_counter() - t

    assert r1 == r2 == r3
    print(f"\nCPython: {t_py / k * 1000:.4f} мс")
    print(f"AST:     {t_ast / k * 1000:.4f} мс")
    print(f"VM:      {t_vm / k * 1000:.4f} мс")


if __name__ == "__main__":
    res = unittest.main(exit=False, verbosity=2).result
    if res.wasSuccessful():
        print("\n" + disasm(compile_program("x = 3; print(x * x + 1)")))
        bench()
