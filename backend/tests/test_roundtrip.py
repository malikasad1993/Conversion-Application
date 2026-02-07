from app.core.psuedo.parser import parse_pseudocode
from app.core.python.parser import parse_python
from app.core.generators.to_python import generate_python
from app.core.generators.to_pseudo import generate_pseudocode


def norm(s: str) -> str:
    # Normalize whitespace so tests focus on structure
    lines = [line.rstrip() for line in s.strip().splitlines()]
    # collapse multiple empty lines
    out = []
    for line in lines:
        if line == "" and (out and out[-1] == ""):
            continue
        out.append(line)
    return "\n".join(out).strip()


def roundtrip_pseudo(pseudo: str) -> str:
    p1 = parse_pseudocode(pseudo)
    py = generate_python(p1)
    p2 = parse_python(py)
    pseudo2 = generate_pseudocode(p2)
    return pseudo2


def test_if_else_roundtrip():
    pseudo = """
x = 12
IF x > 10
    PRINT "big"
ELSE
    PRINT "small"
END IF
"""
    out = roundtrip_pseudo(pseudo)
    assert "IF x > 10" in out
    assert "ELSE" in out
    assert "END IF" in out


def test_while_roundtrip():
    pseudo = """
x = 0
WHILE x < 3
    PRINT x
    x = x + 1
END WHILE
"""
    out = roundtrip_pseudo(pseudo)
    assert norm(out).startswith("x = 0")
    assert "WHILE x < 3" in out
    assert "END WHILE" in out


def test_function_roundtrip():
    pseudo = """
FUNCTION add(a, b)
    RETURN a + b
END FUNCTION
x = add(2, 3)
PRINT x
"""
    out = roundtrip_pseudo(pseudo)
    assert "FUNCTION add(a, b)" in out
    assert "RETURN a + b" in out
    assert "x = add(2, 3)" in out


def test_for_each_roundtrip():
    pseudo = """
FOR EACH item IN items
  PRINT item
END FOR
"""
    out = roundtrip_pseudo(pseudo)
    assert "FOR EACH item IN items" in out
    assert "END FOR" in out
