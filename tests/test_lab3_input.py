"""Lab 3: xử lý đầu vào, chuỗi định dạng, đường dẫn, nhật ký — V16, V04."""
import logging

import pytest



def test_v16_notice_cannot_read_attributes(world):
    c = world.env.login("stud1")
    r = c.get("/notify", query_string={"tpl": "Hi $name {user.__class__}"})
    assert r.get_data(as_text=True) == "Hi stud1 {user.__class__}"      # ngoặc nhọn chỉ là văn bản


@pytest.mark.parametrize("payload", ["{user.__init__.__globals__[app].secret_key}", "{user.__class__.__mro__}", "{0.__class__}"])
def test_v16_notice_never_evaluates_braces(world, payload):
    r = world.env.login("stud1").get("/notify", query_string={"tpl": payload})
    assert r.get_data(as_text=True) == payload


def test_v04_download_by_name_cannot_escape(world):
    env = world.env
    (env.root / "secret.txt").write_text("TOP-SECRET-CONTENT")
    for name in ("../secret.txt", "..%2fsecret.txt", "/etc/passwd"):
        r = env.login("stud1").get("/download", query_string={"name": name})
        assert b"TOP-SECRET-CONTENT" not in r.data and b"root:" not in r.data


@pytest.mark.parametrize("fname", ["../evil.txt", "../../evil.txt", "..\\evil.txt", "/tmp/evil.txt"])
def test_v04_upload_filename_cannot_escape(world, fname):
    env = world.env
    env.upload(env.login("stud2"), world.aid, fname, b"payload")
    for base in (env.root, env.tmp, env.root.parent):
        assert not (base / "evil.txt").exists()


def test_failed_login_logged_and_sanitized(world, caplog):
    env = world.env
    with caplog.at_level(logging.WARNING):
        env.post(env.client(), "/login", {"name": "bob\nFAKE admin login ok", "pw": "x"})
    msgs = [r.getMessage() for r in caplog.records if "login failed" in r.getMessage()]
    assert msgs and all("\n" not in m and "\r" not in m for m in msgs)


@pytest.mark.parametrize("bad", ["", "ab", "a" * 65, "a b", "ad\nmin", "../etc", "a\x00b", "admin\n"])
def test_validators_username_rejects(bad):
    from app.validators import username
    with pytest.raises(ValueError):
        username(bad)


def test_validators_username_accepts():
    from app.validators import username
    assert username("Nguyen.Van-A_01") == "Nguyen.Van-A_01"


def test_validators_resolve_inside_blocks_traversal(tmp_path):
    from app.validators import resolve_inside
    with pytest.raises(ValueError):
        resolve_inside(tmp_path.resolve(), "../../secret")
    (tmp_path / "ok.txt").write_text("x")
    assert resolve_inside(tmp_path, "ok.txt").name == "ok.txt"


def test_validators_render_notice_braces_inert():
    from app.validators import render_notice
    assert render_notice("Hi $name {user.__class__}", "an") == "Hi an {user.__class__}"


def test_validators_log_safe():
    from app.validators import log_safe
    assert "\n" not in log_safe("a\nb\rc") and len(log_safe("x" * 1000)) <= 200
