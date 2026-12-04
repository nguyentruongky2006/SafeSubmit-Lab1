"""Lab 9: vận hành — CLI ssctl, audit, ghi nhật ký."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

TREE = Path(__file__).resolve().parents[1]
PW = "correct horse battery staple"


@pytest.fixture
def cli(tmp_path):
    envv = dict(os.environ, PYTHONPATH=str(TREE), SS_DB=str(tmp_path / "c.db"), SS_UPLOAD_DIR=str(tmp_path / "up"),
                SS_DATA_DIR=str(tmp_path), SS_SECRET_KEY="x" * 40, SS_PW_HASH="scrypt:1024:8:1", SS_PW="%s" % PW)

    def run(*args, check=True, **extra):
        r = subprocess.run([sys.executable, str(TREE / "ssctl.py"), *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=dict(envv, **extra), cwd=tmp_path)
        if check:
            assert r.returncode == 0, r.stderr
        return r
    return run


def test_cli_roundtrip(cli, tmp_path):
    cli("init-db")
    cli("create-user", "teach1", "--role", "teacher", "--password-env", "SS_PW")
    cli("create-assignment", "--teacher", "teach1", "--title", "HW1", "--max-score", "100")
    assert "teach1" in cli("list-users").stdout
    assert "create" in cli("audit").stdout.lower() or "user" in cli("audit").stdout.lower()


def test_cli_rejects_weak_password(cli):
    cli("init-db")
    r = cli("create-user", "bob", "--role", "student", "--password-env", "SS_PW", check=False, SS_PW="short")
    assert r.returncode != 0 and "bob" not in cli("list-users").stdout


def test_cli_export_refuses_overwrite_and_is_private(cli, tmp_path):
    cli("init-db")
    out = tmp_path / "o.csv"
    cli("create-user", "teach1", "--role", "teacher", "--password-env", "SS_PW")
    cli("export", "--teacher", "teach1", "--out", str(out))
    if sys.platform != "win32":                       # Windows: bit quyền POSIX không có nghĩa (dùng ACL, xem WINDOWS.md)
        assert oct(out.stat().st_mode & 0o777) == "0o600"
    assert cli("export", "--teacher", "teach1", "--out", str(out), check=False).returncode != 0
