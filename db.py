"""Database layer for the Student Management System (SQLite, no extra install)."""
import re
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("students.db")
BRANCHES = ["Information Technology", "Computer Engineering", "Computer Science",
            "Electronics and Telecommunication", "Mechanical", "Civil"]
YEARS = [1, 2, 3, 4]

SAMPLE = [
    ("IT2301", "Aarav Deshmukh", "aarav.deshmukh@example.com", "9876500001", "Information Technology", 3, 8.9),
    ("IT2302", "Isha Kulkarni", "isha.kulkarni@example.com", "9876500002", "Information Technology", 3, 9.2),
    ("IT2303", "Rohan Patil", "rohan.patil@example.com", "9876500003", "Information Technology", 2, 7.8),
    ("CE2304", "Sneha Joshi", "sneha.joshi@example.com", "9876500004", "Computer Engineering", 3, 8.4),
    ("CE2305", "Kabir Shaikh", "kabir.shaikh@example.com", "9876500005", "Computer Engineering", 2, 7.1),
    ("CS2306", "Meera Nair", "meera.nair@example.com", "9876500006", "Computer Science", 4, 9.0),
    ("EN2307", "Vikram More", "vikram.more@example.com", "9876500007", "Electronics and Telecommunication", 1, 6.9),
    ("ME2308", "Pooja Jadhav", "pooja.jadhav@example.com", "9876500008", "Mechanical", 2, 7.6),
]

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def connect(path=None):
    con = sqlite3.connect(str(path or DB_PATH))
    con.row_factory = sqlite3.Row
    return con


def init(path=None, seed=True):
    """Create the table. Add sample students only the very first time."""
    con = connect(path)
    con.execute(
        """CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            branch TEXT NOT NULL,
            year INTEGER NOT NULL,
            cgpa REAL NOT NULL
        )"""
    )
    con.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY)")
    already = con.execute("SELECT 1 FROM meta WHERE key='seeded'").fetchone()
    if seed and not already and con.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        con.executemany(
            "INSERT INTO students (roll_no,name,email,phone,branch,year,cgpa) VALUES (?,?,?,?,?,?,?)",
            SAMPLE,
        )
    if not already:
        con.execute("INSERT INTO meta (key) VALUES ('seeded')")  # never add samples again
    con.commit()
    con.close()


def validate(roll_no, name, email, phone, branch, year, cgpa):
    """Return a list of problems. Empty list means the data is fine."""
    problems = []
    if not str(roll_no).strip():
        problems.append("Roll number is required.")
    if not str(name).strip():
        problems.append("Name is required.")
    if not _EMAIL.match(str(email).strip()):
        problems.append("Enter a valid email, like name@example.com.")
    digits = re.sub(r"\D", "", str(phone))
    if len(digits) != 10:
        problems.append("Phone number must have 10 digits.")
    if branch not in BRANCHES:
        problems.append("Choose a branch from the list.")
    if year not in YEARS:
        problems.append("Year must be 1, 2, 3 or 4.")
    try:
        if not 0 <= float(cgpa) <= 10:
            problems.append("CGPA must be between 0 and 10.")
    except (TypeError, ValueError):
        problems.append("CGPA must be a number.")
    return problems


def _clean(roll_no, name, email, phone, branch, year, cgpa):
    return (str(roll_no).strip().upper(), " ".join(str(name).split()), str(email).strip().lower(),
            re.sub(r"\D", "", str(phone)), branch, int(year), round(float(cgpa), 2))


def add(roll_no, name, email, phone, branch, year, cgpa, path=None):
    """Add a student. Returns (ok, message)."""
    problems = validate(roll_no, name, email, phone, branch, year, cgpa)
    if problems:
        return False, " ".join(problems)
    row = _clean(roll_no, name, email, phone, branch, year, cgpa)
    con = connect(path)
    try:
        con.execute("INSERT INTO students (roll_no,name,email,phone,branch,year,cgpa) VALUES (?,?,?,?,?,?,?)", row)
        con.commit()
    except sqlite3.IntegrityError:
        return False, f"Roll number {row[0]} already exists."
    finally:
        con.close()
    return True, f"Added {row[1]} ({row[0]})."


def update(student_id, roll_no, name, email, phone, branch, year, cgpa, path=None):
    problems = validate(roll_no, name, email, phone, branch, year, cgpa)
    if problems:
        return False, " ".join(problems)
    row = _clean(roll_no, name, email, phone, branch, year, cgpa)
    con = connect(path)
    try:
        cur = con.execute(
            "UPDATE students SET roll_no=?,name=?,email=?,phone=?,branch=?,year=?,cgpa=? WHERE id=?",
            row + (int(student_id),),
        )
        con.commit()
        if cur.rowcount == 0:
            return False, "That student no longer exists."
    except sqlite3.IntegrityError:
        return False, f"Roll number {row[0]} already belongs to another student."
    finally:
        con.close()
    return True, f"Updated {row[1]} ({row[0]})."


def delete(student_id, path=None):
    con = connect(path)
    cur = con.execute("DELETE FROM students WHERE id=?", (int(student_id),))
    con.commit()
    con.close()
    return cur.rowcount > 0


def all_students(search="", branch="All", year="All", path=None):
    """Return a list of dict rows, filtered by search text, branch and year."""
    sql = "SELECT * FROM students WHERE 1=1"
    args = []
    s = str(search).strip()
    if s:
        sql += " AND (name LIKE ? OR roll_no LIKE ? OR email LIKE ?)"
        args += [f"%{s}%"] * 3
    if branch != "All":
        sql += " AND branch = ?"
        args.append(branch)
    if year != "All":
        sql += " AND year = ?"
        args.append(int(year))
    sql += " ORDER BY roll_no"
    con = connect(path)
    rows = [dict(r) for r in con.execute(sql, args).fetchall()]
    con.close()
    return rows


def stats(path=None):
    con = connect(path)
    total = con.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    avg = con.execute("SELECT AVG(cgpa) FROM students").fetchone()[0]
    top = con.execute("SELECT name, cgpa FROM students ORDER BY cgpa DESC, name LIMIT 1").fetchone()
    by_branch = {r[0]: r[1] for r in con.execute("SELECT branch, COUNT(*) FROM students GROUP BY branch ORDER BY 2 DESC")}
    by_year = {r[0]: r[1] for r in con.execute("SELECT year, COUNT(*) FROM students GROUP BY year ORDER BY year")}
    con.close()
    return {"total": total, "avg": round(avg, 2) if avg is not None else 0.0,
            "top": (top["name"], top["cgpa"]) if top else None,
            "by_branch": by_branch, "by_year": by_year}
