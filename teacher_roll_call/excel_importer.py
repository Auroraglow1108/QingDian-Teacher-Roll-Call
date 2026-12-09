from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook


NAME_HEADERS = {
    "姓名", "学生姓名", "学员姓名", "学生名字", "名字", "中文姓名", "英文姓名",
    "日文姓名", "姓名全称", "姓名名称", "name", "fullname", "studentname",
    "studentfullname", "legalname", "displayname", "氏名", "学生氏名", "生徒氏名",
    "名前", "성명", "학생이름", "이름",
}
CLASS_HEADERS = {
    "班级", "班级名称", "所属班级", "行政班", "教学班", "年级班级", "class",
    "classname", "gradeclass", "section", "クラス", "学級", "반", "학급",
}
NO_HEADERS = {"学号", "序号", "编号", "id", "no", "number", "studentid", "studentno"}
GENERIC_SHEETS = {"sheet", "sheet1", "工作表1", "学生名单", "名单", "学生信息", "data"}
NEGATIVE_NAME_HEADERS = {
    "性别", "性别代码", "年级", "年级代码", "学生类别", "学生类别代码", "院系",
    "专业", "课程", "邮箱", "电话", "地址", "备注", "状态", "学号", "序号", "编号",
    "gender", "grade", "department", "major", "email", "phone", "address", "status",
}
ADMIN_VALUES = {
    "男", "女", "未知", "是", "否", "在读", "毕业", "休学", "博士", "硕士", "本科",
    "学术博士", "专业博士", "留学生", "交换生", "普通学生", "male", "female", "unknown",
    "yes", "no", "active", "inactive", "present", "absent",
}

INVISIBLE_CHARS = "\ufeff\u200b\u200c\u200d\u2060\u00ad"
APOSTROPHES = "'’ʼʻ＇"
HYPHENS = "-‐‑‒–—﹘﹣－"
MIDDLE_DOTS = "·・•‧∙･"
NAME_SEPARATORS = set(" " + APOSTROPHES + HYPHENS + MIDDLE_DOTS)


@dataclass(frozen=True)
class NameAssessment:
    score: float
    label: str
    note: str
    possible: bool


@dataclass
class ImportEntry:
    name: str
    class_name: str
    source_sheet: str
    source_row: int
    assessment: NameAssessment
    include: bool = True


@dataclass
class ImportResult:
    entries: list[ImportEntry]
    sheets_read: int
    rows_read: int
    detections: list[str] = field(default_factory=list)

    @property
    def groups(self) -> dict[str, list[str]]:
        groups: dict[str, list[str]] = {}
        seen: dict[str, set[str]] = {}
        for entry in self.entries:
            if not entry.include:
                continue
            class_name = normalize_text(entry.class_name) or "导入班级"
            name = normalize_name(entry.name)
            key = name.casefold()
            seen.setdefault(class_name, set())
            if name and key not in seen[class_name]:
                groups.setdefault(class_name, []).append(name)
                seen[class_name].add(key)
        return groups

    @property
    def total_names(self) -> int:
        return sum(len(names) for names in self.groups.values())

    @property
    def candidate_count(self) -> int:
        return len(self.entries)

    @property
    def review_count(self) -> int:
        return sum(1 for entry in self.entries if entry.assessment.label != "高置信")


def normalize_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    # Keep display punctuation (for example “高一（1）班”) intact. Header and
    # comparison keys are compatibility-normalized separately in ``_key``.
    text = unicodedata.normalize("NFC", str(value))
    text = text.translate({ord(ch): None for ch in INVISIBLE_CHARS})
    return " ".join(text.replace("\u3000", " ").strip().split())


def normalize_name(value: object) -> str:
    text = unicodedata.normalize("NFKC", normalize_text(value))
    table = {ord(ch): "'" for ch in APOSTROPHES if ch != "'"}
    table.update({ord(ch): "-" for ch in HYPHENS if ch != "-"})
    table.update({ord(ch): "·" for ch in MIDDLE_DOTS if ch != "·"})
    return text.translate(table).strip(" '-·")


