"""Format registry: every Access extension is accepted and staged by content."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from converter.app.access import source_formats as sf

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = sorted(p for p in (ROOT / "uploads").glob("*")
                 if p.suffix.lower() in sf.DATABASE_EXTENSIONS) if (ROOT / "uploads").exists() else []


def test_registry_lists_all_access_formats():
    for ext in (".accdb", ".mdb", ".accde", ".mde", ".accdr", ".accda", ".mda", ".accdc"):
        assert ext in sf.ACCESS_EXTENSIONS
    assert ".accdc" in sf.PACKAGE_EXTENSIONS
    assert ".accdc" not in sf.DATABASE_EXTENSIONS


def test_head_validation_by_content():
    jet = b"\x00\x01\x00\x00Standard Jet DB\x00" + b"\x00" * 16
    assert sf.head_is_valid("x.mdb", jet)
    assert sf.head_is_valid("x.mda", jet)
    assert not sf.head_is_valid("x.accdc", jet)
    assert sf.head_is_valid("x.accdc", b"MSCF\x00\x00\x00\x00")
    assert not sf.head_is_valid("x.mdb", b"MSCF\x00\x00")


@pytest.mark.parametrize("ext,base", [(".accdr", ".accdb"), (".accda", ".accdb"), (".mda", ".mdb")])
def test_alias_is_staged_as_base_type(tmp_path, ext, base):
    p = tmp_path / f"app{ext}"
    p.write_bytes(b"\x00\x01\x00\x00Standard ACE DB\x00")
    assert sf.normalize_staged(p).suffix == base


@pytest.mark.skipif(sys.platform != "win32" or not SAMPLES or not shutil.which("makecab"),
                    reason="needs Windows makecab and a sample database")
def test_accdc_package_is_unpacked(tmp_path):
    src = SAMPLES[0]
    inner = tmp_path / "app.accdb"
    shutil.copy2(src, inner)
    pkg = tmp_path / "app.accdc"
    subprocess.run(["makecab", str(inner), str(pkg)], check=True, capture_output=True)
    inner.unlink()
    staged = sf.normalize_staged(pkg)
    assert staged.suffix in (".accdb", ".mdb")
    assert sf.detect_engine(staged)["engine"] in ("ACE", "Jet3", "Jet4")
    assert staged.stat().st_size == src.stat().st_size


@pytest.mark.parametrize("db", SAMPLES, ids=lambda p: p.name)
def test_engine_detected_for_every_sample(db):
    if not db.exists():
        pytest.skip("sample removed")
    assert sf.detect_engine(db)["engine"] in ("ACE", "Jet3", "Jet4")
