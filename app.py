import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, session, url_for, flash
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# Secret Key
app.secret_key = os.getenv('FLASK_SECRET_KEY', '2449da165dc9fcc6d2bccd7536ee0614')

# Database File Path
DB_PATH = os.path.join(os.path.dirname(__file__), 'app.db')


# Database Connection Helper Function
def get_db_connection():
    """Establishes and returns a connection to the local SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    # Enable accessing column values by column name (row['username'])
    conn.row_factory = sqlite3.Row
    # Enable foreign key constraints in SQLite
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Creates SQLite database tables if they do not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            firstname TEXT NOT NULL,
            lastname TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        );
    """)
    
    # Create todos table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            category TEXT DEFAULT 'Personal',
            completed INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)
    
    # Create messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            message_date TEXT NOT NULL
        );
    """)
    
    conn.commit()
    conn.close()


# Initialize database tables upon application startup
init_db()


# Helper Functions
def get_user_todos():
    """Helper to get ONLY the current logged-in user's tasks from the database."""
    user_id = session.get("user_id")
    if not user_id:
        return {}
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, task, category, completed FROM todos WHERE user_id = ?", (user_id,))
    rows = cursor.fetchall()
    
    conn.close()
    
    # Format into a dictionary keyed by task ID for existing Jinja templates
    todos_dict = {}
    for row in rows:
        todos_dict[str(row["id"])] = {
            "task": row["task"],
            "category": row["category"],
            "completed": bool(row["completed"])  # Convert 0/1 to True/False
        }
    return todos_dict


def get_number_of_pending_tasks():
    """Get the count of uncompleted tasks using SQL COUNT()."""
    user_id = session.get("user_id")
    if not user_id:
        return 0
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) AS pending_count FROM todos WHERE user_id = ? AND completed = 0", (user_id,))
    result = cursor.fetchone()
    
    conn.close()
    
    return result["pending_count"] if result else 0


# Routes

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register")
def register_page():
    return render_template("register.html")


@app.route("/register_user", methods=["POST"])
def register_user():
    firstname = request.form.get("firstname")
    lastname = request.form.get("lastname")
    email = request.form.get("email")
    username = request.form.get("username")
    password = request.form.get("password")
    confirm_password = request.form.get("confirm_password")
    
    if password != confirm_password:
        flash("Passwords do not match!", "error")
        return redirect(url_for("register_page"))
        
    hashed_password = generate_password_hash(password)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if username already exists
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    existing_user = cursor.fetchone()
    
    if existing_user:
        conn.close()
        flash("Username already exists!", "error")
        return redirect(url_for("login"))
    
    # Insert new user record
    sql = """
        INSERT INTO users (firstname, lastname, email, username, password)
        VALUES (?, ?, ?, ?, ?)
    """
    cursor.execute(sql, (firstname, lastname, email, username, hashed_password))
    conn.commit()
    conn.close()
    
    flash("Account created successfully! Please log in.", "success")
    return redirect(url_for("login"))


@app.route("/login")
def login():
    return render_template("login.html")


@app.route("/user_login", methods=["POST"])
def user_login():
    username = request.form.get("username")
    password = request.form.get("password")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch user details by username
    cursor.execute("SELECT id, username, password FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()

    if user and check_password_hash(user["password"], password):
        session["username"] = user["username"]
        session["user_id"] = user["id"]  # Saved for linking tasks in queries
        flash("Login Successful", "success")
        return redirect(url_for("dashboard"))
    else:
        flash("Invalid login details", "error")
        return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Logout Successful", "success")
    return redirect(url_for("landing"))


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route("/contact_form_submit", methods=["POST"])
def contact_form_submit():
    name = request.form.get("name")
    email = request.form.get("email")
    message = request.form.get("message")
    message_date = datetime.today().strftime("%Y-%m-%d")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    sql = """
        INSERT INTO messages (name, email, message, message_date)
        VALUES (?, ?, ?, ?)
    """
    cursor.execute(sql, (name, email, message, message_date))
    conn.commit()
    conn.close()
    
    flash("Message Submitted Successfully", "success")
    return redirect(url_for("contact"))


@app.route("/add_task", methods=["POST"])
def add_task():
    user_id = session.get("user_id")
    if not user_id:
        flash("You must be logged in to add tasks!", "error")
        return redirect(url_for("login"))
    
    task_name = request.form.get("title")
    task_category = request.form.get("category", "Personal")
    
    import time
    new_task_id = int(time.time() * 1000)  # Generates BIGINT timestamp ID
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    sql = "INSERT INTO todos (id, user_id, task, category, completed) VALUES (?, ?, ?, ?, ?)"
    cursor.execute(sql, (new_task_id, user_id, task_name, task_category, 0))
    conn.commit()
    conn.close()
    
    flash("Task added successfully", "success")
    return redirect(url_for("dashboard"))


@app.route("/toggle_task_completion/<task_id>", methods=["POST"])
def toggle_task_completion(task_id):
    user_id = session.get("user_id")
    if not user_id:
        flash("You must be logged in to perform this action!", "error")
        return redirect(url_for("login"))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Toggle completed state using SQL NOT operator (0 becomes 1, 1 becomes 0)
    sql = "UPDATE todos SET completed = NOT completed WHERE id = ? AND user_id = ?"
    cursor.execute(sql, (task_id, user_id))
    conn.commit()
    conn.close()
    
    return redirect(url_for("dashboard"))


@app.route("/delete_task/<task_id>", methods=["POST"])
def delete_task(task_id):
    user_id = session.get("user_id")
    if not user_id:
        flash("You must be logged in to delete tasks!", "error")
        return redirect(url_for("login"))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    sql = "DELETE FROM todos WHERE id = ? AND user_id = ?"
    cursor.execute(sql, (task_id, user_id))
    conn.commit()
    conn.close()
    
    flash("Task deleted successfully", "success")
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    username = session.get("username")
    if not username:
        flash("Please log in first.", "error")
        return redirect(url_for("login"))
        
    my_todos = get_user_todos()
    pending_tasks = get_number_of_pending_tasks()
    
    return render_template("dashboard.html", all_todos=my_todos, pending_tasks=pending_tasks)


# Custom Error Handlers
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def internal_server_error(e):
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(debug=True)