"""문제 2 — ID 검사: notes/FEATURE_MAP.md의 ID · 연결과 문제 2 테스트 주석이 어긋나지 않는지 본다.

로직은 catalog/tests/ids.py. 매핑 전체의 형식 · 중복 · 연결 검사와, 문제 2 테스트 파일의 주석 대조를 한다.
문제 2 테스트(test_2_features.py · test_2_problem.py)가 아직 없고 매핑 행이 비어 있으면 주석 대조는 건너뛴 것과 같다.
"""

from django.test import SimpleTestCase

from catalog.tests.ids import IdChecks


class IdTests(IdChecks, SimpleTestCase):
    PROBLEM = 2
