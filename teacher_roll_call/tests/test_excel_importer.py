from openpyxl import Workbook
from zipfile import ZIP_DEFLATED, ZipFile

from teacher_roll_call.excel_importer import assess_name, parse_roster


def test_detects_name_and_class_columns(tmp_path):
    path = tmp_path / "roster.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "总名单"
    sheet.append(["序号", "学生姓名", "班级名称"])
    sheet.append([1, "张三", "高一（1）班"])
    sheet.append([2, "李四", "高一（1）班"])
    sheet.append([3, "王五", "高一（2）班"])
    workbook.save(path)

    result = parse_roster(path)
    assert result.groups == {"高一（1）班": ["张三", "李四"], "高一（2）班": ["王五"]}


def test_uses_sheet_names_as_class_names(tmp_path):
    path = tmp_path / "students.xlsx"
    workbook = Workbook()
    first = workbook.active
    first.title = "七年级1班"
    first.append(["姓名"])
    first.append(["赵一"])
    second = workbook.create_sheet("七年级2班")
    second.append(["姓名"])
    second.append(["钱二"])
    workbook.save(path)

    result = parse_roster(path)
    assert result.groups == {"七年级1班": ["赵一"], "七年级2班": ["钱二"]}


def test_csv_fallback_detection(tmp_path):
    path = tmp_path / "二班.csv"
    path.write_text("序号,姓名\n1,孙一\n2,周二\n", encoding="utf-8-sig")
    result = parse_roster(path)
    assert result.groups == {"二班": ["孙一", "周二"]}


def test_recognizes_screenshot_style_student_export(tmp_path):
    path = tmp_path / "博士名单.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Sheet1"
    sheet.append(["姓名", "性别代码", "性别", "年级代码", "年级", "学生类别代码", "学生类别", "院系"])
    sheet.append(["黄涛平", 1, "男", 2026, "2026级", "01", "学术博士", 42])
    sheet.append(["李鑫畅", 1, "男", 2026, "2026级", "01", "学术博士", 42])
    sheet.append(["李文雅", 2, "女", 2026, "2026级", "01", "学术博士", 42])
    workbook.save(path)

    result = parse_roster(path)

    assert result.groups == {"博士名单": ["黄涛平", "李鑫畅", "李文雅"]}
    assert result.detections == ["Sheet1：表头“姓名”"]


def test_tolerates_invisible_and_split_name_header(tmp_path):
    path = tmp_path / "名单.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "一班"
    sheet.append(["\ufeff 学\n生 姓名 ", "备注"])
    sheet.append(["欧阳娜娜", "正常"])
    workbook.save(path)

    assert parse_roster(path).groups == {"一班": ["欧阳娜娜"]}


def test_multilingual_name_assessment():
    high_confidence = [
        "欧阳娜娜",
        "迪丽热巴·迪力木拉提",
        "Mary Jean Smith",
        "Jean-Louis Picard",
        "Anne O’Neill",
        "José Álvarez",
        "Harry S. Truman",
        "山田太郎",
        "さとう みどり",
        "サトウ・ミドリ",
        "김민준",
        "Александр Иванов",
        "محمد علي",
    ]
    for name in high_confidence:
        assessment = assess_name(name)
        assert assessment.possible, (name, assessment)
        assert assessment.label == "高置信", (name, assessment)


def test_rejects_administrative_values_and_identifiers():
    rejected = ["20260001", "男", "学术博士", "test@example.com", "=A1"]
    for value in rejected:
        assert not assess_name(value).possible


def test_headerless_fallback_avoids_repeated_gender_and_category_columns(tmp_path):
    path = tmp_path / "无表头.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "试验班"
    sheet.append(["赵一", "男", "学术博士"])
    sheet.append(["钱二", "女", "学术博士"])
    sheet.append(["孙三", "男", "学术博士"])
    sheet.append(["李四", "女", "学术博士"])
    workbook.save(path)

    assert parse_roster(path).groups == {"试验班": ["赵一", "钱二", "孙三", "李四"]}


def test_explicit_name_column_surfaces_bad_cells_unchecked(tmp_path):
    path = tmp_path / "待核对.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "一班"
    sheet.append(["姓名"])
    sheet.append(["张三"])
    sheet.append(["20260001"])
    workbook.save(path)

    result = parse_roster(path)

    assert [entry.name for entry in result.entries] == ["张三", "20260001"]
    assert [entry.include for entry in result.entries] == [True, False]
    assert result.groups == {"一班": ["张三"]}


def test_reads_export_with_false_a1_dimension(tmp_path):
    """Regression for school exports whose XML says A1 but contains full rows."""
    normal = tmp_path / "normal.xlsx"
    broken = tmp_path / "学校导出.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "data"
    sheet.append(["姓名", "性别代码", "性别", "年级代码", "年级"])
    sheet.append(["黄涛平", "1", "男", "2026", "2026级"])
    sheet.append(["李鑫畅", "1", "男", "2026", "2026级"])
    sheet.append(["李文雅", "2", "女", "2026", "2026级"])
    workbook.save(normal)

    with ZipFile(normal, "r") as source, ZipFile(broken, "w", ZIP_DEFLATED) as target:
        for item in source.infolist():
            content = source.read(item.filename)
            if item.filename == "xl/worksheets/sheet1.xml":
                content = content.replace(b'<dimension ref="A1:E4"/>', b'<dimension ref="A1"/>')
            target.writestr(item, content)

    result = parse_roster(broken)

    assert result.rows_read == 4
    assert result.groups == {"学校导出": ["黄涛平", "李鑫畅", "李文雅"]}
