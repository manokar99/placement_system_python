"""Domain services: students, companies, applications, auth, analytics."""
from typing import Optional
from database import Database, hash_password

STATUSES = ["Applied", "Shortlisted", "Interview Scheduled", "Selected", "Rejected"]


class ValidationError(Exception):
    pass


def _norm_skills(s: str) -> list[str]:
    return [x.strip().lower() for x in s.split(",") if x.strip()]


class AuthService:
    def __init__(self, db: Database):
        self.db = db

    def login(self, username: str, password: str) -> bool:
        with self.db.connect() as c:
            row = c.execute(
                "SELECT password_hash FROM admins WHERE username=?", (username,)
            ).fetchone()
        return bool(row and row["password_hash"] == hash_password(password))


class StudentService:
    def __init__(self, db: Database):
        self.db = db

    def add(self, sid, name, dept, cgpa, skills, email, phone):
        self._validate(sid, name, dept, cgpa, skills, email, phone)
        with self.db.connect() as c:
            try:
                c.execute(
                    "INSERT INTO students VALUES (?,?,?,?,?,?,?)",
                    (sid, name, dept, float(cgpa), skills, email, phone),
                )
            except Exception as e:
                raise ValidationError(f"Could not add student: {e}")

    def update(self, sid, name, dept, cgpa, skills, email, phone):
        self._validate(sid, name, dept, cgpa, skills, email, phone)
        with self.db.connect() as c:
            cur = c.execute(
                "UPDATE students SET name=?, department=?, cgpa=?, skills=?, email=?, phone=? WHERE student_id=?",
                (name, dept, float(cgpa), skills, email, phone, sid),
            )
            if cur.rowcount == 0:
                raise ValidationError("Student not found.")

    def delete(self, sid):
        with self.db.connect() as c:
            cur = c.execute("DELETE FROM students WHERE student_id=?", (sid,))
            if cur.rowcount == 0:
                raise ValidationError("Student not found.")

    def list_all(self):
        with self.db.connect() as c:
            return c.execute("SELECT * FROM students ORDER BY student_id").fetchall()

    def search(self, query: str, field: str = "name"):
        field = field if field in {"name", "department", "skills"} else "name"
        with self.db.connect() as c:
            return c.execute(
                f"SELECT * FROM students WHERE LOWER({field}) LIKE ? ORDER BY student_id",
                (f"%{query.lower()}%",),
            ).fetchall()

    def get(self, sid) -> Optional[dict]:
        with self.db.connect() as c:
            return c.execute("SELECT * FROM students WHERE student_id=?", (sid,)).fetchone()

    @staticmethod
    def _validate(sid, name, dept, cgpa, skills, email, phone):
        if not all([sid, name, dept, skills, email, phone]):
            raise ValidationError("All fields are required.")
        try:
            v = float(cgpa)
        except Exception:
            raise ValidationError("CGPA must be a number.")
        if not 0 <= v <= 10:
            raise ValidationError("CGPA must be between 0 and 10.")
        if "@" not in email:
            raise ValidationError("Invalid email address.")
        if not phone.replace("+", "").replace("-", "").isdigit() or len(phone) < 7:
            raise ValidationError("Invalid phone number.")


class CompanyService:
    def __init__(self, db: Database):
        self.db = db

    def add(self, name, role, min_cgpa, req_skills, package, drive_date):
        self._validate(name, role, min_cgpa, req_skills, package, drive_date)
        with self.db.connect() as c:
            c.execute(
                "INSERT INTO companies(name, role, min_cgpa, required_skills, package, drive_date) VALUES (?,?,?,?,?,?)",
                (name, role, float(min_cgpa), req_skills, float(package), drive_date),
            )

    def update(self, cid, name, role, min_cgpa, req_skills, package, drive_date):
        self._validate(name, role, min_cgpa, req_skills, package, drive_date)
        with self.db.connect() as c:
            cur = c.execute(
                "UPDATE companies SET name=?, role=?, min_cgpa=?, required_skills=?, package=?, drive_date=? WHERE id=?",
                (name, role, float(min_cgpa), req_skills, float(package), drive_date, cid),
            )
            if cur.rowcount == 0:
                raise ValidationError("Company not found.")

    def delete(self, cid):
        with self.db.connect() as c:
            cur = c.execute("DELETE FROM companies WHERE id=?", (cid,))
            if cur.rowcount == 0:
                raise ValidationError("Company not found.")

    def list_all(self):
        with self.db.connect() as c:
            return c.execute("SELECT * FROM companies ORDER BY drive_date DESC").fetchall()

    def get(self, cid):
        with self.db.connect() as c:
            return c.execute("SELECT * FROM companies WHERE id=?", (cid,)).fetchone()

    def search(self, query: str, field: str = "role"):
        field = field if field in {"name", "role", "required_skills"} else "role"
        with self.db.connect() as c:
            return c.execute(
                f"SELECT * FROM companies WHERE LOWER({field}) LIKE ? ORDER BY drive_date DESC",
                (f"%{query.lower()}%",),
            ).fetchall()

    def search_by_package(self, min_pkg: float):
        with self.db.connect() as c:
            return c.execute(
                "SELECT * FROM companies WHERE package >= ? ORDER BY package DESC", (float(min_pkg),)
            ).fetchall()

    @staticmethod
    def _validate(name, role, min_cgpa, req_skills, package, drive_date):
        if not all([name, role, req_skills, drive_date]):
            raise ValidationError("All fields are required.")
        try:
            if not 0 <= float(min_cgpa) <= 10:
                raise ValidationError("Min CGPA must be 0-10.")
            if float(package) < 0:
                raise ValidationError("Package must be non-negative.")
        except ValueError:
            raise ValidationError("CGPA and Package must be numeric.")


