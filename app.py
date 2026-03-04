from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
import uuid
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secretkey"


def get_db_connection():
    conn = sqlite3.connect("complaints.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = sqlite3.connect("complaints.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        category TEXT,
        priority TEXT,
        complaint TEXT,
        image TEXT,
        status TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/submit", methods=["POST"])
def submit():

    name = request.form["name"]
    email = request.form["email"]
    category = request.form["category"]
    priority = request.form["priority"]
    complaint = request.form["complaint"]

    image_file = request.files["image"]
    filename = None

    if image_file and image_file.filename != "":
        ext = image_file.filename.split(".")[-1]
        filename = str(uuid.uuid4()) + "." + ext

        image_path = os.path.join("static/uploads", filename)
        image_file.save(image_path)

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO complaints
        (name,email,category,priority,complaint,image,status)
        VALUES (?,?,?,?,?,?,?)
        """,
        (name, email, category, priority, complaint, filename, "Pending")
    )

    complaint_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return render_template("success.html", complaint_id=complaint_id)


@app.route("/track", methods=["GET", "POST"])
def track():

    complaint = None

    if request.method == "POST":

        complaint_id = request.form["id"]

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM complaints WHERE id=?",
            (complaint_id,)
        )

        complaint = cursor.fetchone()

        conn.close()

    return render_template("track.html", complaint=complaint)


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin":
            session["admin"] = True
            return redirect("/admin")

        return "Invalid credentials"

    return render_template("login.html")


@app.route("/admin", methods=["GET", "POST"])
def admin():

    if "admin" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == "POST":

        search = request.form["search"]

        cursor.execute(
            """
            SELECT * FROM complaints
            WHERE name LIKE ?
            OR email LIKE ?
            OR complaint LIKE ?
            OR category LIKE ?
            """,
            ('%' + search + '%',
             '%' + search + '%',
             '%' + search + '%',
             '%' + search + '%')
        )

        complaints = cursor.fetchall()

    else:

        cursor.execute("SELECT * FROM complaints")
        complaints = cursor.fetchall()

    conn.close()

    return render_template("admin.html", complaints=complaints)


@app.route("/update/<int:id>/<status>")
def update_status(id, status):

    if "admin" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE complaints SET status=? WHERE id=?",
        (status, id)
    )

    conn.commit()
    conn.close()

    return redirect("/admin")


@app.route("/delete/<int:id>")
def delete_complaint(id):

    if "admin" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM complaints WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect("/admin")


@app.route("/logout")
def logout():

    session.pop("admin", None)

    return redirect("/")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9000, debug=True)