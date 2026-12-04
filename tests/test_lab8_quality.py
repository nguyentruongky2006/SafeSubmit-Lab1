"""Lab 8: chất lượng, fuzz, quét tĩnh — V10 và kiểm tra tổng thể."""
import random
import re
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

TREE = Path(__file__).resolve().parents[1]


def _sources():
    files = [p for p in TREE.rglob("*.py") if "tests" not in p.parts and "venv" not in p.parts and ".venv" not in p.parts]
    return files


def test_v10_no_debug_true_in_source():
    for p in _sources():
        assert not re.search(r"debug\s*=\s*True", p.read_text(errors="ignore")), p


def test_no_dangerous_calls_in_source():
    for p in _sources():
        t = p.read_text(errors="ignore")
        assert "pickle.loads" not in t, p
        assert not re.search(r"\beval\(|\bexec\(|shell\s*=\s*True", t), p


@given(st.text(max_size=200))
@settings(max_examples=300, deadline=None)
def test_username_validator_total(s):
    from app.validators import username
    try:
        r = username(s)
    except ValueError:
        return
    assert re.fullmatch(r"[A-Za-z0-9._-]{3,64}", r)


def test_fuzz_validators_only_raise_valueerror():
    from app import validators as v
    rng = random.Random(1234)  # noqa: S311
    seeds = ["alice", "100", "99.5", "../../etc/passwd", "=1+1", "${user.name}", "\u0000", "é", "%00", "' OR 1=1--"]
    alphabet = list("abcXYZ019.-_/\\'\"<>&%$={}[]()\x00\n\t ") + ["́", "５", "‮", "é"]
    for _ in range(20000):
        s = rng.choice(seeds)
        for _ in range(rng.randint(0, 4)):
            pos = rng.randint(0, len(s))
            s = s[:pos] + rng.choice(alphabet) + s[pos:]
        for fn in (v.username, v.title, v.text_block, v.password):
            try:
                fn(s)
            except ValueError:
                pass
        for fn in (lambda x: v.parse_score(x, 100), v.parse_int if False else (lambda x: v.parse_int(x, 1, 100))):
            try:
                fn(s)
            except ValueError:
                pass


ANON_PATHS = ["/assignments", "/my", "/submissions", "/search?q=a", "/export", "/backup", "/admin/users", "/admin/audit",
              "/submission/1", "/download/1", "/submit/1", "/notify?tpl=x", "/assignments/1/notice"]


@pytest.mark.parametrize("path", ANON_PATHS)
def test_anonymous_gets_401_everywhere(env, path):
    assert env.get(env.client(), path).status_code == 401


def test_error_pages_do_not_leak_internals(world):
    env = world.env
    r = env.login("stud1").get("/submission/999999")
    t = r.get_data(as_text=True)
    assert r.status_code == 404 and "Traceback" not in t and "sqlite" not in t.lower()