class ApplicationService:
    def __init__(self, db: Database, students: StudentService, companies: CompanyService):
        self.db = db
        self.students = students
        self.companies = companies

    @staticmethod
    def is_eligible(student, company) -> tuple[bool, str]:
        if student["cgpa"] < company["min_cgpa"]:
            return False, f"CGPA {student['cgpa']} < required {company['min_cgpa']}"
        req = set(_norm_skills(company["required_skills"]))
        have = set(_norm_skills(student["skills"]))
        missing = req - have
        if missing:
            return False, f"Missing skills: {', '.join(sorted(missing))}"
        return True, "Eligible"

    def register(self, student_id, company_id):
        s = self.students.get(student_id)
        if not s:
            raise ValidationError("Student not found.")
        c = self.companies.get(company_id)
        if not c:
            raise ValidationError("Company not found.")
        ok, reason = self.is_eligible(s, c)
        if not ok:
            raise ValidationError(f"Not eligible: {reason}")
        with self.db.connect() as conn:
            try:
                conn.execute(
                    "INSERT INTO applications(student_id, company_id, status) VALUES (?,?, 'Applied')",
                    (student_id, company_id),
                )
            except Exception:
                raise ValidationError("Student already registered for this drive.")

    def set_status(self, app_id, status):
        if status not in STATUSES:
            raise ValidationError("Invalid status.")
        with self.db.connect() as c:
            cur = c.execute("UPDATE applications SET status=? WHERE id=?", (status, app_id))
            if cur.rowcount == 0:
                raise ValidationError("Application not found.")

    def list_all(self):
        with self.db.connect() as c:
            return c.execute(
                """SELECT a.id, a.status, s.student_id, s.name AS student_name, s.department,
                          c.id AS company_id, c.name AS company_name, c.role, c.package
                   FROM applications a
                   JOIN students s ON s.student_id = a.student_id
                   JOIN companies c ON c.id = a.company_id
                   ORDER BY a.id DESC"""
            ).fetchall()


class AnalyticsService:
    def __init__(self, db: Database):
        self.db = db

    def report(self) -> dict:
        with self.db.connect() as c:
            total_students = c.execute("SELECT COUNT(*) n FROM students").fetchone()["n"]
            placed_rows = c.execute(
                """SELECT DISTINCT s.student_id, s.department, c.package
                   FROM applications a
                   JOIN students s ON s.student_id=a.student_id
                   JOIN companies c ON c.id=a.company_id
                   WHERE a.status='Selected'"""
            ).fetchall()
        placed_ids = {r["student_id"] for r in placed_rows}
        packages = [r["package"] for r in placed_rows]
        # Department-wise
        with self.db.connect() as c:
            dept_totals = {r["department"]: r["n"] for r in c.execute(
                "SELECT department, COUNT(*) n FROM students GROUP BY department"
            ).fetchall()}
        dept_placed: dict[str, int] = {}
        for r in placed_rows:
            dept_placed[r["department"]] = dept_placed.get(r["department"], 0) + 1
        dept_pct = {
            d: (dept_placed.get(d, 0) / n * 100 if n else 0.0) for d, n in dept_totals.items()
        }
        return {
            "total_students": total_students,
            "placed_count": len(placed_ids),
            "highest_package": max(packages) if packages else 0.0,
            "average_package": (sum(packages) / len(packages)) if packages else 0.0,
            "dept_percentage": dept_pct,
        }