def _is_letter(ch: str) -> bool:
    return unicodedata.category(ch).startswith("L")


def _key(value: object) -> str:
    text = unicodedata.normalize("NFKC", normalize_text(value)).casefold()
    return "".join(ch for ch in text if ch.isalnum() or _is_letter(ch))


def _script(ch: str) -> str:
    code = ord(ch)
    name = unicodedata.name(ch, "")
    if (
        0x3400 <= code <= 0x4DBF
        or 0x4E00 <= code <= 0x9FFF
        or 0xF900 <= code <= 0xFAFF
        or 0x20000 <= code <= 0x323AF
    ):
        return "Han"
    if 0x3040 <= code <= 0x309F:
        return "Hiragana"
    if 0x30A0 <= code <= 0x30FF or 0x31F0 <= code <= 0x31FF or 0xFF66 <= code <= 0xFF9F:
        return "Katakana"
    if 0xAC00 <= code <= 0xD7AF or 0x1100 <= code <= 0x11FF:
        return "Hangul"
    for script in ("LATIN", "CYRILLIC", "GREEK", "ARABIC", "HEBREW", "DEVANAGARI", "THAI"):
        if script in name:
            return script.title()
    return "Other"


def _normalized_keys(values: set[str]) -> set[str]:
    return {_key(item) for item in values}


def _header_score(value: object, targets: set[str], negative: set[str] | None = None) -> float:
    key = _key(value)
    if not key:
        return 0.0
    if negative and key in _normalized_keys(negative):
        return -1.0
    if key in _normalized_keys(targets):
        return 1.0
    if targets is NAME_HEADERS:
        if "姓名" in key or "氏名" in key or key.endswith("fullname"):
            if any(word in key for word in ("首字母", "缩写", "initial", "拼音码")):
                return 0.25
            return 0.88
        if key.endswith("name") and not any(word in key for word in ("class", "course", "school")):
            return 0.72
    if targets is CLASS_HEADERS and ("班级" in key or key.endswith("classname")):
        return 0.85
    return 0.0


def assess_name(value: object) -> NameAssessment:
    text = normalize_name(value)
    key = _key(text)
    if not text:
        return NameAssessment(0.0, "不可导入", "姓名为空", False)
    all_headers = NAME_HEADERS | CLASS_HEADERS | NO_HEADERS | NEGATIVE_NAME_HEADERS
    if key in _normalized_keys(all_headers):
        return NameAssessment(0.0, "不可导入", "这是列标题", False)
    if key in _normalized_keys(ADMIN_VALUES):
        return NameAssessment(0.0, "不可导入", "更像分类或状态，不像姓名", False)
    if len(text) > 80:
        return NameAssessment(0.0, "不可导入", "文本过长", False)
    if any(ch.isdigit() for ch in text):
        return NameAssessment(0.0, "不可导入", "包含数字", False)
    if "@" in text or "://" in text or text.startswith(("=", "+", "@")):
        return NameAssessment(0.0, "不可导入", "更像账号、链接或公式", False)

    letters: list[str] = []
    scripts: set[str] = set()
    invalid: list[str] = []
    for index, ch in enumerate(text):
        category = unicodedata.category(ch)
        if category.startswith("L"):
            letters.append(ch)
            scripts.add(_script(ch))
        elif category.startswith("M"):
            if not letters:
                invalid.append(ch)
        elif ch in NAME_SEPARATORS:
            continue
        elif ch == ".":
            previous = text[index - 1] if index else ""
            if not previous.isalpha():
                invalid.append(ch)
        else:
            invalid.append(ch)
    if invalid:
        shown = "".join(dict.fromkeys(invalid))[:5]
        return NameAssessment(0.12, "需检查", f"含非常见姓名字符：{shown}", False)
    if not letters:
        return NameAssessment(0.0, "不可导入", "不含文字", False)

    letter_count = len(letters)
    if len(scripts) > 1:
        scripts.discard("Other")
    has_kana = bool({"Hiragana", "Katakana"} & scripts)
    only_east_asian = scripts <= {"Han", "Hiragana", "Katakana", "Hangul"}
    only_latin = scripts == {"Latin"}

    if has_kana and only_east_asian and 1 <= letter_count <= 24:
        return NameAssessment(0.96, "高置信", "日文姓名字符（汉字/假名）", True)
    if scripts == {"Han"}:
        if "·" in text and 3 <= letter_count <= 20:
            return NameAssessment(0.92, "高置信", "含间隔号的少数民族或音译姓名", True)
        if 2 <= letter_count <= 6:
            return NameAssessment(0.98, "高置信", "常见中文姓名长度", True)
        if letter_count == 1:
            return NameAssessment(0.64, "需检查", "单字姓名较少见，请确认", True)
        if 7 <= letter_count <= 15:
            return NameAssessment(0.68, "需检查", "汉字姓名较长，请确认", True)
    if scripts == {"Hangul"} and 2 <= letter_count <= 12:
        return NameAssessment(0.94, "高置信", "韩文姓名字符", True)
    if only_latin:
        parts = [part for part in re.split(r"[ '\-·]+", text) if part]
        if 1 <= len(parts) <= 8 and 2 <= letter_count <= 70:
            note = "拉丁字母姓名（支持空格、连字符、撇号和变音符号）"
            return NameAssessment(0.93 if len(parts) >= 2 else 0.84, "高置信", note, True)
    other_name_scripts = {"Cyrillic", "Greek", "Arabic", "Hebrew", "Devanagari", "Thai", "Other"}
    if scripts <= other_name_scripts and 2 <= letter_count <= 70:
        return NameAssessment(0.84, "高置信", "Unicode 文字姓名", True)
    if 1 <= letter_count <= 70:
        return NameAssessment(0.58, "需检查", "姓名混用了多种文字，请确认", True)
    return NameAssessment(0.15, "需检查", "姓名长度异常", False)


