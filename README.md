# Todo App with Database — Multi-User Flask & MySQL Application

A secure, scalable Flask web application backed by a MariaDB/MySQL relational database. The application features user authentication, relational data isolation for user tasks, contact form message persistence, and environment variable security.

---

## 🚀 Key Features

- **Relational Data Storage:** Full migration from flat JSON files to a structured MariaDB/MySQL database (`todo_app`).
- **Secure Authentication:** User registration and login utilizing Werkzeug salted password hashes (`generate_password_hash` / `check_password_hash`).
- **Data Isolation & Foreign Keys:** Relational table linking (`todos.user_id` -> `users.id`) ensuring strict user data privacy.
- **Parametrized SQL Queries:** Protection against SQL Injection vulnerabilities using `PyMySQL` parametrized statements (`%s`).
- **Environment Variable Protection:** Security configurations and database credentials stored safely in `.env` files and excluded from version control via `.gitignore`.
- **Contact Message Tracking:** Dedicated database table storing user inquiries submitted via the contact form.

---

## 🛠️ Database Schema & Architecture

The application relies on three relational tables in MariaDB/MySQL:

### 1. `users` Table

Stores account information and secure password hashes.

```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    firstname VARCHAR(50) NOT NULL,
    lastname VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL
);

```

### 2. `todos` Table

Stores task items linked to individual users via foreign keys.

```sql
CREATE TABLE todos (
    id BIGINT PRIMARY KEY,
    user_id INT NOT NULL,
    task VARCHAR(255) NOT NULL,
    category VARCHAR(50) DEFAULT 'Personal',
    completed TINYINT(1) DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

```

### 3. `messages` Table

Stores submitted contact messages.

```sql
CREATE TABLE messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    message_date DATE NOT NULL
);

```

---

## 🌐 Route & Security Specification

| Route                               | HTTP Method | Access Level | Description                                                 |
| ----------------------------------- | ----------- | ------------ | ----------------------------------------------------------- |
| `/`                                 | `GET`       | Public       | Landing page.                                               |
| `/register`                         | `GET`       | Public       | User registration page view.                                |
| `/register_user`                    | `POST`      | Public       | Creates a new user record in the database.                  |
| `/login`                            | `GET`       | Public       | User login page view.                                       |
| `/user_login`                       | `POST`      | Public       | Authenticates credentials and starts user session.          |
| `/dashboard`                        | `GET`       | Protected    | Displays the logged-in user's pending and completed tasks.  |
| `/add_task`                         | `POST`      | Protected    | Inserts a new task linked to the user's `user_id`.          |
| `/toggle_task_completion/<task_id>` | `POST`      | Protected    | Toggles the boolean state (`0` <-> `1`) of a task.          |
| `/delete_task/<task_id>`            | `POST`      | Protected    | Removes a specific task from the database.                  |
| `/contact`                          | `GET`       | Public       | Displays contact form page.                                 |
| `/contact_form_submit`              | `POST`      | Public       | Saves contact inquiries to the `messages` table.            |
| `/logout`                           | `GET`       | Protected    | Clears the session footprint and redirects to landing page. |

---

## 📂 Repository Structure

```text
todo_app_with_database/
│
├── app.py                  # Core Flask engine, MySQL connection helper, and routes
├── .env                    # Local environment variables (DB password, secret key) - NOT in Git
├── .gitignore              # Ignores .env, .venv, and Python cache files
├── README.md               # System documentation and setup instructions
└── templates/              # Jinja2 layout templates
    ├── 404.html            # Custom page-not-found error page
    ├── 500.html            # Custom internal server error page
    ├── contact.html        # Public contact form
    ├── dashboard.html      # Protected user console and personal task list
    ├── landing.html        # Introductory public landing page
    ├── login.html          # User login page
    └── register.html       # User enrollment form

```

---

## 💻 Setup & Installation Instructions

Follow these instructions to run the application locally:

### 1. Prerequisites

- Python 3.10+
- MariaDB or MySQL server running locally
- phpMyAdmin (optional, for visual database administration)

### 2. Environment Setup

Clone the repository and set up a virtual environment:

```bash
cd todo_app_with_database

# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install Flask PyMySQL python-dotenv werkzeug

```

### 3. Database Configuration

1. Start your local MySQL/MariaDB service.
2. Create the target database:

```sql
CREATE DATABASE todo_app;

```

3. Run the table creation SQL scripts (`users`, `todos`, and `messages`) as detailed in the **Database Schema** section above.

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
FLASK_SECRET_KEY=your_flask_secret_key_here
MYSQL_HOST=localhost
MYSQL_USER=your_db_username
MYSQL_PASSWORD=your_db_password
MYSQL_DB=todo_app

```

### 5. Run the Application

```bash
python app.py

```

Navigate to `http://127.0.0.1:5000/` in your web browser.

---

## 🔒 Security Best Practices Implemented

- **No Plaintext Passwords:** Hashes generated using `generate_password_hash()`.
- **SQL Injection Defense:** All SQL statements utilize `%s` parameter formatting via `PyMySQL`.
- **Credential Protection:** `.env` is listed in `.gitignore` to prevent sensitive credentials from leaking into public Git repositories.
