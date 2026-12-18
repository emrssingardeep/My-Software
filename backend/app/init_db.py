"""Bootstrap the database with migrations, buckets and seed data."""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import sync_database_url
from app.middleware.auth import hash_password
from app.models.class_ import Class, ClassStudent
from app.models.enums import ModuleType, UserRole
from app.models.module import Module
from app.models.progress import StudentProgress
from app.models.settings import SystemSetting
from app.models.user import User
from app.services.storage import ensure_buckets


logger = logging.getLogger("init_db")
logging.basicConfig(level=logging.INFO)


DEFAULT_MODULES = {
    ModuleType.listening: ("Listening", "Audio-based comprehension", "ear"),
    ModuleType.reading: ("Reading", "Reading comprehension and vocabulary", "book"),
    ModuleType.writing: ("Writing", "Short-answer and essay practice", "pencil"),
    ModuleType.speaking: ("Speaking", "Recorded speaking prompts", "mic"),
}


def _run_alembic() -> None:
    cwd = Path(__file__).resolve().parent.parent
    cmd = [sys.executable, "-m", "alembic", "upgrade", "head"]
    logger.info("Running: %s (cwd=%s)", " ".join(cmd), cwd)
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        raise RuntimeError(f"alembic upgrade head failed with code {result.returncode}")


def _seed(session: Session) -> None:
    # 1) ai_provider default
    if session.execute(select(SystemSetting).limit(1)).scalar_one_or_none() is None:
        session.add(SystemSetting(key="ai_provider", value="rules"))
        logger.info("Seeded system_settings.ai_provider = rules")

    # 2) modules
    for mtype, (title, desc, icon) in DEFAULT_MODULES.items():
        existing = session.execute(
            select(Module).where(Module.module_type == mtype)
        ).scalar_one_or_none()
        if existing is None:
            session.add(
                Module(module_type=mtype, title=title, description=desc, icon=icon)
            )
            logger.info("Seeded module %s", mtype.value)

    session.commit()
    modules = {m.module_type: m for m in session.execute(select(Module)).scalars()}

    # 3) users
    existing_user = session.execute(select(User).limit(1)).scalar_one_or_none()
    if existing_user is None:
        seeds = [
            ("admin", "Admin@123", UserRole.admin, "Admin"),
            ("teacher1", "Teacher@123", UserRole.teacher, "Teacher One"),
            ("teacher2", "Teacher@123", UserRole.teacher, "Teacher Two"),
            ("student1", "Student@123", UserRole.student, "Student One"),
            ("student2", "Student@123", UserRole.student, "Student Two"),
            ("student3", "Student@123", UserRole.student, "Student Three"),
            ("student4", "Student@123", UserRole.student, "Student Four"),
            ("student5", "Student@123", UserRole.student, "Student Five"),
        ]
        for username, password, role, full_name in seeds:
            session.add(
                User(
                    username=username,
                    hashed_password=hash_password(password),
                    role=role,
                    full_name=full_name,
                    is_active=True,
                )
            )
            logger.info("Seeded user %s", username)
        session.commit()

    teacher1 = session.execute(select(User).where(User.username == "teacher1")).scalar_one()
    students = session.execute(
        select(User).where(User.role == UserRole.student).order_by(User.username.asc())
    ).scalars().all()

    # 4) class 10A
    klass = session.execute(
        select(Class).where(Class.name == "Class 10A")
    ).scalar_one_or_none()
    if klass is None:
        klass = Class(
            name="Class 10A",
            section="10A",
            academic_year="2026-2027",
            teacher_id=teacher1.id,
        )
        session.add(klass)
        session.commit()
        logger.info("Seeded class %s", klass.name)

    # 5) enrol first 5 students
    for student in students[:5]:
        exists = session.execute(
            select(ClassStudent).where(
                ClassStudent.class_id == klass.id,
                ClassStudent.student_id == student.id,
            )
        ).scalar_one_or_none()
        if exists is None:
            session.add(ClassStudent(class_id=klass.id, student_id=student.id))
    session.commit()

    # 6) progress rows for each student × module
    for student in students:
        for module in modules.values():
            exists = session.execute(
                select(StudentProgress).where(
                    StudentProgress.student_id == student.id,
                    StudentProgress.module_id == module.id,
                )
            ).scalar_one_or_none()
            if exists is None:
                session.add(
                    StudentProgress(
                        student_id=student.id,
                        module_id=module.id,
                        exercises_completed=0,
                        exercises_total=0,
                        avg_score=None,
                        streak_days=0,
                        points=0,
                    )
                )
    session.commit()


def main() -> None:
    _run_alembic()

    try:
        ensure_buckets()
    except Exception as exc:
        logger.warning("MinIO bucket init failed (continuing): %s", exc)

    engine = create_engine(sync_database_url(), future=True)
    with Session(engine) as session:
        _seed(session)


if __name__ == "__main__":
    main()
