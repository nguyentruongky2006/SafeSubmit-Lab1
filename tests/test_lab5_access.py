"""Lab 5: xác thực, phiên, CSRF, phân quyền theo ma trận (V03, V05, V06, V11) + quản trị/audit (FR01, FR09)."""
import re

import pytest

from conftest import PW

# ma trận quyền (Bảng 3.2): vai trò, phương thức, đường dẫn, mã mong đợi
MATRIX = [
    ("student", "GET", "/submission/{own}", 200),
    ("student", "GET", "/submission/{other}", 404),
    ("student", "GET", "/download/{own}", 200),
    ("student", "GET", "/download/{other}", 404),
    ("student", "POST", "/grade/{own}", 403),
    ("student", "GET", "/export", 403),
    ("student", "GET", "/backup", 403),
    ("student", "POST", "/import", 403),
    ("student", "GET", "/search?q=a", 403),
    ("student", "GET", "/admin/users", 403),
    ("teacher", "GET", "/submission/{own}", 200),
    ("teacher", "GET", "/download/{own}", 200),
    ("teacher2", "GET", "/submission/{own}", 404),
    ("teacher2", "GET", "/download/{own}", 404),
    ("teacher2", "POST", "/grade/{own}", 404),
    ("teacher", "POST", "/submit/{aid}", 403),
    ("teacher", "GET", "/admin/audit", 403),
    ("admin", "GET", "/submission/{own}", 403),
    ("admin", "GET", "/export", 403),
    ("admin", "GET", "/admin/users", 200),
    ("admin", "GET", "/admin/audit", 200),
    ("anon", "GET", "/submission/{own}", 401),
    ("anon", "GET", "/export", 401),
    ("anon", "GET", "/search?q=a", 401),
    ("anon", "GET", "/admin/users", 401),
    ("anon", "GET", "/download/{own}", 401),
]
USERS = {"student": "stud1", "teacher": "teach1", "teacher2": "teach2", "admin": "admin1"}


@pytest.mark.parametrize("role,method,tpl,want", MATRIX)
def test_access_matrix(world, role, method, tpl, want):
    env = world.env
    c = env.client() if role == "anon" else env.login(USERS[role])
    url = tpl.format(own=world.own, other=world.other, aid=world.aid)
    if method == "GET":
        r = env.get(c, url)
    else:
        r = env.post(c, url, {"score": "1", "feedback": "", "version": "0"})
    assert r.status_code == want


def test_v03_password_not_md5(env):
    env.post(env.client(), "/register", {"name": "carol", "pw": PW})
    h = env.pw_hash_of("carol")
    assert not re.fullmatch(r"[0-9a-f]{32}", h) and len(h) > 50


@pytest.mark.parametrize("pw", ["short", "a" * 11, "password1234", "x" * 200])
def test_v03_weak_password_rejected(env, pw):
    assert env.post(env.client(), "/register", {"name": "dave", "pw": pw}).status_code == 400


@pytest.mark.parametrize("name", ["ad\nmin", "../etc", "a b", "ab", "x" * 65, "<script>"])
def test_register_bad_username_rejected(env, name):
    assert env.post(env.client(), "/register", {"name": name, "pw": PW}).status_code == 400


def test_login_error_is_generic(world):
    env = world.env
    a = env.post(env.client(), "/login", {"name": "stud1", "pw": "wrong-password-xx"})
    b = env.post(env.client(), "/login", {"name": "nobody", "pw": "wrong-password-xx"})
    assert a.status_code == b.status_code == 401 and a.data == b.data


def test_login_throttled_after_failures(world):
    env = world.env
    for _ in range(6):
        env.post(env.client(), "/login", {"name": "stud1", "pw": "wrong-password-xx"})
    assert env.post(env.client(), "/login", {"name": "stud1", "pw": PW}).status_code == 429


