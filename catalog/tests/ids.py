"""ID 검사의 공통 로직 — notes/FEATURE_MAP.md(매핑)와 테스트 파일의 주석이 어긋나는 곳을 잡는다. 문제 1 · 2 · 3에 똑같이 적용한다.

쓰는 곳: catalog/tests/test_1_ids.py · test_2_ids.py · reservations/tests/test_3_ids.py (IdChecks 믹스인),
검사 자체의 시험: catalog/tests/test_ids_selftest.py (메모리 위의 가짜 저장소로 잡는 경우와 통과하는 경우를 시험한다).

테스트 바로 위 주석은 두 줄이다(함수 이름과 본문은 건드리지 않는다).
    # 기능: 기능 이름 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001     ← 검증 기준 번호가 없는 기능은 괄호를 뺀다
    # 경우: 입력 → 정답                                                  ← 매핑의 「테스트」 칸 괄호 안과 글자가 같다
매핑의 「테스트」 칸 한 줄은 `T-… → test_이름 (경우 → 정답)`이다.

검사하는 것
- 형식: 기능 ID `F-{DOMAIN}-{NNN}` · 테스트 ID `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}` · 「테스트」 칸 꼴
- 중복: 기능 ID · 테스트 ID · 같은 테스트 이름이 두 행에 있는 경우
- 연결: 테스트 ID 앞부분이 그 행의 기능 ID와 같은가 · 테스트 함수가 실제로 있는가 · 이름이 검증 기준 번호로 시작하는가
  · 검증 기준 번호가 harness/CONTRACT-*.md 표에 있는가 · 코드 칸의 파일(함수)이 실제로 있는가 · 「공용」 표시가 공용 코드 목록과 맞는가
- 주석: 함수 바로 위 두 줄의 기능 이름 · 검증 기준 번호 · F ID · T ID가 매핑과 같은가, 「경우」 줄이 있고 매핑 괄호와 같은가,
  그 문제의 테스트 파일에 매핑에 없는 테스트 함수가 없는가

테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 테스트와 관련된 검사를 건너뛴다.
이 모듈은 파일을 읽기만 한다.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_REL = "notes/FEATURE_MAP.md"

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
FEATURE_ID = re.compile(rf"^F-({'|'.join(DOMAINS)})-(\d{{3}})$")
TEST_ID = re.compile(rf"^T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})$")
TEST_ENTRY = re.compile(r"^(\S+)\s*→\s*(\w+)(?:\s*\((.*)\))?$")
FEATURE_COMMENT = re.compile(r"^# 기능: (?P<name>.+?)(?: \((?P<number>[^()]+)\))? · (?P<fid>F-\S+) · (?P<tid>T-\S+)$")
CASE_COMMENT = re.compile(r"^# 경우: (?P<case>.+)$")
SHARED_TAG = "(공용)"
EMPTY_CELLS = ("", "-", "—")
EXTRA_FILES = {1: ("test_smoke",)}  # test_1_*.py 말고 문제 1이 맡는 기존 테스트 파일
NOT_FEATURE_TESTS = ("_ids", "_selftest")  # 이 이름으로 끝나는 테스트 파일은 기능 테스트가 아니다(검사 자신)


# ---- 저장소 읽기: 디스크 또는 메모리(자체 시험용) ----

class DiskRepo:
    def map_text(self):
        return (ROOT / MAP_REL).read_text(encoding="utf-8")

    def test_files(self):
        return {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in sorted(ROOT.glob("*/tests/test_*.py"))}

    def contract_texts(self):
        return [p.read_text(encoding="utf-8") for p in (ROOT / "harness").glob("CONTRACT-*.md")]

    def code_text(self, rel):
        target = ROOT / rel
        return target.read_text(encoding="utf-8") if target.is_file() else None


class MemoryRepo:
    """자체 시험용 가짜 저장소. tests · code는 {상대 경로: 글}."""

    def __init__(self, map_text, tests, contracts=(), code=None):
        self._map, self._tests, self._contracts, self._code = map_text, dict(tests), list(contracts), dict(code or {})

    def map_text(self):
        return self._map

    def test_files(self):
        return dict(self._tests)

    def contract_texts(self):
        return list(self._contracts)

    def code_text(self, rel):
        return self._code.get(rel)


@dataclass
class Row:
    problem: int
    line: int
    feature_id: str
    feature: str
    code: list = field(default_factory=list)  # (원문, 파일, 함수 또는 None, 공용 표시 여부)
    tests: list = field(default_factory=list)  # (테스트 ID, 테스트 이름, 경우 또는 None)
    bad_entries: list = field(default_factory=list)
    numbers: list = field(default_factory=list)


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _split_items(cell):
    return [part.strip().strip("`") for part in re.split(r"<br\s*/?>", cell) if part.strip()]


def parse_map(text):
    """매핑 글을 읽어 (행 목록, 공용 코드 파일 목록)을 돌려준다."""
    rows, shared = [], []
    section, problem = None, None
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("## "):
            section = line[3:].strip()
            found = re.match(r"문제 (\d+)", section)
            problem = int(found.group(1)) if found else None
            continue
        if section == "공용 코드":
            found = re.match(r"- `([^`]+)`", line)
            if found:
                shared.append(found.group(1))
            continue
        if problem is None or not line.startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) != 5 or cells[0] == "기능 ID" or set(cells[0]) <= set("-: "):
            continue
        row = Row(problem=problem, line=number, feature_id=cells[0], feature=cells[1])
        for raw in _split_items(cells[2]):
            tagged = raw.endswith(SHARED_TAG)
            target = raw[: -len(SHARED_TAG)].strip() if tagged else raw
            file_part, _, func = target.partition(":")
            row.code.append((raw, file_part.strip(), func.strip() or None, tagged))
        if cells[3] not in EMPTY_CELLS:
            for entry in _split_items(cells[3]):
                found = TEST_ENTRY.match(entry)
                if found:
                    row.tests.append((found.group(1), found.group(2), (found.group(3) or "").strip() or None))
                else:
                    row.bad_entries.append(entry)
        if cells[4] not in EMPTY_CELLS:
            row.numbers = [n.strip() for n in cells[4].split(",") if n.strip()]
        rows.append(row)
    return rows, shared


def find_tests(repo):
    """테스트 이름 → [(파일, 줄 번호(0부터), 함수 바로 위에 이어진 # 주석 줄 목록)]. 검사 자신의 파일은 뺀다."""
    found = {}
    for path, text in repo.test_files().items():
        if Path(path).stem.endswith(NOT_FEATURE_TESTS):
            continue
        lines = text.splitlines()
        for index, line in enumerate(lines):
            match = re.match(r"\s*def (test_\w+)\(", line)
            if not match:
                continue
            block, cursor = [], index - 1
            while cursor >= 0 and lines[cursor].strip().startswith("#"):
                block.insert(0, lines[cursor].strip())
                cursor -= 1
            found.setdefault(match.group(1), []).append((path, index, block))
    return found


def contract_numbers(repo):
    """harness/CONTRACT-*.md 표의 첫 칸(번호)을 모은다."""
    numbers = set()
    for text in repo.contract_texts():
        for line in text.splitlines():
            if line.startswith("|"):
                numbers.add(_cells(line)[0])
    return numbers


def check_format(rows):
    errors = []
    for row in rows:
        where = f"FEATURE_MAP.md:{row.line}"
        if not FEATURE_ID.match(row.feature_id):
            errors.append(f"{where} 기능 ID 형식이 F-{{DOMAIN}}-{{NNN}}이 아니다: {row.feature_id!r}")
        for entry in row.bad_entries:
            errors.append(f"{where} 테스트 칸이 「테스트 ID → 이름 (경우 → 정답)」 꼴이 아니다: {entry!r}")
        for test_id, _name, _case in row.tests:
            if not TEST_ID.match(test_id):
                errors.append(f"{where} 테스트 ID 형식이 T-{{DOMAIN}}-{{NNN}}-{{TYPE}}-{{NNN}}이 아니다: {test_id!r}")
    return errors


def check_duplicates(rows):
    errors, features, tests, names = [], {}, {}, {}
    for row in rows:
        if row.feature_id in features:
            errors.append(f"기능 ID {row.feature_id}가 FEATURE_MAP.md:{features[row.feature_id]}와 :{row.line}에 겹친다")
        features.setdefault(row.feature_id, row.line)
        for test_id, name, _case in row.tests:
            if test_id in tests:
                errors.append(f"테스트 ID {test_id}가 FEATURE_MAP.md:{tests[test_id]}와 :{row.line}에 겹친다")
            tests.setdefault(test_id, row.line)
            if name in names and names[name] != row.feature_id:
                errors.append(f"테스트 {name}가 기능 {names[name]}와 {row.feature_id} 두 곳에 걸려 있다")
            names.setdefault(name, row.feature_id)
    return errors


def check_links(rows, shared, repo):
    """기능 ID ↔ 테스트 ID · 테스트 함수 · 검증 기준 번호 · 코드 칸이 서로 맞는가."""
    errors = []
    tests = find_tests(repo)
    known_numbers = contract_numbers(repo)
    shared_set = set(shared)
    for path in shared:
        if repo.code_text(path) is None:
            errors.append(f"「공용 코드」의 {path} 파일이 없다")
    for row in rows:
        where = f"{row.feature_id}(FEATURE_MAP.md:{row.line})"
        for _raw, file_part, func, tagged in row.code:
            text = repo.code_text(file_part)
            if text is None:
                errors.append(f"{where} 코드 칸의 {file_part} 파일이 없다")
                continue
            if func and not re.search(rf"\b(def|class)\s+{re.escape(func.split('.')[-1])}\b", text):
                errors.append(f"{where} 코드 칸의 {file_part}에 {func} 함수(클래스)가 없다")
            if (file_part in shared_set) != tagged:
                errors.append(
                    f"{where} {file_part}는 " + ("공용 코드가 아닌데 「공용」이 붙었다" if tagged else "공용 코드인데 「공용」이 붙지 않았다")
                )
        if not row.tests:
            continue  # 테스트 칸이 빈 행은 아래 검사를 건너뛴다
        for number in row.numbers:
            if number not in known_numbers:
                errors.append(f"{where} 검증 기준 번호 {number}가 harness/CONTRACT-*.md 표에 없다")
        for test_id, name, _case in row.tests:
            found = TEST_ID.match(test_id)
            if found and f"F-{found.group(1)}-{found.group(2)}" != row.feature_id:
                errors.append(f"{where} 테스트 ID {test_id}의 앞부분이 기능 ID와 다르다")
            if name not in tests:
                errors.append(f"{where} 테스트 {name}가 테스트 파일에 없다")
            if row.numbers and not any(name.startswith(f"test_{n.lower()}_") for n in row.numbers):
                errors.append(f"{where} 테스트 {name}의 이름이 검증 기준 번호({', '.join(row.numbers)})로 시작하지 않는다")
    return errors


def problem_test_files(repo, problem):
    """문제 {problem}이 맡는 테스트 파일(경로 → 글): test_{problem}_*.py와 EXTRA_FILES. 검사 자신의 파일은 뺀다."""
    chosen = {}
    for path, text in repo.test_files().items():
        stem = Path(path).stem
        if stem.endswith(NOT_FEATURE_TESTS):
            continue
        if stem.startswith(f"test_{problem}_") or stem in EXTRA_FILES.get(problem, ()):
            chosen[path] = text
    return chosen


def check_comments(rows, problem, repo):
    """문제 {problem}의 매핑 행과 테스트 위 두 줄 주석이 어긋나는 곳."""
    errors, mapped = [], set()
    tests = find_tests(repo)
    for row in (r for r in rows if r.problem == problem):
        for test_id, name, case in row.tests:
            mapped.add(name)
            where = f"{row.feature_id}·{test_id}"
            if case is None:
                errors.append(f"{where} 매핑의 「테스트」 칸에 (경우 → 정답) 괄호가 없다")
            for path, _index, block in tests.get(name, []):
                at = f"{where} {path}의 {name}"
                feature_line = block[-2] if len(block) >= 2 else None
                case_line = block[-1] if block else None
                if feature_line is None or not feature_line.startswith("# 기능:"):
                    errors.append(f"{at} 바로 위 두 줄이 「# 기능: …」 「# 경우: …」가 아니다")
                    continue
                head = FEATURE_COMMENT.match(feature_line)
                if not head:
                    errors.append(f"{at} 「# 기능:」 줄이 「# 기능: 이름 (번호) · F-… · T-…」 꼴이 아니다: {feature_line}")
                else:
                    if head.group("name") != row.feature:
                        errors.append(f"{at} 주석의 기능 이름({head.group('name')})이 매핑의 기능 이름({row.feature})과 다르다")
                    if (head.group("number") or "") != ", ".join(row.numbers):
                        errors.append(
                            f"{at} 주석의 검증 기준 번호({head.group('number') or '없음'})가 매핑({', '.join(row.numbers) or '없음'})과 다르다"
                        )
                    if (head.group("fid"), head.group("tid")) != (row.feature_id, test_id):
                        errors.append(f"{at} 주석의 ID({head.group('fid')} · {head.group('tid')})가 매핑과 다르다")
                shown = CASE_COMMENT.match(case_line or "")
                if not shown:
                    errors.append(f"{at} 「# 경우: 입력 → 정답」 줄이 없다")
                elif "→" not in shown.group("case"):
                    errors.append(f"{at} 「경우」 줄에 「입력 → 정답」의 → 가 없다: {case_line}")
                elif case is not None and shown.group("case").strip() != case:
                    errors.append(f"{at} 「경우」 줄이 매핑 괄호와 다르다: 주석 「{shown.group('case').strip()}」 · 매핑 「{case}」")
    for path, text in problem_test_files(repo, problem).items():
        for match in re.finditer(r"^\s*def (test_\w+)\(", text, re.M):
            if match.group(1) not in mapped:
                errors.append(f"{path}의 {match.group(1)}가 매핑(문제 {problem} 절)에 없다")
    return errors


class IdChecks:
    """test_N_ids.py가 이 믹스인과 TestCase를 함께 상속하고 PROBLEM을 정한다."""

    PROBLEM = None

    def setUp(self):
        self.repo = DiskRepo()
        self.rows, self.shared = parse_map(self.repo.map_text())

    def assertNoErrors(self, errors):
        self.assertEqual(errors, [], "\n" + "\n".join(errors))

    def test_map_has_rows_and_shared_code(self):
        self.assertTrue(self.rows, "FEATURE_MAP.md에서 읽은 기능 행이 없다(문제 1 행은 있어야 한다)")
        self.assertTrue(self.shared, "FEATURE_MAP.md 「공용 코드」 절에서 읽은 파일이 없다")

    def test_id_format(self):
        self.assertNoErrors(check_format(self.rows))

    def test_ids_are_unique(self):
        self.assertNoErrors(check_duplicates(self.rows))

    def test_map_links_match_code_and_tests(self):
        self.assertNoErrors(check_links(self.rows, self.shared, self.repo))

    def test_map_matches_test_comments(self):
        self.assertNoErrors(check_comments(self.rows, self.PROBLEM, self.repo))
