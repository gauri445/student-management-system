# Student Management System

A web app to manage student records. Built with Python, Streamlit and SQLite.

## Features
- Add students with validation (unique roll number, valid email, 10-digit phone, CGPA from 0 to 10)
- Search by name, roll number or email, and filter by branch and year
- Edit and delete records (delete asks for confirmation)
- Dashboard with total students, average CGPA, top student, and charts per branch and year
- Download the student list as a CSV file

## Run it on your computer
```
pip install -r requirements.txt
python -m streamlit run app.py
```

## Files
- `app.py` - the screens (Streamlit)
- `db.py` - the database code (SQLite), including input checks
- `requirements.txt` - packages needed

## Note
Records are saved in a local `students.db` file. On a free online host, the file can reset when the app restarts. The app adds 8 sample students when the database is empty.
