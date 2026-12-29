
import sqlite3
from typing import Optional, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Student Health API", version="1.0")


# 1. VALIDATION MODELS

class Student(BaseModel):
    name: str = Field(min_length=2)
    age: int = Field(gt=0, le=100)
    department: str = Field(min_length=2)


class StudentPatch(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2)
    age: Optional[int] = Field(default=None, gt=0, le=100)
    department: Optional[str] = Field(default=None, min_length=2)


class HealthRecord(BaseModel):
    student_id: int = Field(gt=0)
    blood_group: Literal[
        "A+", "A-", "B+", "B-",
        "AB+", "AB-", "O+", "O-"
    ]
    allergies: str
    medical_history: str


class HealthRecordUpdate(BaseModel):
    blood_group: Literal[
        "A+", "A-", "B+", "B-",
        "AB+", "AB-", "O+", "O-"
    ]
    allergies: str
    medical_history: str


class HealthRecordPatch(BaseModel):
    blood_group: Optional[Literal[
        "A+", "A-", "B+", "B-",
        "AB+", "AB-", "O+", "O-"
    ]] = None
    allergies: Optional[str] = None
    medical_history: Optional[str] = None


# 2. DATABASE CONNECTION

def get_connection():
    conn = sqlite3.connect("student_health.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# 3. CREATE DATABASE TABLES

def create_table():
    conn = get_connection()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER,
        department TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS health_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        blood_group TEXT,
        allergies TEXT,
        medical_history TEXT,
        FOREIGN KEY (student_id)
        REFERENCES students(id)
    )
    """)

    conn.commit()
    conn.close()


create_table()


# 4. HOME API

@app.get("/")
def home():
    return {
        "message": "Welcome to Student Health API"
    }


# 5. HEALTH CHECK API

@app.get("/health")
def health():
    return {
        "status": "Healthy",
        "message": "Health API is working successfully"
    }


# 6. STUDENT MANAGEMENT

# GET ALL STUDENTS
@app.get("/students")
def get_students():
    conn = get_connection()

    students = conn.execute(
        "SELECT * FROM students"
    ).fetchall()

    conn.close()

    return [dict(s) for s in students]


# GET STUDENT BY ID
@app.get("/students/{student_id}")
def get_student(student_id: int):
    conn = get_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    conn.close()

    if student is None:
        raise HTTPException(404, "Student not found")

    return dict(student)


# ADD STUDENT
@app.post("/students", status_code=201)
def add_student(student: Student):
    conn = get_connection()

    cursor = conn.execute(
        """
        INSERT INTO students (name, age, department)
        VALUES (?, ?, ?)
        """,
        (student.name, student.age, student.department)
    )

    conn.commit()
    student_id = cursor.lastrowid
    conn.close()

    return {
        "message": "Student registered successfully",
        "student_id": student_id
    }


# UPDATE COMPLETE STUDENT DETAILS
@app.put("/students/{student_id}")
def update_student(student_id: int, student: Student):
    conn = get_connection()

    cursor = conn.execute(
        """
        UPDATE students
        SET name = ?, age = ?, department = ?
        WHERE id = ?
        """,
        (
            student.name,
            student.age,
            student.department,
            student_id
        )
    )

    conn.commit()
    updated = cursor.rowcount
    conn.close()

    if updated == 0:
        raise HTTPException(404, "Student not found")

    return {
        "message": "Student updated successfully"
    }


# PARTIALLY UPDATE STUDENT
@app.patch("/students/{student_id}")
def patch_student(student_id: int, data: StudentPatch):
    updates = data.dict(exclude_unset=True)

    if not updates:
        raise HTTPException(400, "No data provided")

    conn = get_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    if student is None:
        conn.close()
        raise HTTPException(404, "Student not found")

    for key, value in updates.items():
        conn.execute(
            f"UPDATE students SET {key} = ? WHERE id = ?",
            (value, student_id)
        )

    conn.commit()
    conn.close()

    return {
        "message": "Student partially updated successfully"
    }


# DELETE STUDENT AND ASSOCIATED HEALTH RECORDS
@app.delete("/students/{student_id}")
def delete_student(student_id: int):
    conn = get_connection()

    student = conn.execute(
        "SELECT id FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    if student is None:
        conn.close()
        raise HTTPException(404, "Student not found")

    conn.execute(
        "DELETE FROM health_records WHERE student_id = ?",
        (student_id,)
    )

    conn.execute(
        "DELETE FROM students WHERE id = ?",
        (student_id,)
    )

    conn.commit()
    conn.close()

    return {
        "message": "Student and associated health records deleted successfully"
    }


# 7. HEALTH RECORD MANAGEMENT

# ADD HEALTH RECORD
@app.post("/health-records", status_code=201)
def add_health_record(record: HealthRecord):
    conn = get_connection()

    student = conn.execute(
        "SELECT id FROM students WHERE id = ?",
        (record.student_id,)
    ).fetchone()

    if student is None:
        conn.close()
        raise HTTPException(404, "Student not found")

    cursor = conn.execute(
        """
        INSERT INTO health_records
        (student_id, blood_group, allergies, medical_history)
        VALUES (?, ?, ?, ?)
        """,
        (
            record.student_id,
            record.blood_group,
            record.allergies,
            record.medical_history
        )
    )

    conn.commit()
    record_id = cursor.lastrowid
    conn.close()

    return {
        "message": "Health record added successfully",
        "record_id": record_id
    }


# GET ALL HEALTH RECORDS
@app.get("/health-records")
def get_health_records():
    conn = get_connection()

    records = conn.execute(
        "SELECT * FROM health_records"
    ).fetchall()

    conn.close()

    return [dict(r) for r in records]


# GET HEALTH RECORD BY ID
@app.get("/health-records/{record_id}")
def get_health_record(record_id: int):
    conn = get_connection()

    record = conn.execute(
        "SELECT * FROM health_records WHERE id = ?",
        (record_id,)
    ).fetchone()

    conn.close()

    if record is None:
        raise HTTPException(404, "Health record not found")

    return dict(record)


# UPDATE COMPLETE HEALTH RECORD
@app.put("/health-records/{record_id}")
def update_health_record(
    record_id: int,
    record: HealthRecordUpdate
):
    conn = get_connection()

    cursor = conn.execute(
        """
        UPDATE health_records
        SET blood_group = ?,
            allergies = ?,
            medical_history = ?
        WHERE id = ?
        """,
        (
            record.blood_group,
            record.allergies,
            record.medical_history,
            record_id
        )
    )

    conn.commit()
    updated = cursor.rowcount
    conn.close()

    if updated == 0:
        raise HTTPException(404, "Health record not found")

    return {
        "message": "Health record updated successfully"
    }


# PARTIALLY UPDATE HEALTH RECORD
@app.patch("/health-records/{record_id}")
def patch_health_record(
    record_id: int,
    data: HealthRecordPatch
):
    updates = data.dict(exclude_unset=True)

    if not updates:
        raise HTTPException(400, "No data provided")

    conn = get_connection()

    record = conn.execute(
        "SELECT * FROM health_records WHERE id = ?",
        (record_id,)
    ).fetchone()

    if record is None:
        conn.close()
        raise HTTPException(404, "Health record not found")

    for key, value in updates.items():
        conn.execute(
            f"UPDATE health_records SET {key} = ? WHERE id = ?",
            (value, record_id)
        )

    conn.commit()
    conn.close()

    return {
        "message": "Health record partially updated successfully"
    }


# DELETE HEALTH RECORD
@app.delete("/health-records/{record_id}")
def delete_health_record(record_id: int):
    conn = get_connection()

    cursor = conn.execute(
        "DELETE FROM health_records WHERE id = ?",
        (record_id,)
    )

    conn.commit()
    deleted = cursor.rowcount
    conn.close()

    if deleted == 0:
        raise HTTPException(404, "Health record not found")

    return {
        "message": "Health record deleted successfully"
    }
