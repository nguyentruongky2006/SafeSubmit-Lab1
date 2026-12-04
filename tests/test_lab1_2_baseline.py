"""Lab 1–2: chức năng nền (phải XANH trên v0) và hợp đồng thiết kế/tài liệu."""
from pathlib import Path

from conftest import PW

TREE = Path(__file__).resolve().parents[1]


def test_lab1_register_and_login(env):
    c = env.client()
    assert env.post(c, "/register", {"name": "newbie", "pw": PW}).status_code == 200
    assert env.login("newbie") is not None


def test_lab1_student_sees_own_submission(world):
    r = world.env.login("stud1").get("/submission/%d" % world.own)
    assert r.status_code == 200 and b"stud1.txt" in r.data


def test_lab1_teacher_grades(world):
    env = world.env
    assert env.grade(env.login("teach1"), world.own, "85").status_code == 200
    assert env.score_of(world.own) == 85.0


def test_lab1_search_by_student_name(world):
    r = world.env.login("teach1").get("/search?q=stud1")
    assert r.status_code == 200 and b"stud1" in r.data


def test_lab1_export_contains_scores(world):
    env = world.env
    t = env.login("teach1")
    env.grade(t, world.own, "70")
    r = t.get("/export")
    assert r.status_code == 200 and b"stud1" in r.data


def test_lab2_mutating_routes_are_post_only(env):
    for rule in env.app.url_map.iter_rules():
        if rule.rule in ("/grade/<int:sid>", "/import"):
            assert "GET" not in rule.methods


def test_lab2_uploads_outside_static_folder(env):
    static = Path(env.app.static_folder).resolve()
    assert static not in env.uploads.resolve().parents and env.uploads.resolve() != static


def test_lab2_design_documents_present():
    design = (TREE / "docs" / "design.md")
    assert design.exists()
    text = design.read_text(encoding="utf-8")
    assert "STRIDE" in text and "DFD" in text and "ADR" in text
    assert (TREE / "docs" / "risk_register.csv").exists() and (TREE / "SECURE_CODING.md").exists()
