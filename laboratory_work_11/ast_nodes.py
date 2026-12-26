class Node:
    def __init__(self, kind, **fields):
        self.kind = kind
        for name, value in fields.items():
            setattr(self, name, value)


def print_ast(node, depth=0):
    indent = "   " * depth
    kind = node.kind
    if kind == "C":
        print(indent + "C[" + str(node.value) + "]")
    elif kind == "S":
        print(indent + "S[" + node.value + "]")
    elif kind == "V":
        print(indent + "V[" + node.name + "]")
    elif kind == "E":
        print(indent + "E[" + node.op + "]")
        print_ast(node.left, depth + 1)
        print_ast(node.right, depth + 1)
    elif kind == "U":
        print(indent + "U[" + node.op + "]")
        print_ast(node.operand, depth + 1)
    elif kind == "P":
        print(indent + "P[" + node.name + "]")
        for stmt in node.body:
            print_ast(stmt, depth + 1)
    elif kind == "D":
        print(indent + "D[" + node.name + ":" + node.type + "]")
        if node.expr:
            print_ast(node.expr, depth + 1)
    elif kind == "A":
        print(indent + "A[" + node.name + node.op + "]")
        print_ast(node.expr, depth + 1)
    elif kind == "I":
        print(indent + "I")
        print_ast(node.cond, depth + 1)
        for stmt in node.then_body:
            print_ast(stmt, depth + 1)
        for stmt in node.else_body:
            print_ast(stmt, depth + 1)
    elif kind == "W":
        print(indent + "W")
        print_ast(node.cond, depth + 1)
        for stmt in node.body:
            print_ast(stmt, depth + 1)
    elif kind == "O":
        print(indent + "O")
        for arg in node.args:
            print_ast(arg, depth + 1)
    elif kind == "R":
        print(indent + "R")
        if node.expr:
            print_ast(node.expr, depth + 1)
    elif kind == "B":
        print(indent + "B")
        for stmt in node.body:
            print_ast(stmt, depth + 1)
