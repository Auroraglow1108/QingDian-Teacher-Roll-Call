import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from teacher_roll_call.widgets import RouletteWidget


def _app():
    return QApplication.instance() or QApplication([])


def test_finished_name_survives_roster_refresh():
    _app()
    roulette = RouletteWidget()
    roulette.set_names(["张三", "李四", "王五"])

    assert roulette.spin("李四")
    roulette.elapsed = roulette.duration - roulette.timer.interval()
    roulette._tick()

    assert not roulette.spinning
    assert roulette.held_name == "李四"
    assert round(roulette.position) % len(roulette.names) == 1

    roulette.set_names(["张三", "李四", "王五"])

    assert roulette.held_name == "李四"
    assert roulette.position == 1.0


def test_next_spin_and_class_change_clear_previous_result():
    _app()
    roulette = RouletteWidget()
    roulette.set_names(["张三", "李四"])
    roulette.held_name = "李四"
    roulette.set_names(["张三", "李四"])

    assert roulette.spin("张三")
    assert roulette.held_name == ""
    roulette.timer.stop()

    roulette.held_name = "李四"
    roulette.clear_result()
    assert roulette.held_name == ""
    assert roulette.position == 0.0
