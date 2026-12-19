"""Тестирование и замеры производительности для лабораторной работы № 12.

Вариант 18: Функции с аргументами и возвратом значения.
"""

from __future__ import annotations

import random
import statistics
import time
import unittest

from lab_work_12_01 import (
    Compiler,
    Instruction,
    compile_program,
    disasm,
    eval_ast,
    parse,
    run,
    tokenize,
)


def run_vm(source: str) -> list:
    compiler = compile_program(source)
    out: list = []
    run(compiler, capture_output=out)
    return out


def run_ast(source: str) -> list:
    stmts = parse(tokenize(source))
    return eval_ast(stmts)


class TestCompilerAndVM(unittest.TestCase):
    def test_reference_listing(self) -> None:
        """Эталонный листинг из методички: x = 3; print(x * x + 1)."""
        compiler = compile_program("x = 3; print(x * x + 1)")
        expected = [
            Instruction("LOAD_CONST", 0),
            Instruction("STORE_VAR", 0),
            Instruction("LOAD_VAR", 0),
            Instruction("LOAD_VAR", 0),
            Instruction("MUL", None),
            Instruction("LOAD_CONST", 1),
            Instruction("ADD", None),
            Instruction("PRINT", None),
            Instruction("HALT", None),
        ]
        self.assertEqual(compiler.code, expected)
        self.assertEqual(compiler.consts, [3, 1])
        self.assertEqual(compiler.names, {"x": 0})
        out: list = []
        run(compiler, capture_output=out)
        self.assertEqual(out, [10])

    def test_arithmetic_and_operand_order(self) -> None:
        src = "a = 10; b = 3; print(a - b); print(b - a); print(20 / 4); print(-a + b * 2)"
        self.assertEqual(run_vm(src), [7, -7, 5.0, -4])

    def test_assignment_chain_and_comparisons(self) -> None:
        src = """
        x = 5
        y = x + 2
        z = y * 3
        print(z)
        print(x < y)
        print(x == 5)
        print(x != 5)
        print(z >= 21)
        """
        self.assertEqual(run_vm(src), [21, True, True, False, True])

    def test_if_else_patches(self) -> None:
        src = """
        x = 7
        if x > 5 {
            r = 1
        } else {
            r = 2
        }
        print(r)
        if x < 5 {
            r = 10
        } else {
            r = 20
        }
        print(r)
        """
        self.assertEqual(run_vm(src), [1, 20])

    def test_nested_while_patches(self) -> None:
        src = """
        i = 0
        s = 0
        while i < 4 {
            j = 0
            while j < 3 {
                s = s + 1
                j = j + 1
            }
            i = i + 1
        }
        print(s)
        """
        self.assertEqual(run_vm(src), [12])

    def test_division_by_zero(self) -> None:
        with self.assertRaises(ZeroDivisionError):
            run_vm("x = 10 / 0; print(x)")

    def test_undeclared_variable(self) -> None:
        with self.assertRaises(NameError):
            run_vm("print(missing)")

    def test_stack_invariant_violation(self) -> None:
        compiler = Compiler()
        compiler.emit("LOAD_CONST", compiler.const_index(42))
        compiler.emit("HALT")
        with self.assertRaises(RuntimeError):
            run(compiler, capture_output=[])

    # --- Тесты варианта 18: функции с аргументами и возвратом значения ---

    def test_function_no_args(self) -> None:
        src = """
        def get_answer() {
            return 42
        }
        print(get_answer())
        """
        self.assertEqual(run_vm(src), [42])

    def test_function_with_args_and_return(self) -> None:
        src = """
        def add(a, b) {
            return a + b
        }
        def calc(x, y, z) {
            return add(x, y) * z - x
        }
        print(add(3, 4))
        print(calc(2, 5, 4))
        """
        self.assertEqual(run_vm(src), [7, 26])

    def test_function_locals_isolated_from_globals(self) -> None:
        src = """
        x = 100
        def f(x) {
            x = x + 1
            return x
        }
        print(f(5))
        print(x)
        """
        self.assertEqual(run_vm(src), [6, 100])

    def test_function_recursion_factorial(self) -> None:
        src = """
        def fact(n) {
            if n <= 1 {
                return 1
            }
            return n * fact(n - 1)
        }
        print(fact(0))
        print(fact(1))
        print(fact(6))
        """
        self.assertEqual(run_vm(src), [1, 1, 720])

    def test_function_implicit_none_return(self) -> None:
        src = """
        def noop(a) {
            b = a + 1
        }
        print(noop(5))
        """
        self.assertEqual(run_vm(src), [None])

    def test_function_wrong_arity(self) -> None:
        with self.assertRaises(TypeError):
            run_vm("def f(a, b) { return a + b }; print(f(1))")

    def test_return_outside_function(self) -> None:
        with self.assertRaises(SyntaxError):
            run_vm("return 5")

    def test_equivalence_50_random_programs(self) -> None:
        """50 случайных программ: интерпретация AST и стековая ВМ совпадают."""
        rng = random.Random(18)

        def gen_expr(vars_list: list[str], depth: int = 0) -> str:
            if depth >= 2 or rng.random() < 0.35:
                if vars_list and rng.random() < 0.5:
                    return rng.choice(vars_list)
                return str(rng.randint(1, 9))
            op = rng.choice(["+", "-", "*"])
            return f"({gen_expr(vars_list, depth + 1)} {op} {gen_expr(vars_list, depth + 1)})"

        for idx in range(50):
            v1, v2 = rng.randint(1, 10), rng.randint(1, 10)
            p1, p2 = rng.randint(1, 5), rng.randint(1, 5)
            limit = rng.randint(2, 6)
            cmp_op = rng.choice(["<", "<=", ">", ">="])
            body_expr = gen_expr(["a", "b"], 0)
            lines = [
                f"def fn(a, b) {{ return {body_expr} }}",
                f"x = {v1}",
                f"y = {v2}",
                f"z = fn({p1}, {p2})",
                f"if x {cmp_op} y {{ z = z + {gen_expr(['x', 'y'], 1)} }} else {{ z = z - {gen_expr(['x', 'y'], 1)} }}",
                f"i = 0",
                f"while i < {limit} {{ z = z + fn(i, 1); i = i + 1 }}",
                "print(z)",
            ]
            program = "\n".join(lines)
            ast_out = run_ast(program)
            vm_out = run_vm(program)
            self.assertEqual(vm_out, ast_out, msg=f"расхождение в программе #{idx}:\n{program}")


