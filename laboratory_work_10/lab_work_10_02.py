import lab_work_10_01 as lexer_module

test_cases = [
    "x = 1_000_000;",
    "y = 0xFF_FF;",
    "z = 0b1010_0101;",
    "w = 3.14_15;",
    "q = 1e-1_0;",
    "r = 1_0.2_5e+2;",
    "_100 = 5;",
    "// 1_000\nx = 1;",
    's = "a\\nb";',
    "если (x <= 1_0) { x += 1; }",
    "1_;",
    "0x_1F;",
    "1__0;",
    'x = "abc;',
    "x = $;",
    "/* abc",
]

for index, source in enumerate(test_cases, 1):
    print("---", index, repr(source))
    try:
        tokens = lexer_module.Lexer(source).tokenize()
        for token in tokens:
            print("{:<6} {:<20} {}:{}".format(token.kind, repr(token.value), token.line, token.col))
    except lexer_module.LexError as err:
        print(err)
