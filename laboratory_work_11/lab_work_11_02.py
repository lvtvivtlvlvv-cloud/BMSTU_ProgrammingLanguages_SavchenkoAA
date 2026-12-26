import lab_work_11_01 as parser_module

passed = 0
failed = 0


def run_parser(source):
    try:
        tokens = parser_module.Lexer(source).tokenize()
        return parser_module.Parser(tokens).parse_program(), None
    except (parser_module.LexError, parser_module.ParseError) as err:
        return None, str(err)


def check(number, condition, description):
    global passed, failed
    if condition:
        passed += 1
        print("OK  ", number, description)
    else:
        failed += 1
        print("FAIL", number, description)


def wrap_program(body):
    return "программа T {\n" + body + "\n} конец"


tree, err = run_parser(wrap_program("x : целое = 2;"))
check(1, tree and tree.name == "T" and tree.body[0].name == "x", "имя программы и объявление")

tree, err = run_parser(wrap_program("x : вещ;"))
check(2, tree and tree.body[0].type == "вещ" and tree.body[0].expr is None, "тип без значения")

tree, err = run_parser(wrap_program("x : целое = 3;"))
check(3, tree and tree.body[0].expr.kind == "C" and tree.body[0].expr.value == 3, "целое 3")

tree, err = run_parser(wrap_program("x : целое = 0x1F;"))
check(4, tree and tree.body[0].expr.value == 31, "0x1F -> 31")

tree, err = run_parser(wrap_program("x : целое = 0b1010;"))
check(5, tree and tree.body[0].expr.value == 10, "0b1010 -> 10")

tree, err = run_parser(wrap_program("x : вещ = 1e-5;"))
check(6, tree and abs(tree.body[0].expr.value - 1e-5) < 1e-12, "1e-5")

tree, err = run_parser(wrap_program("x = 2 + 3 * 4;"))
check(7, tree and tree.body[0].expr.op == "+" and tree.body[0].expr.right.op == "*", "приоритет * над +")

tree, err = run_parser(wrap_program("x = 1 - 2 - 3;"))
check(8, tree and tree.body[0].expr.op == "-" and tree.body[0].expr.left.op == "-", "левая ассоциативность")

tree, err = run_parser(wrap_program("x = (1 + 2) * 3;"))
check(9, tree and tree.body[0].expr.op == "*" and tree.body[0].expr.left.op == "+", "скобки")

tree, err = run_parser(wrap_program("x = -y;"))
check(10, tree and tree.body[0].expr.kind == "U" and tree.body[0].expr.op == "-", "унарный минус")

tree, err = run_parser(wrap_program("x = a || b && c;"))
check(11, tree and tree.body[0].expr.op == "||" and tree.body[0].expr.right.op == "&&", "уровни или/и")

tree, err = run_parser(wrap_program('если (x < 1) { печать("a"); } иначе { печать("b"); }'))
check(12, tree and tree.body[0].kind == "I" and len(tree.body[0].else_body) == 1, "если/иначе")

tree, err = run_parser(wrap_program("пока (x < 5) { x += 1; }"))
check(13, tree and tree.body[0].kind == "W" and tree.body[0].body[0].op == "+=", "пока и +=")

tree, err = run_parser(wrap_program("печать;"))
check(14, tree and tree.body[0].kind == "O" and tree.body[0].args == [], "печать без аргументов")

tree, err = run_parser(wrap_program("печать(x, 1);"))
check(15, tree and len(tree.body[0].args) == 2, "печать с аргументами")

tree, err = run_parser(wrap_program("возврат;"))
check(16, tree and tree.body[0].kind == "R" and tree.body[0].expr is None, "возврат без значения")

tree, err = run_parser(wrap_program("x = 1"))
check(17, err is not None and err.startswith("ParseError") and "ожидалось ;" in err, "нет ; -> ParseError")

tree, err = run_parser("программа T {\n  x = $;\n} конец")
check(18, err is not None and err.startswith("LexError") and "[2:7]" in err, "$ -> LexError [2:7]")

print("итог: {}/{}".format(passed, passed + failed))