def run_benchmark(n: int = 2000, repeats: int = 5) -> None:
    """Сравнивает скорость CPython, интерпретатора AST и стековой ВМ."""
    source = f"""
def step(a, b) {{
    return a + b * 2
}}
i = 1
s = 0
while i <= {n} {{
    s = step(s, i)
    i = i + 1
}}
print(s)
"""
    stmts = parse(tokenize(source))
    compiler = compile_program(source)

    def cpython_impl() -> int:
        def step(a: int, b: int) -> int:
            return a + b * 2

        i = 1
        s = 0
        while i <= n:
            s = step(s, i)
            i = i + 1
        return s

    times_cpython: list[float] = []
    times_ast: list[float] = []
    times_vm: list[float] = []

    res_cpython = None
    res_ast = None
    res_vm = None

    for _ in range(repeats):
        t0 = time.perf_counter()
        res_cpython = cpython_impl()
        times_cpython.append((time.perf_counter() - t0) * 1000)

        t0 = time.perf_counter()
        res_ast = eval_ast(stmts)[0]
        times_ast.append((time.perf_counter() - t0) * 1000)

        out: list = []
        t0 = time.perf_counter()
        run(compiler, capture_output=out)
        res_vm = out[0]
        times_vm.append((time.perf_counter() - t0) * 1000)

    assert res_cpython == res_ast == res_vm

    avg_py = statistics.mean(times_cpython)
    avg_ast = statistics.mean(times_ast)
    avg_vm = statistics.mean(times_vm)

    print("\n=== Замеры производительности ===")
    print(f"Программа: цикл {n} итераций с вызовом функции step(a, b)")
    print(f"Размер байткода: {len(compiler.code)} инструкций, повторов: {repeats}")
    print(f"Контрольное значение: {res_vm}")
    print(f"{'Исполнитель':<24} {'Среднее, мс':>12} {'Отношение к CPython':>22}")
    print("-" * 60)
    print(f"{'CPython напрямую':<24} {avg_py:>12.4f} {1.0:>21.1f}x")
    print(f"{'Интерпретатор AST':<24} {avg_ast:>12.4f} {avg_ast / avg_py:>21.1f}x")
    print(f"{'Стековая ВМ (байткод)':<24} {avg_vm:>12.4f} {avg_vm / avg_py:>21.1f}x")
    print(f"Ускорение ВМ над AST: {avg_ast / avg_vm:.2f}x")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestCompilerAndVM)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if result.wasSuccessful():
        print("\n=== Эталонный листинг: x = 3; print(x * x + 1) ===")
        ref_compiler = compile_program("x = 3; print(x * x + 1)")
        print(disasm(ref_compiler, annotate=True))
        run_benchmark()
