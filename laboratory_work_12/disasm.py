def disasm(compiler):
    lines = []
    for i, instr in enumerate(compiler.code):
        arg = "" if instr.arg is None else f"  {instr.arg}"
        lines.append(f"{i:2d}  {instr.op:<14}{arg}")
    return "\n".join(lines)