def _default_class(sheet_name: str, file_stem: str) -> str:
    candidate = normalize_text(sheet_name)
    if _key(candidate) in _normalized_keys(GENERIC_SHEETS) or not candidate:
        candidate = normalize_text(file_stem)
    return candidate or "导入班级"


def _column_values(rows: list[tuple], column: int, start_row: int, limit: int = 160) -> list[object]:
    return [row[column] for row in rows[start_row : start_row + limit] if column < len(row) and normalize_text(row[column])]


def _profile_score(values: list[object]) -> tuple[float, int, float]:
    if not values:
        return -10.0, 0, 0.0
    assessments = [assess_name(value) for value in values]
    possible = [item for item in assessments if item.possible]
    strong = [item for item in possible if item.score >= 0.8]
    unique_ratio = len({normalize_name(value).casefold() for value in values}) / len(values)
    possible_ratio = len(possible) / len(values)
    repetition_penalty = 4.0 if len(values) >= 4 and unique_ratio < 0.35 else 0.0
    score = len(strong) * 1.2 + len(possible) * 0.35 + possible_ratio * 3.0 + unique_ratio - repetition_penalty
    return score, len(possible), possible_ratio


def _find_columns(rows: list[tuple]) -> tuple[int, int, int, float, str] | None:
    if not rows:
        return None
    max_cols = max((len(row) for row in rows[:200]), default=0)
    best: tuple[float, int, int, float] | None = None
    for row_index, row in enumerate(rows[:50]):
        for column in range(len(row)):
            header = _header_score(row[column], NAME_HEADERS, NEGATIVE_NAME_HEADERS)
            if header <= 0:
                continue
            profile, possible_count, _ = _profile_score(_column_values(rows, column, row_index + 1))
            if possible_count == 0:
                continue
            total = header * 20 + profile
            if best is None or total > best[0]:
                best = (total, row_index, column, header)
    if best:
        _, header_row, name_col, header_confidence = best
        class_col = -1
        class_score = 0.0
        for column, value in enumerate(rows[header_row]):
            score = _header_score(value, CLASS_HEADERS)
            if score > class_score:
                class_score, class_col = score, column
        label = normalize_text(rows[header_row][name_col])
        return header_row, name_col, class_col, header_confidence, f'表头“{label}”'

    candidates: list[tuple[float, int, int, float]] = []
    for column in range(max_cols):
        values = _column_values(rows, column, 0)
        score, possible_count, possible_ratio = _profile_score(values)
        if possible_count >= 2 and possible_ratio >= 0.55:
            candidates.append((score, column, possible_count, possible_ratio))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    score, name_col, _, ratio = candidates[0]
    if len(candidates) > 1 and score - candidates[1][0] < 0.8 and ratio < 0.82:
        return None
    return -1, name_col, -1, 0.0, f"第 {name_col + 1} 列（根据整列内容推断）"


