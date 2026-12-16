"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

테스트 이름의 번호는 harness/CONTRACT-1.md 「재현 테스트」 표의 번호다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products

QUERY_LIMIT = 8  # CONTRACT-1 G1: 목록을 한 번 열 때 쿼리 8개 이하


def open_list(client):
    """/products/를 한 번 열 때의 (쿼리 수, 보이는 줄 수)."""
    with CaptureQueriesContext(connection) as captured:
        response = client.get("/products/")
    assert response.status_code == 200
    return len(captured.captured_queries), response.content.count(b"data-product=")


class ProblemTests(TestCase):
    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-010 · T-CATALOG-010-REG-001
    # 경우: 상품 5개와 25개로 /products/ 열기 → 쿼리 수 증가 0개, 8개 이하
    def test_g1_query_count_does_not_grow_with_products(self):
        make_products(5)
        small_queries, small_rows = open_list(self.client)
        make_products(20)
        large_queries, large_rows = open_list(self.client)
        message = (
            f"상품 {small_rows}개 → 쿼리 {small_queries}개, "
            f"상품 {large_rows}개 → 쿼리 {large_queries}개({large_queries - small_queries}개 증가)"
        )
        self.assertEqual((small_rows, large_rows), (5, 25), "상품 수 준비가 어긋남: " + message)
        self.assertEqual(large_queries, small_queries, "쿼리 수가 상품 수에 따라 늘어난다: " + message)
        self.assertLessEqual(large_queries, QUERY_LIMIT, f"쿼리가 {QUERY_LIMIT}개를 넘는다: " + message)
