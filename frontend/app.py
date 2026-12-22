"""
Feedback Board - FRONTEND.
Shows the web pages. Has NO database code and NO database password.
Every time it needs data it calls the backend API at BACKEND_URL
(docker compose: http://backend:5000, Kubernetes: http://backend-service:5000).
"""
import os
import requests
from flask import Flask, render_template, request, redirect, url_for, abort

app = Flask(__name__)

BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:5000")
TIMEOUT = 5  # seconds


def api(method, path, **kwargs):
    """Call the backend API and return the response object."""
    return requests.request(method, f"{BACKEND_URL}{path}", timeout=TIMEOUT, **kwargs)


def get_options():
    return api("GET", "/api/options").json()


def read_form():
    """Read the HTML form that the user submitted."""
    rating = request.form.get("rating", "")
    return {
        "name": request.form.get("name", "").strip(),
        "message": request.form.get("message", "").strip(),
        "category": request.form.get("category", ""),
        "course": request.form.get("course", ""),
        "rating": int(rating) if rating.isdigit() else rating,
    }


def redirect_to_list(category, sort):
    args = {}
    if category:
        args["category"] = category
    if sort and sort != "newest":
        args["sort"] = sort
    return redirect(url_for("index", **args))


@app.route("/", methods=["GET", "POST"])
def index():
    opts = get_options()
    error = None
    form = {"name": "", "message": "", "category": opts["categories"][0],
            "course": opts["courses"][0], "rating": 5}

    selected = request.args.get("category", "")
    if selected not in opts["categories"]:
        selected = ""
    sort = request.args.get("sort", opts["default_sort"])
    if sort not in [key for key, _ in opts["sorts"]]:
        sort = opts["default_sort"]

    if request.method == "POST":
        form = read_form()
        resp = api("POST", "/api/feedback", json=form)
        if resp.status_code == 201:
            return redirect(url_for("index"))
        error = resp.json().get("error", "Something went wrong.")

    data = api("GET", "/api/feedback", params={"category": selected, "sort": sort}).json()
    chart = api("GET", "/api/chart").json()
    for row in chart:
        row["pct"] = round(row["avg"] / 5 * 100)

    return render_template(
        "index.html",
        entries=data["entries"], counts=data["counts"], total=data["total"],
        error=error, form=form,
        categories=opts["categories"], courses=opts["courses"], ratings=opts["ratings"],
        selected=selected, sort=sort,
        sort_arg=sort if sort != opts["default_sort"] else None,
        sorts=opts["sorts"], chart=chart,
        max_name=opts["max_name"], max_message=opts["max_message"],
        backend_url=BACKEND_URL,
    )


@app.route("/edit/<int:entry_id>", methods=["GET", "POST"])
def edit(entry_id):
    opts = get_options()
    error = None
    if request.method == "POST":
        form = read_form()
        resp = api("PUT", f"/api/feedback/{entry_id}", json=form)
        if resp.status_code == 200:
            return redirect(url_for("index"))
        error = resp.json().get("error", "Something went wrong.")
    else:
        resp = api("GET", f"/api/feedback/{entry_id}")
        if resp.status_code == 404:
            abort(404)
        form = resp.json()

    return render_template("edit.html", entry_id=entry_id, error=error, form=form,
                           categories=opts["categories"], courses=opts["courses"],
                           max_name=opts["max_name"], max_message=opts["max_message"])


@app.route("/helpful/<int:entry_id>", methods=["POST"])
def helpful(entry_id):
    api("POST", f"/api/feedback/{entry_id}/helpful")
    return redirect_to_list(request.form.get("back", ""), request.form.get("sort", ""))


@app.route("/delete/<int:entry_id>", methods=["POST"])
def delete(entry_id):
    api("DELETE", f"/api/feedback/{entry_id}")
    return redirect_to_list(request.form.get("back", ""), request.form.get("sort", ""))


@app.route("/health")
def health():
    # Health of the frontend itself (used by Kubernetes probes).
    return "OK", 200


@app.route("/backend-status")
def backend_status():
    # Proves frontend -> backend -> database. Great for screenshots.
    try:
        backend = api("GET", "/api/health").json()
        api("GET", "/api/chart").raise_for_status()  # this query needs MySQL
        return {"frontend": "ok", "backend": backend["status"], "database": "ok",
                "backend_url": BACKEND_URL}
    except Exception as e:
        return {"frontend": "ok", "backend": "unreachable", "error": str(e),
                "backend_url": BACKEND_URL}, 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)