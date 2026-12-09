from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path


APP_NAME = "TeacherRollCall"


def default_data_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return base / APP_NAME


class Database:
    def __init__(self, path: Path | str | None = None) -> None:
        data_dir = default_data_dir()
        self.path = Path(path) if path else data_dir / "roll_call.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._create_schema()

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _create_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS classes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    class_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    student_no TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    UNIQUE(class_id, name COLLATE NOCASE),
                    FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS call_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    class_id INTEGER NOT NULL,
                    student_id INTEGER,
                    student_name TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT '未标记',
                    called_at TEXT NOT NULL,
                    FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE,
                    FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE SET NULL
                );
                """
            )

    def list_classes(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT c.id, c.name, c.created_at, COUNT(s.id) AS student_count
                FROM classes c
                LEFT JOIN students s ON s.class_id = c.id
                GROUP BY c.id
                ORDER BY c.created_at DESC, c.id DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def add_class(self, name: str) -> int:
        name = " ".join(name.strip().split())
        if not name:
            raise ValueError("班级名称不能为空")
        try:
            with self.connect() as conn:
                cursor = conn.execute(
                    "INSERT INTO classes(name, created_at) VALUES (?, ?)",
                    (name, datetime.now().isoformat(timespec="seconds")),
                )
                return int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"班级“{name}”已存在") from exc

    def ensure_class(self, name: str) -> int:
        normalized = " ".join(name.strip().split()) or "未命名班级"
        with self.connect() as conn:
            row = conn.execute("SELECT id FROM classes WHERE name = ? COLLATE NOCASE", (normalized,)).fetchone()
            if row:
                return int(row["id"])
            cursor = conn.execute(
                "INSERT INTO classes(name, created_at) VALUES (?, ?)",
                (normalized, datetime.now().isoformat(timespec="seconds")),
            )
            return int(cursor.lastrowid)

    def rename_class(self, class_id: int, name: str) -> None:
        name = " ".join(name.strip().split())
        if not name:
            raise ValueError("班级名称不能为空")
        try:
            with self.connect() as conn:
                conn.execute("UPDATE classes SET name = ? WHERE id = ?", (name, class_id))
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"班级“{name}”已存在") from exc

    def delete_class(self, class_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM classes WHERE id = ?", (class_id,))

    def list_students(self, class_id: int) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, name, student_no FROM students WHERE class_id = ? ORDER BY id",
                (class_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_student(self, class_id: int, name: str, student_no: str = "") -> int:
        name = " ".join(name.strip().split())
        if not name:
            raise ValueError("姓名不能为空")
        try:
            with self.connect() as conn:
                cursor = conn.execute(
                    "INSERT INTO students(class_id, name, student_no, created_at) VALUES (?, ?, ?, ?)",
                    (class_id, name, student_no.strip(), datetime.now().isoformat(timespec="seconds")),
                )
                return int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"名单中已有“{name}”") from exc

    def import_students(self, class_id: int, names: list[str]) -> tuple[int, int]:
        added = 0
        skipped = 0
        now = datetime.now().isoformat(timespec="seconds")
        with self.connect() as conn:
            for raw_name in names:
                name = " ".join(str(raw_name).strip().split())
                if not name:
                    continue
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO students(class_id, name, created_at) VALUES (?, ?, ?)",
                    (class_id, name, now),
                )
                if cursor.rowcount:
                    added += 1
                else:
                    skipped += 1
        return added, skipped

    def delete_student(self, student_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM students WHERE id = ?", (student_id,))

    def record_call(self, class_id: int, student_id: int | None, student_name: str) -> int:
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO call_history(class_id, student_id, student_name, called_at)
                VALUES (?, ?, ?, ?)
                """,
                (class_id, student_id, student_name, datetime.now().isoformat(timespec="seconds")),
            )
            return int(cursor.lastrowid)

    def update_call_status(self, history_id: int, status: str) -> None:
        allowed = {"未标记", "到课", "迟到", "请假", "缺席"}
        if status not in allowed:
            raise ValueError("无效的点名状态")
        with self.connect() as conn:
            conn.execute("UPDATE call_history SET status = ? WHERE id = ?", (status, history_id))

    def list_history(self, class_id: int, limit: int = 30) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, student_name, status, called_at
                FROM call_history
                WHERE class_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (class_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def summary(self) -> dict:
        with self.connect() as conn:
            classes = conn.execute("SELECT COUNT(*) FROM classes").fetchone()[0]
            students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            calls = conn.execute("SELECT COUNT(*) FROM call_history").fetchone()[0]
        return {"classes": classes, "students": students, "calls": calls}
