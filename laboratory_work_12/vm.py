UNSET = object()


def run(compiler, out=None):
    stack = []
    vars_ = [UNSET] * len(compiler.names)
    frames = []
    code = compiler.code
    consts = compiler.consts
    funcs = compiler.funcs
    ip = 0
    show = out is None
    if out is None:
        out = []

    while ip < len(code):
        instr = code[ip]
        ip += 1
        op, arg = instr.op, instr.arg

        match op:
            case "LOAD_CONST":
                stack.append(consts[arg])
            case "LOAD_VAR":
                if vars_[arg] is UNSET:
                    raise NameError(f"переменная #{arg} не задана")
                stack.append(vars_[arg])
            case "STORE_VAR":
                vars_[arg] = stack.pop()
            case "LOAD_LOCAL":
                v = frames[-1][1][arg]
                if v is UNSET:
                    raise NameError(f"локальная переменная #{arg} не задана")
                stack.append(v)
            case "STORE_LOCAL":
                frames[-1][1][arg] = stack.pop()
            case "POP":
                stack.pop()
            case "UMINUS":
                stack.append(-stack.pop())
            case "ADD" | "SUB" | "MUL" | "DIV" | "EQ" | "NE" | "LT" | "LE" | "GT" | "GE":
                r = stack.pop()
                l = stack.pop()
                if op == "ADD":
                    stack.append(l + r)
                elif op == "SUB":
                    stack.append(l - r)
                elif op == "MUL":
                    stack.append(l * r)
                elif op == "DIV":
                    stack.append(l / r)
                elif op == "EQ":
                    stack.append(l == r)
                elif op == "NE":
                    stack.append(l != r)
                elif op == "LT":
                    stack.append(l < r)
                elif op == "LE":
                    stack.append(l <= r)
                elif op == "GT":
                    stack.append(l > r)
                elif op == "GE":
                    stack.append(l >= r)
            case "JUMP_IF_FALSE":
                if not stack.pop():
                    ip = arg
            case "JUMP_FWD" | "LOOP":
                ip = arg
            case "CALL":
                entry, arity, nloc, _ = funcs[arg]
                loc = [UNSET] * nloc
                for i in range(arity - 1, -1, -1):
                    loc[i] = stack.pop()
                frames.append((ip, loc))
                ip = entry
            case "RET":
                val = stack.pop()
                ip, _ = frames.pop()
                stack.append(val)
            case "PRINT":
                val = stack.pop()
                out.append(val)
                if show:
                    print(val)
            case "HALT":
                if stack:
                    raise RuntimeError("стек не пуст после HALT")
                break
            case _:
                raise RuntimeError(f"неизвестная инструкция: {op}")

    return out
