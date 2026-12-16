"""문제 1 — ID 검사: notes/FEATURE_MAP.md의 ID · 연결과 문제 1 테스트(test_1_*.py · test_smoke.py)의 위 두 줄 주석이 어긋나지 않는지 본다.

로직은 catalog/tests/ids.py. 문제 2 · 3과 똑같은 검사를 한다.
"""

from django.test import SimpleTestCase

from catalog.tests.ids import IdChecks


class IdTests(IdChecks, SimpleTestCase):
    PROBLEM = 1
