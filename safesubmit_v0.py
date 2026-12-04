"""SafeSubmit v0 - DELIBERATELY VULNERABLE baseline for teaching only.
Do NOT deploy. Every defect is tagged V01..V16 (see the assignment guide)."""
import csv, hashlib, io, os, pickle, sqlite3
from flask import Flask, request, session, send_file, abort, Response

app = Flask(__name__)
app.secret_key = "dev"                        # V11: hard-coded weak secret
DB = os.environ.get("SS_DB", "safesubmit.db")
UPLOADS = "uploads"
os.makedirs(UPLOADS, exist_ok=True)


class U:                                      # tiny user object for templates
    def __init__(self, name):
        self.name = name


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE,
                                     pw TEXT, role TEXT);
    CREATE TABLE IF NOT EXISTS assignments(id INTEGER PRIMARY KEY, title TEXT,
                                           max_score INTEGER, tpl TEXT);
    CREATE TABLE IF NOT EXISTS submissions(id INTEGER PRIMARY KEY, aid INTEGER,
        uid INTEGER, filename TEXT, comment TEXT, score INTEGER, feedback TEXT);
    """)
    c.commit()
    c.close()


def page(body):
    return "<html><body>" + body + "</body></html>"


@app.route("/register", methods=["POST"])
def register():
    name, pw = request.form["name"], request.form["pw"]
    c = db()
    c.execute("INSERT INTO users(name,pw,role) VALUES(?,?,?)",
              (name, hashlib.md5(pw.encode()).hexdigest(), "student"))  # V03
    c.commit()
    return "ok"


@app.route("/login", methods=["POST"])
def login():
    name, pw = request.form["name"], request.form["pw"]
    q = "SELECT * FROM users WHERE name='%s' AND pw='%s'" % (
        name, hashlib.md5(pw.encode()).hexdigest())                     # V01
    row = db().execute(q).fetchone()
    if row is None:
        return "bad credentials", 401
    session["uid"], session["role"], session["name"] = row["id"], row["role"], row["name"]
    return "ok"                               # V11: no cookie flags


@app.route("/submit/<int:aid>", methods=["POST"])
def submit(aid):
    if "uid" not in session:
        abort(401)
    c = db()
    n = c.execute("SELECT COUNT(*) FROM submissions WHERE aid=? AND uid=?",
                  (aid, session["uid"])).fetchone()[0]
    if n >= 3:                                # V12: check ...
        return "limit reached", 429
    f = request.files["file"]
    path = os.path.join(UPLOADS, f.filename)  # V04, V13: trusts client name
    if os.path.exists(path):                  # V07: check ...
        return "exists", 409
    f.save(path)                              # V07: ... then use
    c.execute("INSERT INTO submissions(aid,uid,filename,comment) VALUES(?,?,?,?)",
              (aid, session["uid"], f.filename, request.form.get("comment", "")))
    c.commit()                                # V12: ... then insert
    return "saved"


@app.route("/submission/<int:sid>")
def view(sid):
    r = db().execute("SELECT * FROM submissions WHERE id=?", (sid,)).fetchone()
    if r is None:
        abort(404)                            # V05: no ownership check
    return page("<h1>%s</h1><p>%s</p><div>%s</div>"
                % (r["filename"], r["comment"], r["feedback"]))         # V02


@app.route("/grade/<int:sid>", methods=["POST"])
def grade(sid):
    if session.get("role") != "teacher":
        abort(403)                            # V06: no CSRF token
    score = int(request.form["score"])        # V09: no range check
    c = db()
    c.execute("UPDATE submissions SET score=?, feedback=? WHERE id=?",
              (score, request.form["feedback"], sid))
    c.commit()
    return "graded"


@app.route("/download")
def download():
    return send_file(os.path.join(UPLOADS, request.args["name"]))      # V04


@app.route("/search")
def search():
    q = request.args.get("q", "")
    sql = ("SELECT s.id, u.name FROM submissions s JOIN users u ON s.uid=u.id "
           "WHERE u.name LIKE '%" + q + "%'")                           # V01
    rows = db().execute(sql).fetchall()
    return page("Results for: " + q + "<br>"
                + "<br>".join("%s - %s" % (r["id"], r["name"]) for r in rows))  # V02


@app.route("/export")
def export():
    if session.get("role") != "teacher":
        abort(403)
    rows = db().execute("SELECT u.name, s.score FROM submissions s "
                        "JOIN users u ON s.uid=u.id").fetchall()
    out = "name,score\n" + "\n".join("%s,%s" % (r[0], r[1]) for r in rows)  # V14
    return Response(out, mimetype="text/csv")


@app.route("/import", methods=["POST"])
def import_backup():
    if session.get("role") != "teacher":
        abort(403)
    data = pickle.loads(request.files["backup"].read())                 # V08
    return "imported %d items" % len(data)


@app.route("/notify")
def notify():
    tpl = request.args.get("tpl", "Hello {user.name}")
    return tpl.format(user=U(session.get("name", "guest")))             # V16


if __name__ == "__main__":
    init_db()
    app.run(debug=True)                       # V10: debug console + verbose errors
