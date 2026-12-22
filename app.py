import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db
from analytics.financial_ratios import calculate_ratios
from services.demo_data import seed_demo_data
from services import segments as seg_svc, post_generator
from collectors.index_data import get_indices, start_background as start_indices

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-before-deployment")
app.config["DATABASE_URL"] = os.getenv("DATABASE_URL", "sqlite:///equityvedh.db")

init_db(app.config["DATABASE_URL"])
seed_demo_data(app.config["DATABASE_URL"])
if os.getenv("ENABLE_COLLECTOR", "1") == "1":
    from collectors.nse_rss_live import start_background
    start_background()
start_indices()

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_globals():
    return {"current_year": datetime.now().year, "logged_in": bool(session.get("user_id"))}

@app.route("/")
def dashboard():
    db = get_db(app.config["DATABASE_URL"])
    indices = get_indices()
    companies = db.execute("SELECT * FROM companies ORDER BY name LIMIT 8").fetchall()
    announcements = db.execute("SELECT a.*, c.name company_name FROM announcements a JOIN companies c ON c.id=a.company_id ORDER BY a.published_at DESC LIMIT 6").fetchall()
    return render_template("dashboard.html", indices=indices, companies=companies, announcements=announcements)

@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    db = get_db(app.config["DATABASE_URL"])
    companies = []
    if q:
        like = f"%{q}%"
        companies = db.execute("SELECT * FROM companies WHERE name LIKE ? OR symbol LIKE ? OR sector LIKE ? ORDER BY name LIMIT 50", (like, like, like)).fetchall()
    return render_template("search.html", q=q, companies=companies)

@app.route("/company/<int:company_id>")
def company(company_id):
    db = get_db(app.config["DATABASE_URL"])
    co = db.execute("SELECT * FROM companies WHERE id=?", (company_id,)).fetchone()
    if not co:
        return "Company not found", 404
    financials = db.execute("SELECT * FROM financials WHERE company_id=? ORDER BY period_end DESC LIMIT 12", (company_id,)).fetchall()
    news = db.execute("SELECT * FROM announcements WHERE company_id=? ORDER BY published_at DESC LIMIT 12", (company_id,)).fetchall()
    latest = financials[0] if financials else None
    ratios = calculate_ratios(dict(latest)) if latest else {}
    saved = False
    if session.get("user_id"):
        saved = bool(db.execute("SELECT 1 FROM watchlist WHERE user_id=? AND company_id=?", (session["user_id"], company_id)).fetchone())
    return render_template("company.html", company=co, financials=financials, news=news, ratios=ratios, saved=saved)

@app.post("/watchlist/toggle/<int:company_id>")
@login_required
def toggle_watchlist(company_id):
    db = get_db(app.config["DATABASE_URL"])
    exists = db.execute("SELECT 1 FROM watchlist WHERE user_id=? AND company_id=?", (session["user_id"], company_id)).fetchone()
    if exists:
        db.execute("DELETE FROM watchlist WHERE user_id=? AND company_id=?", (session["user_id"], company_id))
        flash("Company removed from watchlist.", "success")
    else:
        db.execute("INSERT OR IGNORE INTO watchlist(user_id, company_id) VALUES(?,?)", (session["user_id"], company_id))
        flash("Company added to watchlist.", "success")
    db.commit()
    return redirect(url_for("company", company_id=company_id))

@app.route("/watchlist")
@login_required
def watchlist():
    db = get_db(app.config["DATABASE_URL"])
    items = db.execute("SELECT c.* FROM companies c JOIN watchlist w ON w.company_id=c.id WHERE w.user_id=? ORDER BY c.name", (session["user_id"],)).fetchall()
    return render_template("watchlist.html", companies=items)

@app.route("/company-intelligence")
@app.route("/intelligence")
def intelligence():
    db = get_db(app.config["DATABASE_URL"])
    items = db.execute("SELECT a.*, c.name company_name, c.symbol FROM announcements a JOIN companies c ON c.id=a.company_id ORDER BY a.published_at DESC LIMIT 100").fetchall()
    return render_template("intelligence.html", items=items)

@app.route("/notifications")
@login_required
def notifications():
    db = get_db(app.config["DATABASE_URL"])
    items = db.execute("""SELECT n.*, c.name company_name FROM notifications n
        LEFT JOIN companies c ON c.id=n.company_id WHERE n.user_id=? ORDER BY n.created_at DESC""", (session["user_id"],)).fetchall()
    return render_template("notifications.html", items=items)

@app.route("/ai-analysis")
def ai_analysis():
    return render_template("ai_analysis.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not email or len(password) < 8:
            flash("Enter a valid email and a password of at least 8 characters.", "danger")
        else:
            db = get_db(app.config["DATABASE_URL"])
            try:
                cur = db.execute("INSERT INTO users(email, password_hash) VALUES(?,?)", (email, generate_password_hash(password)))
                db.commit()
                session["user_id"] = cur.lastrowid
                session["email"] = email
                return redirect(url_for("dashboard"))
            except Exception:
                flash("An account with that email may already exist.", "danger")
    return render_template("auth.html", mode="Create account")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        db = get_db(app.config["DATABASE_URL"])
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session["user_id"], session["email"] = user["id"], user["email"]
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "danger")
    return render_template("auth.html", mode="Sign in")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("dashboard"))

@app.route("/company/<int:company_id>/posts")
def company_posts(company_id):
    db = get_db(app.config["DATABASE_URL"])
    co = db.execute("SELECT * FROM companies WHERE id=?", (company_id,)).fetchone()
    if not co:
        return "Company not found", 404
    segs, drivers = seg_svc.load(db, company_id)
    news = [dict(r) for r in db.execute("SELECT headline, category, published_at FROM announcements WHERE company_id=? ORDER BY id DESC LIMIT 5", (company_id,))]
    posts, mode = post_generator.generate(dict(co), segs, drivers, news)
    return render_template("posts.html", company=co, segs=segs, posts=posts, mode=mode)

@app.route("/health")
def health():
    return jsonify({"status":"ok", "app":"EQUITYVEDH"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=os.getenv("FLASK_DEBUG") == "1")

