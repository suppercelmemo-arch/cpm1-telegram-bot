import os
import sqlite3
from functools import wraps
from flask import Flask, request, render_template, redirect, url_for, session, flash
import requests

APP_SECRET = os.environ.get("APP_SECRET", "change-this-secret")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "change-this-password")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_ADMIN_IDS = {
    x.strip() for x in os.environ.get("TELEGRAM_ADMIN_IDS", "").split(",") if x.strip()
}
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "change-this-webhook-secret")
DB_PATH = os.environ.get("DB_PATH", "cpm_demo.sqlite3")

app = Flask(__name__)
app.secret_key = APP_SECRET


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS demo_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id TEXT UNIQUE NOT NULL,
                username TEXT DEFAULT '',
                coins INTEGER NOT NULL DEFAULT 0,
                cash INTEGER NOT NULL DEFAULT 0,
                rank TEXT NOT NULL DEFAULT 'Beginner'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS catalog (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                item_name TEXT NOT NULL,
                description TEXT DEFAULT ''
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM catalog").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO catalog(category, item_name, description) VALUES (?, ?, ?)",
                [
                    ("Kostüm", "Demo yarış tulumu", "Yalnızca katalog örneği"),
                    ("Ev", "Demo modern ev", "Yalnızca katalog örneği"),
                    ("Korna", "Demo korna sesi", "Gerçek oyuna aktarılmaz"),
                    ("Duman", "Mavi duman önizlemesi", "Görsel demo"),
                ],
            )


def telegram_send(chat_id, text):
    if not TELEGRAM_BOT_TOKEN:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=10,
        )
    except requests.RequestException:
        app.logger.exception("Telegram mesajı gönderilemedi")


def ensure_demo_user(user_id, username):
    with db() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO demo_users(telegram_id, username)
               VALUES (?, ?)""",
            (str(user_id), username or ""),
        )
        if username:
            conn.execute(
                "UPDATE demo_users SET username=? WHERE telegram_id=?",
                (username, str(user_id)),
            )


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


@app.get("/")
def home():
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("dashboard"))
        flash("Şifre yanlış.")
    return render_template("login.html")


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/admin")
@admin_required
def dashboard():
    with db() as conn:
        users = conn.execute(
            "SELECT * FROM demo_users ORDER BY id DESC"
        ).fetchall()
        items = conn.execute(
            "SELECT * FROM catalog ORDER BY category, item_name"
        ).fetchall()
    return render_template("dashboard.html", users=users, items=items)


@app.post("/admin/user/<int:user_id>/update")
@admin_required
def update_user(user_id):
    try:
        coins = max(0, min(int(request.form.get("coins", "0")), 1_000_000_000))
        cash = max(0, min(int(request.form.get("cash", "0")), 1_000_000_000))
    except ValueError:
        flash("Coin ve para alanları sayı olmalı.")
        return redirect(url_for("dashboard"))
    with db() as conn:
        conn.execute(
            "UPDATE demo_users SET coins=?, cash=? WHERE id=?",
            (coins, cash, user_id),
        )
    flash("Demo kullanıcı verileri güncellendi.")
    return redirect(url_for("dashboard"))


@app.post("/admin/catalog/add")
@admin_required
def add_catalog():
    category = request.form.get("category", "").strip()[:40]
    item_name = request.form.get("item_name", "").strip()[:80]
    description = request.form.get("description", "").strip()[:160]
    if category and item_name:
        with db() as conn:
            conn.execute(
                "INSERT INTO catalog(category, item_name, description) VALUES (?, ?, ?)",
                (category, item_name, description),
            )
        flash("Katalog öğesi eklendi.")
    else:
        flash("Kategori ve öğe adı gerekli.")
    return redirect(url_for("dashboard"))


@app.post("/telegram/webhook")
def telegram_webhook():
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        return "forbidden", 403

    update = request.get_json(silent=True) or {}
    message = update.get("message") or update.get("edited_message")
    if not message or not message.get("from") or not message.get("chat"):
        return "ok"

    user = message["from"]
    chat_id = message["chat"]["id"]
    user_id = str(user["id"])
    username = user.get("username", "")
    text = (message.get("text") or "").strip()

    ensure_demo_user(user_id, username)

    if text.startswith("/start"):
        reply = (
            "CPM1 Demo Yönetim Botu\\n\\n"
            "Bu bot yalnızca kendi test veritabanındaki demo profili yönetir. "
            "Gerçek CPM1 hesaplarına bağlanmaz.\\n\\n"
            "/profile - Demo profilini göster\\n"
            "/help - Yardım"
        )
    elif text.startswith("/profile"):
        with db() as conn:
            row = conn.execute(
                "SELECT * FROM demo_users WHERE telegram_id=?", (user_id,)
            ).fetchone()
        reply = (
            f"Demo profilin\\nKullanıcı: @{row['username'] or 'yok'}\\n"
            f"Coin: {row['coins']}\\nPara: {row['cash']}\\nRank: {row['rank']}"
        )
    elif text.startswith("/help"):
        reply = "Komutlar: /start, /profile, /help\\nYönetim paneli admin girişine açıktır."
    else:
        reply = "Komut anlaşılmadı. /help yazabilirsin."

    telegram_send(chat_id, reply)
    return "ok"


@app.get("/health")
def health():
    return {"status": "ok"}


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
