"""Adapter của STARTER: nạp safesubmit_v0 (một tệp) trong thư mục tạm. Các file test_*.py là bộ test dùng chung — KHÔNG sửa; khi tái cấu trúc ở Lab 2 chỉ viết lại tệp conftest.py này."""
import hashlib
import importlib
import io
import os
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE))
PW = "correct horse battery staple"


class Env:
    PW = PW

    def __init__(self, mod, root, tmp):
        self.mod, self.app, self.root, self.tmp = mod, mod.app, root, tmp
        self.db_path = root / "safesubmit.db"
        self.uploads = root / "uploads"

    def client(self):
        return self.app.test_client()

    def get(self, c, url, **kw):
        return c.get(url, **kw)

    def post(self, c, url, data=None, csrf=True, files=None, **kw):     # v0 không có CSRF: tham số csrf bị bỏ qua
        data = dict(data or {})
        if files:
            for k, (fname, content) in files.items():
                data[k] = (io.BytesIO(content), fname)
            kw["content_type"] = "multipart/form-data"
        return c.post(url, data=data, **kw)

    def login(self, name, pw=PW):
        c = self.client()
        r = self.post(c, "/login", {"name": name, "pw": pw})
        assert r.status_code in (200, 302, 303), r.status_code
        return c

    def upload(self, c, aid, name, content, comment=""):
        return self.post(c, "/submit/%d" % aid, {"comment": comment}, files={"file": (name, content)})

    def grade(self, c, sid, score, feedback="", version=None):
        return self.post(c, "/grade/%d" % sid, {"score": score, "feedback": feedback})

    def db(self, sql, args=(), write=False):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(sql, args).fetchall()
            if write:
                conn.commit()
            return rows
        finally:
            conn.close()

    def make_user(self, name, pw=PW, role="student"):
        self.db("INSERT INTO users(name,pw,role) VALUES(?,?,?)", (name, hashlib.md5(pw.encode()).hexdigest(), role), write=True)
        return self.db("SELECT id FROM users WHERE name=?", (name,))[0][0]

    def make_legacy_md5_user(self, name, pw):
        self.make_user(name, pw, "student")

    def make_assignment(self, teacher_id, title="HW1", max_score=100):
        self.db("INSERT INTO assignments(title,max_score,tpl) VALUES(?,?,?)", (title, max_score, "Hello {user.name}"), write=True)
        return self.db("SELECT MAX(id) FROM assignments")[0][0]

    def make_submission_raw(self, uid, aid, name="x.txt"):
        self.db("INSERT INTO submissions(aid,uid,filename,comment) VALUES(?,?,?,?)", (aid, uid, name, ""), write=True)
        return self.db("SELECT MAX(id) FROM submissions")[0][0]

    def score_of(self, sid):
        s = self.db("SELECT score FROM submissions WHERE id=?", (sid,))[0][0]
        return None if s is None else float(s)

    def version_of(self, sid):
        return 0

    def pw_hash_of(self, name):
        return self.db("SELECT pw FROM users WHERE name=?", (name,))[0][0]

    def default_config_app(self):
        return self.app

    def start_without_secret(self):
        sys.modules.pop("safesubmit_v0", None)
        importlib.import_module("safesubmit_v0")     # v0 khởi động bình thường với khóa "dev"


@pytest.fixture
def env(tmp_path, monkeypatch):
    root = tmp_path / "work"
    root.mkdir()
    monkeypatch.chdir(root)
    monkeypatch.setenv("SS_DB", str(root / "safesubmit.db"))
    sys.modules.pop("safesubmit_v0", None)
    mod = importlib.import_module("safesubmit_v0")
    mod.init_db()
    mod.app.config.update(TESTING=True)
    yield Env(mod, root, tmp_path)
    sys.modules.pop("safesubmit_v0", None)


@pytest.fixture
def world(env):
    w = SimpleNamespace(env=env)
    w.admin = env.make_user("admin1", PW, "admin")
    w.t1 = env.make_user("teach1", PW, "teacher")
    w.t2 = env.make_user("teach2", PW, "teacher")
    w.s1 = env.make_user("stud1", PW, "student")
    w.s2 = env.make_user("stud2", PW, "student")
    w.aid = env.make_assignment(w.t1, "HW1", 100)
    for who, uid, attr in (("stud1", w.s1, "own"), ("stud2", w.s2, "other")):
        r = env.upload(env.login(who), w.aid, who + ".txt", ("hello from " + who).encode(), "comment of " + who)
        assert r.status_code == 200
        setattr(w, attr, env.db("SELECT id FROM submissions WHERE uid=?", (uid,))[0][0])
    return w