def _parse_rows(
    rows: list[tuple], default_class: str, sheet_name: str
) -> tuple[list[ImportEntry], int, str | None]:
    found = _find_columns(rows)
    if not found:
        return [], len(rows), None
    header_row, name_col, class_col, header_confidence, detection = found
    entries: list[ImportEntry] = []
    start_row = header_row + 1
    explicit_header = header_confidence >= 0.7
    for zero_based_row, row in enumerate(rows[start_row:], start=start_row):
        if name_col >= len(row):
            continue
        raw_name = normalize_name(row[name_col])
        if not raw_name:
            continue
        assessment = assess_name(raw_name)
        # With an explicit name header, surface suspicious non-empty cells in
        # the review table (unchecked) instead of silently discarding them.
        if not assessment.possible and not explicit_header:
            continue
        class_name = default_class
        if class_col >= 0 and class_col < len(row):
            class_name = normalize_text(row[class_col]) or default_class
        include = assessment.score >= (0.55 if explicit_header else 0.76)
        entries.append(
            ImportEntry(
                name=raw_name[:80],
                class_name=class_name[:80],
                source_sheet=sheet_name,
                source_row=zero_based_row + 1,
                assessment=assessment,
                include=include,
            )
        )
    return entries, len(rows), detection


def parse_roster(path: str | Path) -> ImportResult:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        rows = _read_csv(file_path)
        entries, count, detection = _parse_rows(rows, _default_class("", file_path.stem), "CSV")
        return ImportResult(entries, 1, count, [detection] if detection else [])
    if suffix not in {".xlsx", ".xlsm"}:
        raise ValueError("暂不支持该格式，请使用 .xlsx、.xlsm 或 .csv 文件")

    workbook = load_workbook(file_path, read_only=True, data_only=True)
    combined: list[ImportEntry] = []
    seen: set[tuple[str, str]] = set()
    row_count = 0
    detections: list[str] = []
    sheet_count = len(workbook.sheetnames)
    try:
        for sheet in workbook.worksheets:
            # Some university/export systems write a false worksheet
            # ``dimension`` such as A1 even though sheetData contains hundreds
            # of cells. Excel repairs/ignores it, while openpyxl read-only mode
            # trusts it and otherwise yields only A1. Re-scan the XML stream so
            # the importer sees the real used range.
            if hasattr(sheet, "reset_dimensions"):
                sheet.reset_dimensions()
            rows = [tuple(row) for row in sheet.iter_rows(values_only=True)]
            entries, count, detection = _parse_rows(rows, _default_class(sheet.title, file_path.stem), sheet.title)
            row_count += count
            if detection:
                detections.append(f"{sheet.title}：{detection}")
            for entry in entries:
                key = (entry.class_name.casefold(), entry.name.casefold())
                if key not in seen:
                    combined.append(entry)
                    seen.add(key)
    finally:
        workbook.close()
    return ImportResult(combined, sheet_count, row_count, detections)


def _read_csv(path: Path) -> list[tuple]:
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "gb18030", "utf-8"):
        try:
            with path.open("r", encoding=encoding, newline="") as handle:
                sample = handle.read(4096)
                handle.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
                except csv.Error:
                    dialect = csv.excel
                return [tuple(row) for row in csv.reader(handle, dialect)]
        except UnicodeDecodeError as exc:
            last_error = exc
    raise ValueError("无法识别 CSV 文件编码") from last_error
