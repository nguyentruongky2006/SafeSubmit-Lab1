"""Lab 4: SQL injection (V01) và XSS (V02), header bảo vệ."""
import pytest

SQLI = ["x' OR '1'='1' --", "' UNION SELECT 1,2 --", "%", "_", "a'; DROP TABLE users; --"]
XSS = ["<script>alert(1)</script>", '"><img src=x onerror=alert(1)>']


@pytest.mark.parametrize("p", SQLI)
def test_v01_login_not_bypassed(world, p):
    r = world.env.post(world.env.client(), "/login", {"name": p, "pw": "x"})
    assert r.status_code == 401


def test_v01_login_still_works_after_attack(world):
    env = world.env
    env.post(env.client(), "/login", {"name": "a'; DROP TABLE users; --", "pw": "x"})
    assert env.login("stud1") is not None


@pytest.mark.parametrize("q", ["%", "_", "x%' OR '1'='1' --", "' UNION SELECT name FROM users --"])
def test_v01_search_payloads_are_literal(world, q):
    r = world.env.login("teach1").get("/search", query_string={"q": q})
    assert b"stud1" not in r.data and b"stud2" not in r.data


@pytest.mark.parametrize("payload", XSS)
def test_v02_comment_is_escaped(world, payload):
    env = world.env
    env.upload(env.login("stud1"), world.aid, "c.txt", b"x", payload)
    sid = env.db("SELECT MAX(id) FROM submissions")[0][0]
    html = env.login("teach1").get("/submission/%d" % sid).get_data(as_text=True)
    assert payload not in html


@pytest.mark.parametrize("payload", XSS)
def test_v02_feedback_is_escaped(world, payload):
    env = world.env
    env.grade(env.login("teach1"), world.own, "50", payload)
    html = env.login("stud1").get("/submission/%d" % world.own).get_data(as_text=True)
    assert payload not in html


@pytest.mark.parametrize("payload", XSS)
def test_v02_search_reflection_is_escaped(world, payload):
    html = world.env.login("teach1").get("/search", query_string={"q": payload}).get_data(as_text=True)
    assert payload not in html


def test_v02_filename_is_escaped(world):
    env = world.env
    evil = '"><img src=x onerror=alert(1)>.txt'
    env.upload(env.login("stud2"), world.aid, evil, b"x")
    sid = env.db("SELECT MAX(id) FROM submissions")[0][0]
    html = env.login("stud2").get("/submission/%d" % sid).get_data(as_text=True)
    assert "<img src=x" not in html


def test_security_headers_present(env):
    h = env.client().get("/login").headers
    assert h.get("X-Content-Type-Options") == "nosniff"
    assert h.get("X-Frame-Options") in ("DENY", "SAMEORIGIN")
    csp = h.get("Content-Security-Policy", "")
    assert "default-src" in csp and "unsafe-inline" not in csp and "unsafe-eval" not in csp


def test_error_pages_do_not_leak(world):
    r = world.env.login("stud1").get("/submission/999999")
    body = r.get_data(as_text=True)
    assert r.status_code == 404 and "Traceback" not in body and "Werkzeug" not in body