def test_legacy_md5_hash_is_upgraded_on_login(env):
    env.make_legacy_md5_user("oldtimer", PW)
    assert env.login("oldtimer") is not None
    assert not re.fullmatch(r"[0-9a-f]{32}", env.pw_hash_of("oldtimer"))


def test_v11_session_cleared_on_login(world):
    env = world.env
    c = env.client()
    with c.session_transaction() as s:
        s["attacker_planted"] = 1
    env.post(c, "/login", {"name": "stud1", "pw": PW})
    with c.session_transaction() as s:
        assert "attacker_planted" not in s


def test_v11_cookie_flags(world):
    env = world.env
    r = env.post(env.client(), "/login", {"name": "stud1", "pw": PW})
    cookie = r.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=" in cookie


def test_v11_secure_cookie_default(env):
    assert env.default_config_app().config["SESSION_COOKIE_SECURE"] is True


def test_v11_secret_key_required_and_not_default(env):
    with pytest.raises(Exception):
        env.start_without_secret()
    assert env.app.secret_key not in ("dev", "", None) and len(env.app.secret_key) >= 32


def test_v06_post_without_csrf_rejected(world):
    env = world.env
    t = env.login("teach1")
    assert env.post(t, "/grade/%d" % world.own, {"score": "10", "feedback": "", "version": "0"}, csrf=False).status_code == 400
    assert env.score_of(world.own) is None
    assert env.post(env.client(), "/login", {"name": "stud1", "pw": PW}, csrf=False).status_code == 400
    assert env.upload(env.login("stud1"), world.aid, "z.txt", b"x") .status_code == 200   # có token thì được


def test_logout_ends_session(world):
    env = world.env
    c = env.login("stud1")
    assert env.post(c, "/logout").status_code in (200, 302, 303)
    assert c.get("/assignments").status_code == 401


def test_deactivated_user_loses_session(world):
    env = world.env
    stud = env.login("stud1")
    adm = env.login("admin1")
    assert env.post(adm, "/admin/users/%d/active" % world.s1, {"active": "0"}).status_code in (200, 302, 303)
    assert stud.get("/assignments").status_code == 401
    assert env.post(env.client(), "/login", {"name": "stud1", "pw": PW}).status_code == 401


def test_admin_creates_user_with_valid_role_only(world):
    env = world.env
    adm = env.login("admin1")
    assert env.post(adm, "/admin/users", {"name": "teach3", "pw": PW, "role": "teacher"}).status_code in (200, 302, 303)
    assert env.login("teach3") is not None
    assert env.post(adm, "/admin/users", {"name": "evil", "pw": PW, "role": "root"}).status_code == 400
    assert env.post(env.login("teach1"), "/admin/users", {"name": "evil2", "pw": PW, "role": "admin"}).status_code == 403


def test_password_reset_flow_single_use(world):
    env = world.env
    adm = env.login("admin1")
    r = env.post(adm, "/admin/users/%d/reset" % world.s1)
    assert r.status_code == 200 and "no-store" in r.headers.get("Cache-Control", "")
    token = re.search(r"<pre>([^<]+)</pre>", r.get_data(as_text=True)).group(1)
    new_pw = "brand new passphrase 42"
    assert env.post(env.client(), "/reset", {"token": token, "pw": new_pw}).status_code == 200
    assert env.login("stud1", new_pw) is not None
    assert env.post(env.client(), "/login", {"name": "stud1", "pw": PW}).status_code == 401
    assert env.post(env.client(), "/reset", {"token": token, "pw": "another passphrase 43"}).status_code == 400


def test_audit_log_records_security_events(world):
    env = world.env
    env.post(env.client(), "/login", {"name": "stud1", "pw": "wrong-password-xx"})
    env.grade(env.login("teach1"), world.own, "60")
    body = env.login("admin1").get("/admin/audit").get_data(as_text=True)
    for event in ("login_ok", "login_failed", "grade", "submit"):
        assert event in body
