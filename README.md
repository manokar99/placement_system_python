# Student Placement Management System (Python + Tkinter + SQLite)

A desktop application for placement officers to manage students, companies,
eligibility checks, placement registrations, status tracking, and analytics.

## Features
- Admin login (default `admin` / `admin123`, SHA-256 hashed in DB)
- Student CRUD (ID, Name, Department, CGPA, Skills, Email, Phone)
- Company CRUD (Name, Role, Min CGPA, Required Skills, Package, Drive Date)
- Automatic eligibility check (CGPA + required-skill subset)
- Placement registration for eligible students only
- Application status tracking: Applied / Shortlisted / Interview Scheduled / Selected / Rejected
- Search students by name / department / skill
- Search companies by name / role / skills / minimum package
- Reports: total placed, highest package, average package, department-wise %
- SQLite storage with foreign-key constraints
- OOP design (`Database`, `*Service` classes) + exception handling

## Run
```
python main.py
```
No third-party dependencies — only the Python standard library (Python 3.10+).

## Files
- `database.py` — schema + connection helper
- `models.py` — service classes & validation
- `main.py` — Tkinter GUI
- `placement.db` — created on first run
