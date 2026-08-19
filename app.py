import os
import pymysql
import pymysql.cursors
from datetime import datetime
from flask import Flask, render_template, request, redirect, session, url_for, flash
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash


# Load the variables from the .env file into the system environment
load_dotenv()


def get_db_connection():
    return pymysql.connect(
        host=os.getenv('MYSQL_HOST', 'localhost'),
        user=os.getenv('MYSQL_USER', 'admin'),
        password=os.getenv('MYSQL_PASSWORD'),
        database=os.getenv('MYSQL_DB', 'todo_app'),
        cursorclass=pymysql.cursors.DictCursor # Returns rows as dictionaries
    )


def get_user_todos():
    """Helper to get ONLY the current logged-in user's tasks from DB."""
    user_id = session.get("user_id")
    if not user_id:
        return {}
    
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, task, category, completed FROM todos WHERE user_id = %s", (user_id,))
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    # Format into a dictionary keyed by task id so existing jinja templates work seamlessly
    todos_dict = {}
    for row in rows:
        todos_dict[str(row["id"])] = {
            "task": row["task"],
            "category": row["category"],
            "completed": bool(row["completed"]) # Convert 0/1 to False/True
        }
    return todos_dict
        
def get_number_of_pending_tasks():
    """Get the count of uncompleted tasks directly using SQL COUNT()."""
    user_id = session.get("user_id")
    if not user_id:
        return 0

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS pending_count FROM todos WHERE user_id = %s AND completed = 0", (user_id,))
    result = cursor.fetchone()

    cursor.close()
    conn.close()

    return result["pending_count"] if result else 0
            
    
app = Flask(__name__)

# Grab the key. If it can't find it, use a fallback string so the app doesn't crash locally
app.secret_key = os.getenv('FLASK_SECRET_KEY', '2449da165dc9fcc6d2bccd7536ee0614')

@app.route("/")
def landing():
    return render_template("landing.html")

@app.route("/register")
def register_page():
    return render_template("register.html")

@app.route("/register_user", methods = ["POST"])
def register_user():
    firstname = request.form.get("firstname")
    lastname = request.form.get("lastname")
    email = request.form.get("email")
    username = request.form.get("username")
    password = request.form.get("password")
    confirm_password = request.form.get("confirm_password")
    
    
    if password != confirm_password: # Check if passwords entered match
        flash("Passwords do not match!", "error")
        return redirect(url_for("register_page"))
    
    hashed_password = generate_password_hash(confirm_password) # Hash password if they match

    # Connect too the database
    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if username already exists in database
    cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
    existing_user=cursor.fetchone()

    if existing_user:
        cursor.close()
        conn.close()
        flash("Username already exists!", "error")
        return redirect(url_for("login"))

    # Insert new user into the database if user doesn't already exist
    sql = """
        INSERT INTO users (firstname, lastname, email, username, password)
        VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(sql, (firstname, lastname, email, username, hashed_password)) # Execute sql code with the values of the variables inserted into the sql values and into the table
    conn.commit() # Save changes to the database

    cursor.close()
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
    cursor.execute("SELECT id, username, password FROM users WHERE username = %s", (username,))
    user = cursor.fetchone()

    cursor.close()
    conn.close()

    if user and check_password_hash(user["password"], password):
        session["username"] = user["username"]
        session["user_id"] = user["id"] # Save login users credentials to sessions for linking tasks later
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
        VALUES (%s, %s, %s, %s)
    """

    cursor.execute(sql, (name, email, message, message_date))
    conn.commit()

    cursor.close()
    conn.close()

    flash("Messages Submitted Successfully", "success")
    return redirect(url_for("contact"))


@app.route("/add_task", methods=["POST"])
def add_task():
    user_id = session.get("user_id")
    if not user_id:
        flash("You must be logged in to add tasks!", "error")
        return redirect(url_for("login"))
    
    
    task_name = request.form.get("title")
    task_category = request.form.get("category", "Personal")
    
    # 3. Generate a unique task ID (using timestamps or finding the max key + 1)
    # This avoids global conflicts and keeps task IDs localized to the user
    import time
    new_task_id = int(time.time() * 1000) # e.g., "1719876543210" Generates BIGINT timestamp ID

    conn = get_db_connection()
    cursor = conn.cursor()

    sql = "INSERT INTO todos (id, user_id, task, category, completed) VALUES (%s, %s, %s, %s, %s)"
    cursor.execute(sql, (new_task_id, user_id, task_name, task_category, 0))
    conn.commit()

    cursor.close()
    conn.close()
    
    flash("Task added Successfully", "success")
    return redirect(url_for('dashboard'))


@app.route("/toggle_task_completion/<task_id>", methods=["POST"])
def toggle_task_completion(task_id):
    user_id = session.get("user_id")
    if not user_id:
        flash("You must be logged in to perform this action!", "error")
        return redirect(url_for("login"))
    
    conn = get_db_connection()
    cursor = conn.cursor()

    # Toggle completed state using SQL NOT operator (0 becomes 1, 1 becomes 0)
    sql = "UPDATE todos SET completed = NOT completed WHERE id = %s AND user_id = %s"
    cursor.execute(sql, (task_id, user_id))
    conn.commit()
    
    cursor.close()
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
    
    sql = "DELETE FROM todos WHERE id = %s AND user_id = %s"
    cursor.execute(sql, (task_id, user_id))
    conn.commit()
    
    cursor.close()
    conn.close()
    
    flash("Task deleted successfully", "success")
    return redirect(url_for("dashboard"))
    
    
@app.route("/dashboard")
def dashboard():
    username = session.get("username")
    if not username:
        flash("Please log in first.", "error")
        
    # Load todos for this specific user
    my_todos = get_user_todos()
    
    # Get number of uncompleted tasks
    pending_tasks = get_number_of_pending_tasks()
    
    # 2. Render the template and explicitly hand 'all_todos' to Jinja
    return render_template("dashboard.html", all_todos=my_todos, pending_tasks=pending_tasks)


# Custom error pages
# Invalid URL
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404

# Internal server error
@app.errorhandler(500)
def page_not_found(e):
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(debug=True)