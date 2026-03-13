from flask import Flask, render_template, request, redirect, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "mysecretkey"

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def index():
    return render_template("index.html")

# REGISTRATIE

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        db = get_db()

        try:
            db.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                (name, email, hashed_password, "user")
            )
            db.commit()
            db.close()
        except sqlite3.IntegrityError:
            db.close()
            return "Email bestaat al!"
        except Exception as e:
            db.close()
            return f"Fout: {e}"

        return redirect("/login")

    return render_template("register.html")



# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        db.close()

        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["role"] = user["role"]

            return redirect("/")

        return "Verkeerde login gegevens"

    return render_template("login.html")



# LOGOUT

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# PROJECTEN

@app.route("/projects", methods=["GET", "POST"])
def projects():
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()

    if request.method == "POST":
        if session.get("role") != "admin":
            db.close()
            return "Je hebt geen rechten om projecten toe te voegen."

        title = request.form["title"]
        description = request.form["description"]

        db.execute(
            "INSERT INTO projects (title, description, created_by) VALUES (?, ?, ?)",
            (title, description, session["user_id"]),
        )
        db.commit()

    user_id = session["user_id"]

    projects = db.execute(
        """
        SELECT
            projects.id,
            projects.title,
            projects.description,
            users.name AS created_by_name,
            CASE
                WHEN EXISTS (
                    SELECT 1 FROM favorites
                    WHERE favorites.user_id = ?
                    AND favorites.project_id = projects.id
                )
                THEN 1
                ELSE 0
            END AS is_favorite
        FROM projects
        JOIN users ON projects.created_by = users.id
        ORDER BY projects.id DESC
        """,
        (user_id,),
    ).fetchall()

    db.close()

    return render_template("projects.html", projects=projects)


@app.route("/projects/<int:project_id>/favorite", methods=["POST"])
def toggle_favorite(project_id):
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    db = get_db()

    # Check of het project al favoriet is
    existing = db.execute(
        "SELECT id FROM favorites WHERE user_id = ? AND project_id = ?",
        (user_id, project_id),
    ).fetchone()

    if existing:
        # Verwijder uit favorieten
        db.execute(
            "DELETE FROM favorites WHERE user_id = ? AND project_id = ?",
            (user_id, project_id),
        )
    else:
        # Voeg toe aan favorieten
        db.execute(
            "INSERT INTO favorites (user_id, project_id) VALUES (?, ?)",
            (user_id, project_id),
        )

    db.commit()
    db.close()

    return redirect("/projects")


@app.route("/admin/favorites")
def admin_favorites():
    if session.get("role") != "admin":
        return redirect("/")

    db = get_db()

    rows = db.execute(
        """
        SELECT
            users.name AS student_name,
            users.email AS student_email,
            projects.title AS project_title
        FROM favorites
        JOIN users ON favorites.user_id = users.id
        JOIN projects ON favorites.project_id = projects.id
        ORDER BY users.name, projects.title
        """
    ).fetchall()

    db.close()

    return render_template("admin_favorites.html", favorites=rows)


if __name__ == "__main__":
    app.run(debug=True)