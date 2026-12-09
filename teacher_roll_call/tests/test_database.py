from teacher_roll_call.database import Database


def test_database_class_students_and_history(tmp_path):
    db = Database(tmp_path / "test.db")
    class_id = db.add_class("高一（3）班")
    student_id = db.add_student(class_id, "张三", "2026001")
    added, skipped = db.import_students(class_id, ["李四", "张三", "王五"])
    assert (added, skipped) == (2, 1)
    assert [s["name"] for s in db.list_students(class_id)] == ["张三", "李四", "王五"]

    history_id = db.record_call(class_id, student_id, "张三")
    db.update_call_status(history_id, "到课")
    assert db.list_history(class_id)[0]["status"] == "到课"
    assert db.summary() == {"classes": 1, "students": 3, "calls": 1}


def test_duplicate_class_and_student_are_rejected(tmp_path):
    db = Database(tmp_path / "test.db")
    class_id = db.add_class("一班")
    db.add_student(class_id, "陈晨")
    try:
        db.add_class("一班")
        assert False, "duplicate class should fail"
    except ValueError:
        pass
    try:
        db.add_student(class_id, "陈晨")
        assert False, "duplicate student should fail"
    except ValueError:
        pass
