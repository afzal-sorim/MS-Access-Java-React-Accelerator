from pathlib import Path

from app.verification.quarantine import parse_errors, quarantine

SRC = """package x;
public class A {
public Object ok(int a) {
    return a;
}

public Object bad(Object d) {
    Object n = null;
    n = d - 1;
    if (n != null) {
        return n;
    }
    return null;
}
}
"""


def test_quarantine_stubs_only_the_failing_method(tmp_path: Path):
    f = tmp_path / "A.java"
    f.write_text(SRC, encoding="utf-8")
    log = f"[ERROR] /{f.as_posix()}:[9,15] bad operand types for binary operator '-'"
    done, unresolved = quarantine(tmp_path, log)
    out = f.read_text(encoding="utf-8")
    assert [d["method"] for d in done] == ["bad"] and not unresolved
    assert "return a;" in out and "UnsupportedOperationException" in out
    assert "n = d - 1" not in out
    assert out.count("{") == out.count("}")


def test_parse_errors_dedupes():
    log = "[ERROR] /C:/p/A.java:[3,1] boom\n[ERROR] /C:/p/A.java:[3,9] boom again\n"
    assert len(parse_errors(log)) == 1


def test_parse_errors_handles_spaces_in_path():
    log = "[ERROR] /C:/My Projects/2 1 3/src/A.java:[7,3] boom"
    assert parse_errors(log) == [("C:/My Projects/2 1 3/src/A.java", 7, "boom")]
