"""
db.py — talks to Postgres using SQLAlchemy
===========================================

Think of this as the "phone line" to the database.
It sets up the connection, defines what tables look like
(in Python-ese), and gives us helper functions to ask
questions like "who are the students?" or "mark this
student's submission."
"""

import os
from datetime import datetime
from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean, DateTime,
    ForeignKey, UniqueConstraint, text as sa_text
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# --- Tell SQLAlchemy what your tables look like ---
Base = declarative_base()


class Student(Base):
    """One student in the class."""
    __tablename__ = "students"

    id = Column(Integer, primary_key=True)
    student_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    telegram_id = Column(String(100))
    section = Column(String(50))


class Assignment(Base):
    """One assignment (homework) given by the professor."""
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    drive_folder_id = Column(String(255))
    deadline = Column(DateTime, nullable=False)
    reminder_sent = Column(Boolean, default=False)


class Submission(Base):
    """One student's submission for one assignment."""
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"))
    student_id = Column(Integer, ForeignKey("students.id"))
    submitted_at = Column(DateTime, nullable=False)

    # A student can only submit once per assignment
    __table_args__ = (
        UniqueConstraint("assignment_id", "student_id"),
    )

    # These let us easily get the related student/assignment data
    student = relationship("Student")
    assignment = relationship("Assignment")


def get_session():
    """Create a connection to the database and return a session object.

    You use this session to run queries (like "get me all students").
    """
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    Session = sessionmaker(bind=engine)
    return Session()


# ============================================================
# QUERY FUNCTIONS — these are the actual questions we can ask
# ============================================================

def get_students(section: str | None = None) -> list[dict]:
    """Get all students, optionally filtered by section.

    Returns a list of dicts like:
        [{"id": 1, "student_id": "S1001", "name": "Alice", ...}, ...]
    """
    session = get_session()
    try:
        query = session.query(Student)
        if section:
            query = query.filter(Student.section == section)
        students = query.all()
        return [
            {
                "id": s.id,
                "student_id": s.student_id,
                "name": s.name,
                "telegram_id": s.telegram_id,
                "section": s.section,
            }
            for s in students
        ]
    finally:
        session.close()


def get_assignment(assignment_id: int) -> dict | None:
    """Get details about one assignment by its ID."""
    session = get_session()
    try:
        a = session.query(Assignment).filter(Assignment.id == assignment_id).first()
        if not a:
            return None
        return {
            "id": a.id,
            "title": a.title,
            "drive_folder_id": a.drive_folder_id,
            "deadline": a.deadline.isoformat(),
            "reminder_sent": a.reminder_sent,
        }
    finally:
        session.close()


def get_all_assignments() -> list[dict]:
    """Get ALL assignments (used by the scheduler to check deadlines)."""
    session = get_session()
    try:
        assignments = session.query(Assignment).all()
        return [
            {
                "id": a.id,
                "title": a.title,
                "drive_folder_id": a.drive_folder_id,
                "deadline": a.deadline.isoformat(),
                "reminder_sent": a.reminder_sent,
            }
            for a in assignments
        ]
    finally:
        session.close()


def mark_submission(assignment_id: int, student_id: str, submitted_at: datetime) -> dict:
    """Record that a student submitted their work.

    If the submission already exists, we update the time instead.
    Returns a message saying what happened.
    """
    session = get_session()
    try:
        # First, find the student's internal ID
        student = session.query(Student).filter(Student.student_id == student_id).first()
        if not student:
            return {"status": "error", "message": f"Student {student_id} not found"}

        # Check if a submission already exists
        existing = session.query(Submission).filter(
            Submission.assignment_id == assignment_id,
            Submission.student_id == student.id,
        ).first()

        if existing:
            existing.submitted_at = submitted_at
            message = f"Updated existing submission time for {student.name}"
        else:
            sub = Submission(
                assignment_id=assignment_id,
                student_id=student.id,
                submitted_at=submitted_at,
            )
            session.add(sub)
            message = f"Recorded submission for {student.name}"

        session.commit()
        return {"status": "ok", "message": message}
    except Exception as e:
        session.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        session.close()


def list_missing_students(assignment_id: int) -> list[dict]:
    """Find students who HAVEN'T submitted a given assignment yet.

    This is the key question a TA asks: "who still needs to turn it in?"
    """
    session = get_session()
    try:
        # Get the assignment so we can verify it exists
        assignment = session.query(Assignment).filter(Assignment.id == assignment_id).first()
        if not assignment:
            return []

        # Find all students who are NOT in the submissions table for this assignment
        submitted_ids = (
            session.query(Submission.student_id)
            .filter(Submission.assignment_id == assignment_id)
            .subquery()
        )
        missing = (
            session.query(Student)
            .filter(~Student.id.in_(submitted_ids))
            .all()
        )
        return [
            {
                "id": s.id,
                "student_id": s.student_id,
                "name": s.name,
                "section": s.section,
                "telegram_id": s.telegram_id,
            }
            for s in missing
        ]
    finally:
        session.close()


def mark_reminder_sent(assignment_id: int) -> dict:
    """Mark that we've already sent a reminder for this assignment.

    This prevents us from bugging students twice!
    """
    session = get_session()
    try:
        assignment = session.query(Assignment).filter(Assignment.id == assignment_id).first()
        if not assignment:
            return {"status": "error", "message": f"Assignment {assignment_id} not found"}
        assignment.reminder_sent = True
        session.commit()
        return {"status": "ok", "message": f"Reminder marked as sent for assignment {assignment_id}"}
    except Exception as e:
        session.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        session.close()


def get_submission_stats(assignment_id: int) -> dict:
    """Get summary stats: how many submitted, how many missing.

    Returns something like:
        {"total_students": 8, "submitted": 5, "missing": 3,
         "submission_rate": "62.5%"}
    """
    session = get_session()
    try:
        assignment = session.query(Assignment).filter(Assignment.id == assignment_id).first()
        if not assignment:
            return {"status": "error", "message": f"Assignment {assignment_id} not found"}

        total = session.query(Student).count()
        submitted_count = (
            session.query(Submission)
            .filter(Submission.assignment_id == assignment_id)
            .count()
        )
        missing_count = total - submitted_count

        return {
            "assignment_id": assignment_id,
            "assignment_title": assignment.title,
            "total_students": total,
            "submitted": submitted_count,
            "missing": missing_count,
            "submission_rate": f"{(submitted_count / total * 100):.1f}%" if total > 0 else "0%",
        }
    finally:
        session.close()