"""Lab 6: tệp tải lên và điều kiện tranh chấp — V07, V12, V13."""
import io
import os
import stat
import sys
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor

import pytest


def _zip(names):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in names:
            z.writestr(n, "data")
    return buf.getvalue()


def _count(env, aid, uid):
    return env.db("SELECT COUNT(*) FROM submissions WHERE aid=? AND uid=?", (aid, uid))[0][0]


def test_v12_limit_of_three_holds_under_concurrency(world):
    env = world.env
    uid = env.make_user("racer")
    n = 20
    barrier = threading.Barrier(n)

    def one(i):
        c = env.login("racer")
        barrier.wait()
        return env.upload(c, world.aid, "t%d.txt" % i, b"x").status_code

    with ThreadPoolExecutor(max_workers=n) as ex:
        codes = list(ex.map(one, range(n)))
    assert _count(env, world.aid, uid) == 3
    assert codes.count(200) == 3


def test_v12_fourth_upload_refused(world):
    env = world.env
    c = env.login("stud1")                   # đã có 1 bài ở fixture
    assert env.upload(c, world.aid, "b.txt", b"2").status_code == 200
    assert env.upload(c, world.aid, "c.txt", b"3").status_code == 200
    assert env.upload(c, world.aid, "d.txt", b"4").status_code == 429


def test_v07_same_original_name_does_not_overwrite(world):
    env = world.env
    c = env.login("stud1")
    assert env.upload(c, world.aid, "same.txt", b"first").status_code == 200
    assert env.upload(c, world.aid, "same.txt", b"second").status_code == 200
    contents = sorted(p.read_bytes() for p in env.uploads.iterdir())
    assert b"first" in contents and b"second" in contents


def test_v13_stored_name_is_server_generated_and_private(world):
    env = world.env
    env.upload(env.login("stud1"), world.aid, "report.txt", b"x")
    names = os.listdir(env.uploads)
    assert "report.txt" not in names and "stud1.txt" not in names
    for n in names:
        if sys.platform != "win32":                   # Windows: bit quyền POSIX không có nghĩa (dùng ACL, xem WINDOWS.md)
            assert stat.S_IMODE((env.uploads / n).stat().st_mode) & 0o077 == 0


@pytest.mark.parametrize("fname,content", [
    ("a.pdf.exe", b"MZ"), ("run.exe", b"MZ"), ("a.sh", b"#!/bin/sh"), ("a.html", b"<script>"), ("a.pdf", b"not really a pdf"),
    ("a.zip", b"not a zip"), ("../x.zip", _zip(["../evil"])), ("b.zip", _zip(["../evil.txt"])), ("c.zip", _zip(["/abs/evil"])),
    ("a.txt", b"binary\x00data"), ("empty.txt", b""),
])
def test_v13_bad_uploads_rejected_and_leave_nothing(world, fname, content):
    env = world.env
    before = set(os.listdir(env.uploads))
    r = env.upload(env.login("stud2"), world.aid, fname, content)
    assert r.status_code == 400
    assert set(os.listdir(env.uploads)) == before


@pytest.mark.parametrize("fname,content", [("ok.pdf", b"%PDF-1.4 minimal"), ("ok.zip", _zip(["a/b.txt"])), ("ok.py", b"print(1)\n"), ("ok.txt", b"hello")])
def test_v13_good_uploads_accepted(world, fname, content):
    assert world.env.upload(world.env.login("stud2"), world.aid, fname, content).status_code == 200


def test_v13_size_limits(world):
    env = world.env
    c = env.login("stud2")
    assert env.upload(c, world.aid, "big.txt", b"a" * (6 * 1024 * 1024)).status_code == 413
    assert env.upload(c, world.aid, "edge.txt", b"a" * (5 * 1024 * 1024 + 1)).status_code == 400
    assert env.upload(c, world.aid, "fine.txt", b"a" * (5 * 1024 * 1024)).status_code == 200


def test_rejected_uploads_do_not_consume_attempts(world):
    env = world.env
    c = env.login("stud2")                   # fixture đã dùng 1 lần
    for i in range(3):
        env.upload(c, world.aid, "bad%d.exe" % i, b"MZ")
    assert env.upload(c, world.aid, "g1.txt", b"1").status_code == 200
    assert env.upload(c, world.aid, "g2.txt", b"2").status_code == 200


def test_lost_update_on_grading_detected(world):
    env = world.env
    t = env.login("teach1")
    v = env.version_of(world.own)
    assert env.grade(t, world.own, "90", "first", version=v).status_code == 200
    assert env.grade(t, world.own, "10", "stale", version=v).status_code == 409
    assert env.score_of(world.own) == 90.0
