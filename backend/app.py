"""
Feedback Board - BACKEND (REST API).
Only this service talks to MySQL. It receives JSON from the frontend,
validates it, runs the SQL and returns JSON.
"""
import os
import time
import pymysql
from flask import Flask, jsonify, request

app = Flask(__name__)

DB_HOST = os.environ.get("DB_HOST", "db")
DB_USER = os.environ.get("DB_USER", "feedback_user")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "feedback_pass")
DB_NAME = os.environ.get("DB_NAME", "feedback_db")

CATEGORIES = ["Bug", "Suggestion", "Praise", "Other"]
COURSES = ["DevOps", "Cloud Computing", "Web Engineering",
           "Database Systems", "Software Engineering"]
RATINGS = [1, 2, 3, 4, 5]
MAX_NAME = 50
MIN_MESSAGE = 5
MAX_MESSAGE = 300

SORTS = {
    "newest": ("Newest first", "id DESC"),
    "oldest": ("Oldest first", "id ASC"),
    "rating": ("Highest rating", "rating DESC, id DESC"),
    "helpful": ("Most helpful", "helpful DESC, id DESC"),
}
DEFAULT_SORT = "newest"


def get_connection():
    return pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASSWORD,
                           database=DB_NAME, cursorclass=pymysql.cursors.DictCursor)


def wait_for_db():
    """The table is created by database/init.sql. Here we only wait until
    MySQL accepts connections, because it may still be starting."""
    for attempt in range(20):
        try:
            get_connection().close()
            print("Database ready.")
            return
        except Exception as e:
            print(f"DB not ready yet (attempt {attempt + 1}/20): {e}")
            time.sleep(3)
    raise RuntimeError("Could not connect to database")


def parse_rating(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def validate(name, message, category, course, rating):
    """Return an error string, or None if the input is valid."""
    if not name or not message:
        return "Both name and message are required."
    if len(name) > MAX_NAME:
        return f"Name must be at most {MAX_NAME} characters."
    if len(message) < MIN_MESSAGE:
        return f"Message must be at least {MIN_MESSAGE} characters."
    if len(message) > MAX_MESSAGE:
        return f"Message must be at most {MAX_MESSAGE} characters."
    if course not in COURSES:
        return "Please choose a valid course."
    if category not in CATEGORIES:
        return "Please choose a valid category."
    if rating not in RATINGS:
        return "Please choose a rating from 1 to 5."
    return None


def read_body():
    """Read and clean the JSON body sent by the frontend."""
    data = request.get_json(silent=True) or {}
    return (str(data.get("name", "")).strip(),
            str(data.get("message", "")).strip(),
            data.get("category", ""),
            data.get("course", ""),
            parse_rating(data.get("rating")))


def to_json(row):
    row = dict(row)
    if row.get("created_at") is not None:
        row["created_at"] = str(row["created_at"])
    return row


@app.route("/api/health")
def health():
    return jsonify(status="ok", service="backend")


@app.route("/api/options")
def options():
    return jsonify(categories=CATEGORIES, courses=COURSES, ratings=RATINGS,
                   sorts=[[k, label] for k, (label, _) in SORTS.items()],
                   default_sort=DEFAULT_SORT, max_name=MAX_NAME,
                   max_message=MAX_MESSAGE)


@app.route("/api/feedback", methods=["GET"])
def list_feedback():
    category = request.args.get("category", "")
    sort = request.args.get("sort", DEFAULT_SORT)
    if sort not in SORTS:
        sort = DEFAULT_SORT
    order_by = SORTS[sort][1]
    columns = "id, name, message, category, course, rating, helpful, created_at"
    conn = get_connection()
    with conn.cursor() as cur:
        if category in CATEGORIES:
            cur.execute(f"SELECT {columns} FROM feedback WHERE category = %s "
                        f"ORDER BY {order_by}", (category,))
        else:
            cur.execute(f"SELECT {columns} FROM feedback ORDER BY {order_by}")
        entries = [to_json(r) for r in cur.fetchall()]
        cur.execute("SELECT category, COUNT(*) AS c FROM feedback GROUP BY category")
        counts = {r["category"]: r["c"] for r in cur.fetchall()}
    conn.close()
    return jsonify(entries=entries, counts=counts, total=sum(counts.values()))


@app.route("/api/feedback/<int:entry_id>", methods=["GET"])
def get_feedback(entry_id):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT id, name, message, category, course, rating "
                    "FROM feedback WHERE id = %s", (entry_id,))
        row = cur.fetchone()
    conn.close()
    if row is None:
        return jsonify(error="Not found"), 404
    return jsonify(to_json(row))


@app.route("/api/feedback", methods=["POST"])
def create_feedback():
    name, message, category, course, rating = read_body()
    error = validate(name, message, category, course, rating)
    if error:
        return jsonify(error=error), 400
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("INSERT INTO feedback (name, message, category, course, rating) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (name, message, category, course, rating))
        new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify(id=new_id), 201


@app.route("/api/feedback/<int:entry_id>", methods=["PUT"])
def update_feedback(entry_id):
    name, message, category, course, rating = read_body()
    error = validate(name, message, category, course, rating)
    if error:
        return jsonify(error=error), 400
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("UPDATE feedback SET name = %s, message = %s, category = %s, "
                    "course = %s, rating = %s WHERE id = %s",
                    (name, message, category, course, rating, entry_id))
    conn.commit()
    conn.close()
    return jsonify(id=entry_id)


@app.route("/api/feedback/<int:entry_id>/helpful", methods=["POST"])
def helpful(entry_id):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("UPDATE feedback SET helpful = helpful + 1 WHERE id = %s", (entry_id,))
    conn.commit()
    conn.close()
    return jsonify(id=entry_id)


@app.route("/api/feedback/<int:entry_id>", methods=["DELETE"])
def delete_feedback(entry_id):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("DELETE FROM feedback WHERE id = %s", (entry_id,))
    conn.commit()
    conn.close()
    return jsonify(deleted=entry_id)


@app.route("/api/chart")
def chart():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT course, AVG(rating) AS avg_rating, COUNT(*) AS c "
                    "FROM feedback GROUP BY course")
        rows = {r["course"]: r for r in cur.fetchall()}
    conn.close()
    result = []
    for course in COURSES:
        row = rows.get(course)
        avg = float(row["avg_rating"]) if row else 0.0
        result.append({"course": course, "avg": round(avg, 2),
                       "count": row["c"] if row else 0})
    return jsonify(result)


if __name__ == "__main__":
    wait_for_db()
    app.run(host="0.0.0.0", port=5000, debug=False)