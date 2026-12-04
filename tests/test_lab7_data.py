"""Lab 7: miền giá trị, giải tuần tự hóa, CSV, phụ thuộc — V08, V09, V14, V15."""
import csv
import io
import json
import os
import pickle
import re
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

TREE = Path(__file__).resolve().parents[1]


def _set_marker():
    os.environ["SS_PWNED_BY_PICKLE"] = "1"   # vô hại: chỉ đặt biến môi trường để chứng minh mã đã chạy


class _Marker:
    def __reduce__(self):
        return (_set_marker, ())


OK = [("0", 0.0), ("100", 100.0), ("99.5", 99.5), ("99.995", 100.0), ("42.07", 42.07), (" 7 ", 7.0)]
BAD = ["100.01", "-1", "NaN", "Infinity", "1e999", "", "５", "9" * 500, " ", "1_0", "0x10", "5;", "1,5", "+-3", "١٢"]


@pytest.mark.parametrize("s,want", OK)
def test_v09_valid_scores_accepted(world, s, want):
    env = world.env
    assert env.grade(env.login("teach1"), world.own, s).status_code == 200
    assert env.score_of(world.own) == want


@pytest.mark.parametrize("s", BAD)
def test_v09_invalid_scores_rejected_and_unchanged(world, s):
    env = world.env
    t = env.login("teach1")
    env.grade(t, world.own, "55")
    r = env.grade(t, world.own, s)
    assert r.status_code == 400
    assert env.score_of(world.own) == 55.0


def test_v09_score_bounded_by_assignment_max(world):
    env = world.env
    aid2 = env.make_assignment(world.t1, "Quiz", 50)
    env.upload(env.login("stud1"), aid2, "q.txt", b"x")
    sid = env.db("SELECT MAX(id) FROM submissions")[0][0]
    t = env.login("teach1")
    assert env.grade(t, sid, "60").status_code == 400
    assert env.grade(t, sid, "50").status_code == 200


@pytest.mark.parametrize("qs,want", [("page=1&size=5", 200), ("page=-1", 400), ("page=0", 400), ("size=1000", 400),
                                     ("page=abc", 400), ("page=99999999999999999999", 400), ("size=0", 400)])
def test_v09_pagination_bounds(world, qs, want):
    assert world.env.login("teach1").get("/submissions?" + qs).status_code == want


def test_v08_pickle_backup_rejected_and_never_executed(world):
    env = world.env
    os.environ.pop("SS_PWNED_BY_PICKLE", None)
    r = env.post(env.login("teach1"), "/import", files={"backup": ("b.pkl", pickle.dumps(_Marker()))})
    executed = "SS_PWNED_BY_PICKLE" in os.environ
    os.environ.pop("SS_PWNED_BY_PICKLE", None)
    assert not executed and r.status_code == 400


def test_v08_json_backup_roundtrip(world):
    env = world.env
    t = env.login("teach1")
    env.grade(t, world.own, "77.5")
    env.grade(t, world.other, "60")
    dump = t.get("/backup")
    assert dump.status_code == 200
    items = json.loads(dump.data)
    assert {"user": "stud1", "assignment": world.aid, "score": "77.50"} in items
    env.db("UPDATE submissions SET score=NULL", write=True)
    r = env.post(t, "/import", files={"backup": ("b.json", dump.data)})
    assert r.status_code == 200
    assert env.score_of(world.own) == 77.5 and env.score_of(world.other) == 60.0


def test_v08_json_import_is_all_or_nothing(world):
    env = world.env
    items = [{"user": "stud1", "assignment": world.aid, "score": "10"},
             {"user": "stud2", "assignment": world.aid, "score": "999"}]
    r = env.post(env.login("teach1"), "/import", files={"backup": ("b.json", json.dumps(items).encode())})
    assert r.status_code == 400 and env.score_of(world.own) is None


BAD_BACKUPS = [b"not json", b'{"a": 1}', b'[{"user":"stud1","assignment":1,"score":"5","extra":1}]',
               b'[{"user":"stud1","assignment":true,"score":"5"}]', b"[" * 100000, b"\xff\xfe\x00",
               b"[" + b'{"user":"stud1","assignment":1,"score":"1"},' * 6000 + b'{"user":"stud1","assignment":1,"score":"1"}]',
               b'[{"user":"../x","assignment":1,"score":"1"}]', b'[{"user":"nobody","assignment":1,"score":"1"}]']


@pytest.mark.parametrize("payload", BAD_BACKUPS)
def test_v08_malformed_backups_rejected(world, payload):
    r = world.env.post(world.env.login("teach1"), "/import", files={"backup": ("b.json", payload)})
    assert r.status_code == 400


def test_v08_teacher_cannot_import_into_other_teachers_class(world):
    env = world.env
    items = [{"user": "stud1", "assignment": world.aid, "score": "1"}]
    r = env.post(env.login("teach2"), "/import", files={"backup": ("b.json", json.dumps(items).encode())})
    assert r.status_code == 400 and env.score_of(world.own) is None


@pytest.mark.parametrize("name", ["=1+1", "+1+1", "-2+3", "@SUM(A1)", '=HYPERLINK("http://x")', 'a,"b', "plain"])
def test_v14_csv_cells_neutralised_and_quoted(world, name):
    env = world.env
    uid = env.make_user("tmpuser" + str(abs(hash(name)) % 9999))
    env.db("UPDATE users SET name=? WHERE id=?", (name, uid), write=True)
    env.make_submission_raw(uid, world.aid)
    rows = list(csv.reader(io.StringIO(env.login("teach1").get("/export").get_data(as_text=True))))
    cells = [r[0] for r in rows if r]
    expected = "'" + name if name[0] in "=+-@" else name
    assert expected in cells


def test_v15_requirements_pinned_with_hashes():
    req = TREE / "requirements.txt"
    assert req.exists()
    lines = [ln.strip() for ln in req.read_text().splitlines() if ln.strip() and not ln.strip().startswith("#")]
    reqs = [ln for ln in lines if re.match(r"^[A-Za-z0-9_.-]+==", ln)]
    assert reqs and all(re.match(r"^[A-Za-z0-9_.\[\]-]+==[0-9][^ ;]*", r) for r in reqs)
    assert req.read_text().count("--hash=sha256:") >= len(reqs)


@given(st.text(max_size=40))
@settings(max_examples=300, deadline=None)
def test_v09_parse_score_never_escapes_range(s):
    from app.validators import parse_score
    try:
        v = parse_score(s, 100)
    except ValueError:
        return
    assert 0 <= v <= 10000


@pytest.mark.parametrize("s,ok", [("0", True), ("100", True), ("99.995", True), ("100.01", False), ("-1", False), ("NaN", False),
                                  ("Infinity", False), ("1e999", False), ("", False), ("５", False), ("9" * 500, False)])
def test_v09_parse_score_boundaries(s, ok):
    from app.validators import parse_score
    if ok:
        assert 0 <= parse_score(s, 100) <= 10000
    else:
        with pytest.raises(ValueError):
            parse_score(s, 100)
