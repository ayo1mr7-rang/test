"""ID 검사(catalog/tests/ids.py) 자체 시험 — 잡아야 할 어긋남은 잡고, 맞는 것은 통과시키는지 본다.

진짜 매핑 · 테스트 파일을 읽지 않는다. 메모리 위의 가짜 저장소(MemoryRepo)에 작은 매핑과 테스트 글을 만들어 검사에 먹인다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

HEADER = [
    "| 기능 ID | 기능 | 코드(파일:함수) | 테스트 | 검증 기준 번호 |",
    "|---|---|---|---|---|",
]
ROW_1 = (
    "| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | "
    "T-CATALOG-001-FUNC-001 → test_r1_only_active (판매 중 5개 + 중지 1개 → 5줄) | R1 |"
)
ROW_2_NO_TEST = "| F-CATALOG-002 | 아직 테스트가 없는 기능 | catalog/models.py:Product (공용) | | R2 |"
ROW_SMOKE = (
    "| F-COMMON-001 | 주요 화면이 열린다 | catalog/views.py:home | "
    "T-COMMON-001-FUNC-001 → test_pages_open (홈 주소 열기 → 200) | - |"
)
FEATURE_LINE = "    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001"
CASE_LINE = "    # 경우: 판매 중 5개 + 중지 1개 → 5줄"
SMOKE_FEATURE = "    # 기능: 주요 화면이 열린다 · F-COMMON-001 · T-COMMON-001-FUNC-001"
SMOKE_CASE = "    # 경우: 홈 주소 열기 → 200"

CODE = {
    "catalog/views.py": "def product_list(request):\n    pass\n\n\ndef home(request):\n    pass\n",
    "catalog/models.py": "class Product:\n    pass\n",
}
CONTRACTS = ["| R1 | 판매 중인 상품만 목록에 보인다 |\n| R2 | 다른 기능 |\n"]


def map_text(*rows, shared=("catalog/models.py",)):
    lines = ["## 공용 코드", ""] + [f"- `{path}` — 공용" for path in shared]
    lines += ["", "## 문제 1 — 시험", ""] + HEADER + list(rows)
    return "\n".join(lines) + "\n"


def test_source(feature=FEATURE_LINE, case=CASE_LINE, name="test_r1_only_active", extra=()):
    """테스트 파일 글. 줄을 목록으로 이어 붙여, 이 파일 자신이 가짜 테스트 함수를 품지 않게 한다."""
    lines = ["class T:"]
    for comment in (feature, case):
        if comment:
            lines.append(comment)
    lines += [f"    def {name}(self):", "        pass", ""]
    lines += list(extra)
    return "\n".join(lines) + "\n"


def run(rows, tests=None, problem=1, code=CODE, shared=("catalog/models.py",)):
    """모든 검사를 돌려 오류 글을 한 목록으로 돌려준다."""
    tests = {"catalog/tests/test_1_features.py": test_source()} if tests is None else tests
    repo = ids.MemoryRepo(map_text(*rows, shared=shared), tests, CONTRACTS, code)
    parsed, shared_files = ids.parse_map(repo.map_text())
    return (
        ids.check_format(parsed)
        + ids.check_duplicates(parsed)
        + ids.check_links(parsed, shared_files, repo)
        + ids.check_comments(parsed, problem, repo)
    )


class PassingCases(SimpleTestCase):
    def test_consistent_map_and_tests_pass(self):
        self.assertEqual(run([ROW_1]), [])

    def test_row_without_tests_is_skipped(self):
        # 테스트 칸이 빈 행은 테스트가 없어도(번호가 계약서에 있든 없든) 테스트 관련 검사를 건너뛴다
        self.assertEqual(run([ROW_1, ROW_2_NO_TEST]), [])

    def test_row_without_contract_number_uses_comment_without_number(self):
        tests = {
            "catalog/tests/test_1_features.py": test_source(),
            "catalog/tests/test_smoke.py": test_source(SMOKE_FEATURE, SMOKE_CASE, name="test_pages_open"),
        }
        self.assertEqual(run([ROW_1, ROW_SMOKE], tests), [])

    def test_other_problem_tests_are_not_required_in_this_problems_map(self):
        # 문제 2 파일의 테스트는 문제 1 검사에서 매핑에 없다고 따지지 않는다
        tests = {
            "catalog/tests/test_1_features.py": test_source(),
            "catalog/tests/test_2_features.py": test_source(extra=["    def test_p1_other(self):", "        pass"]),
        }
        self.assertEqual(run([ROW_1], tests), [])

    def test_checker_own_files_are_not_scanned_as_tests(self):
        tests = {
            "catalog/tests/test_1_features.py": test_source(),
            "catalog/tests/test_1_ids.py": "    def test_map_matches_test_comments(self):\n        pass\n",
        }
        self.assertEqual(run([ROW_1], tests), [])


class CatchingCases(SimpleTestCase):
    def assertCaught(self, errors, fragment):
        self.assertTrue(any(fragment in error for error in errors), f"「{fragment}」를 잡지 못했다 → {errors}")

    def test_wrong_test_id_in_comment(self):
        feature = FEATURE_LINE.replace("T-CATALOG-001-FUNC-001", "T-CATALOG-001-FUNC-002")
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(feature=feature)})
        self.assertCaught(errors, "주석의 ID")

    def test_wrong_feature_id_in_comment(self):
        feature = FEATURE_LINE.replace("F-CATALOG-001", "F-CATALOG-009")
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(feature=feature)})
        self.assertCaught(errors, "주석의 ID")

    def test_feature_name_differs(self):
        feature = FEATURE_LINE.replace("판매 중인 상품만 목록에 보인다", "판매 중인 상품이 보인다")
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(feature=feature)})
        self.assertCaught(errors, "기능 이름")

    def test_contract_number_differs(self):
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(feature=FEATURE_LINE.replace("(R1)", "(R2)"))})
        self.assertCaught(errors, "검증 기준 번호")

    def test_case_line_missing(self):
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(case=None)})
        self.assertCaught(errors, "바로 위 두 줄")

    def test_case_line_without_arrow(self):
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(case="    # 경우: 판매 중 5개")})
        self.assertCaught(errors, "→ 가 없다")

    def test_case_line_differs_from_mapping(self):
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(case="    # 경우: 판매 중 3개 → 3줄")})
        self.assertCaught(errors, "매핑 괄호와 다르다")

    def test_mapping_without_case_parenthesis(self):
        row = ROW_1.replace(" (판매 중 5개 + 중지 1개 → 5줄)", "")
        self.assertCaught(run([row]), "괄호가 없다")

    def test_old_single_line_comment_is_caught(self):
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(feature="    # 판매 중인 상품만 목록에 보인다", case=None)})
        self.assertCaught(errors, "바로 위 두 줄")

    def test_test_function_missing_from_files(self):
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(name="test_r1_renamed")})
        self.assertCaught(errors, "테스트 파일에 없다")

    def test_test_in_problem_file_not_in_map(self):
        extra = [FEATURE_LINE, CASE_LINE, "    def test_r1_extra(self):", "        pass"]
        errors = run([ROW_1], {"catalog/tests/test_1_features.py": test_source(extra=extra)})
        self.assertCaught(errors, "매핑(문제 1 절)에 없다")

    def test_test_name_does_not_start_with_contract_number(self):
        row = ROW_1.replace("test_r1_only_active", "test_x_only_active")
        errors = run([row], {"catalog/tests/test_1_features.py": test_source(name="test_x_only_active")})
        self.assertCaught(errors, "번호(R1)로 시작하지 않는다")

    def test_contract_number_missing_in_contract(self):
        row = ROW_1.replace("| R1 |", "| R9 |")
        self.assertCaught(run([row]), "표에 없다")

    def test_duplicate_feature_id(self):
        self.assertCaught(run([ROW_1, ROW_2_NO_TEST.replace("F-CATALOG-002", "F-CATALOG-001")]), "겹친다")

    def test_duplicate_test_id(self):
        second = ROW_1.replace("F-CATALOG-001", "F-CATALOG-002").replace("test_r1_only_active", "test_r2_other")
        self.assertCaught(run([ROW_1, second]), "겹친다")

    def test_bad_feature_id_format(self):
        self.assertCaught(run([ROW_1.replace("F-CATALOG-001", "F-FOO-1")]), "기능 ID 형식")

    def test_bad_test_id_format(self):
        self.assertCaught(run([ROW_1.replace("T-CATALOG-001-FUNC-001", "T-CATALOG-1-FUNC")]), "테스트 ID 형식")

    def test_test_id_prefix_differs_from_feature_id(self):
        self.assertCaught(run([ROW_1.replace("T-CATALOG-001-FUNC-001", "T-CATALOG-002-FUNC-001")]), "앞부분이 기능 ID와 다르다")

    def test_shared_tag_missing(self):
        row = ROW_2_NO_TEST.replace(" (공용)", "")
        self.assertCaught(run([ROW_1, row]), "「공용」이 붙지 않았다")

    def test_shared_tag_on_non_shared_file(self):
        row = ROW_1.replace("catalog/views.py:product_list", "catalog/views.py:product_list (공용)")
        self.assertCaught(run([row]), "공용 코드가 아닌데")

    def test_code_file_or_function_missing(self):
        self.assertCaught(run([ROW_1.replace("catalog/views.py", "catalog/nowhere.py")]), "파일이 없다")
        self.assertCaught(run([ROW_1.replace("product_list", "no_such_view")]), "함수(클래스)가 없다")
