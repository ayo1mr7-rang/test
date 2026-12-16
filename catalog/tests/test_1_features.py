"""문제 1 상품 목록 — 지킬 기능 회귀 테스트(고치기 전후 모두 통과).

맞다고 보는 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다(c1 · c2는 체크리스트에 없던 새 기능).
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)
ROW_COUNT = re.compile(r'id="row-count">\s*(\d+)개')


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    html = client.get(f"/products/{slug}/").content.decode("utf-8")
    found = DETAIL_RATING.search(html)
    return " ".join(found.group(1).split()) if found else None


def row_count(client, url="/products/"):
    found = ROW_COUNT.search(client.get(url).content.decode("utf-8"))
    return int(found.group(1)) if found else None


class FeatureTests(TestCase):
    def one_row(self, product):
        """목록에서 이 상품의 한 줄(화면에 보이는 글자)."""
        return by_name(list_rows(self.client))[product.name]

    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    # 경우: 판매 중 5개 + 판매 중지 1개 → 5줄만 보이고 판매 중지 상품은 없다
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", 1)
        active = [f"판매 상품 {i}" for i in range(1, 6)]
        for name in active:
            make_product(name, cake)
        make_product("중지 상품", cake, is_active=False)
        shown = names(list_rows(self.client))
        self.assertCountEqual(
            shown, active, f"판매 중 5개 + 판매 중지 1개 → 목록 {len(shown)}줄(5줄이어야 함), 보이는 상품 {shown}"
        )

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    # 경우: 식빵(2) 우유 식빵을 먼저, 케이크(1) 호두 롤 → 녹차 롤 순으로 등록 → 녹차 롤, 호두 롤, 우유 식빵
    def test_r2_category_order_then_name_order(self):
        bread = make_category("식빵", "bread", 2)  # 먼저 만들어도 표시 순서는 2번째
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)  # 등록은 녹차 롤보다 먼저, 가나다순은 뒤
        make_product("녹차 롤", cake)
        expected = ["녹차 롤", "호두 롤", "우유 식빵"]
        shown = names(list_rows(self.client))
        self.assertEqual(shown, expected, f"종류 순서(케이크 1 · 식빵 2) 후 이름순이어야 함 → 실제 {shown}")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-001
    # 경우: 재료 3개 호두, 밀가루, 버터 → 「밀가루, 버터, 호두」
    def test_r3_three_ingredients_all_shown_without_remainder(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("호두 롤", cake, ingredients=["호두", "밀가루", "버터"])
        self.assertEqual(self.one_row(product)["ingredients"], "밀가루, 버터, 호두", "재료 3개 → 3개 모두, 가나다순, 「외 N개」 없음")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-002
    # 경우: 재료 4개 호두, 버터, 밀가루, 설탕 → 「밀가루, 버터, 설탕 외 1개」
    def test_r3_four_ingredients_show_three_and_remainder(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("호두 롤", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        self.assertEqual(self.one_row(product)["ingredients"], "밀가루, 버터, 설탕 외 1개", "재료 4개 → 3개 + 「외 1개」")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-003
    # 경우: 이름순과 다르게 넣은 재료 5개 호두, 버터, 밀가루, 설탕, 달걀 → 「달걀, 밀가루, 버터 외 2개」
    def test_r3_five_ingredients_added_unsorted_show_sorted(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("호두 롤", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        self.assertEqual(
            self.one_row(product)["ingredients"], "달걀, 밀가루, 버터 외 2개", "이름순과 다르게 넣은 재료 5개 → 가나다순 3개 + 「외 2개」"
        )

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 영업 본점 3 + 강남점 4 + 휴업 수원점 10, 리뷰 3개 함께 → 「7개」 · 휴업 매장에만 재고 5 → 「품절」
    def test_r4_closed_store_stock_is_not_counted(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        # 리뷰도 함께 넣어, 재고와 리뷰를 한꺼번에 합칠 때 합계가 부풀려지는 실수를 잡는다
        counted = make_product(
            "영업 재고 롤", cake, stocks=[(main, 3), (gangnam, 4), (closed, 10)], reviews=[4, 5, (1, True)]
        )
        only_closed = make_product("휴업 재고 롤", cake, stocks=[(closed, 5)])
        self.assertEqual(self.one_row(counted)["stock"], "7개", "영업 매장 3개 · 4개 + 휴업 매장 10개 → 7개")
        self.assertEqual(self.one_row(only_closed)["stock"], "품절", "휴업 매장에만 재고 5개 → 품절")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-002
    # 경우: 영업 매장 재고 0개 → 「품절」 · 재고 기록 없음 → 「품절」 · 영업 매장 재고 1개 → 「1개」
    def test_r4_zero_is_sold_out_and_one_is_shown(self):
        cake = make_category("케이크", "cake", 1)
        main = make_store("본점")
        zero = make_product("재고 0 롤", cake, stocks=[(main, 0)])
        none = make_product("재고 행 없는 롤", cake)
        one = make_product("재고 1 롤", cake, stocks=[(main, 1)])
        self.assertEqual(self.one_row(zero)["stock"], "품절", "영업 매장 재고 0개 → 품절")
        self.assertEqual(self.one_row(none)["stock"], "품절", "재고 기록이 없음 → 품절")
        self.assertEqual(self.one_row(one)["stock"], "1개", "영업 매장 재고 1개 → 1개")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-001
    # 경우: 보이는 리뷰 4 · 4 · 5 · 4점 + 숨김 1점, 재고 2곳 함께 → 「4.3 (4)」
    def test_r5_average_excludes_hidden_and_rounds_half_up(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        # 재고 행도 함께 넣어, 리뷰 수가 재고 수만큼 부풀려지는 실수를 잡는다
        product = make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(self.one_row(product)["rating"], "4.3 (4)", "보이는 리뷰 4 · 4 · 5 · 4점 + 숨김 1점 → 평균 4.25 → 4.3 (4)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-002
    # 경우: 5점 6개 + 4점 19개 → 「4.2 (25)」
    def test_r5_rounds_down_when_second_decimal_is_below_five(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("호두 롤", cake, reviews=[5] * 6 + [4] * 19)  # 합 106 ÷ 25 = 4.24
        self.assertEqual(self.one_row(product)["rating"], "4.2 (25)", "5점 6개 + 4점 19개 → 평균 4.24 → 4.2 (25)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-003
    # 경우: 리뷰 0개 → 「리뷰 없음」 · 숨김 5점 1개뿐 → 「리뷰 없음」
    def test_r5_no_visible_review_shows_no_review(self):
        cake = make_category("케이크", "cake", 1)
        empty = make_product("리뷰 없는 롤", cake)
        hidden_only = make_product("숨김만 있는 롤", cake, reviews=[(5, True)])
        self.assertEqual(self.one_row(empty)["rating"], "리뷰 없음", "리뷰 0개 → 리뷰 없음")
        self.assertEqual(self.one_row(hidden_only)["rating"], "리뷰 없음", "숨김 리뷰 1개뿐 → 리뷰 없음")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-004
    # 경우: 리뷰 1개 5점 → 「5.0 (1)」
    def test_r5_single_review(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("호두 롤", cake, reviews=[5])
        self.assertEqual(self.one_row(product)["rating"], "5.0 (1)", "리뷰 1개(5점) → 5.0 (1)")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다 (R6) · F-CATALOG-006 · T-CATALOG-006-FUNC-001
    # 경우: slug cake-001 상품 → 링크 /products/cake-001/, 그 주소를 열면 상품명이 보인다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("호두 롤", cake, slug="cake-001")
        row = self.one_row(product)
        self.assertEqual(row["href"], "/products/cake-001/", "slug가 cake-001이면 /products/cake-001/")
        response = self.client.get(row["href"])
        self.assertContains(response, "호두 롤")

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) · F-CATALOG-007 · T-CATALOG-007-FUNC-001
    # 경우: 본점 3 + 강남점 4, 리뷰 4 · 4 → 「7개」 「4.0 (2)」 · 본점 3→8, 5점 리뷰 추가 → 「12개」 「4.3 (3)」 · 4점 리뷰 둘 숨김 → 「5.0 (1)」
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4, 4])
        row = self.one_row(product)
        self.assertEqual((row["stock"], row["rating"]), ("7개", "4.0 (2)"), "처음: 재고 3 + 4 → 7개, 리뷰 4 · 4 → 4.0 (2)")

        Stock.objects.filter(product=product, store=main).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        row = self.one_row(product)
        self.assertEqual((row["stock"], row["rating"]), ("12개", "4.3 (3)"), "본점 재고 3 → 8, 리뷰 5점 추가 → 12개, 4.3 (3)")

        Review.objects.filter(product=product, rating=4).update(is_hidden=True)
        row = self.one_row(product)
        self.assertEqual(row["rating"], "5.0 (1)", "4점 리뷰 둘을 숨김 → 보이는 리뷰 5점 1개 → 5.0 (1)")

    # 기능: 상품 상세의 별점도 목록과 같게 보인다 (C1) · F-CATALOG-008 · T-CATALOG-008-FUNC-001
    # 경우: 4 · 4 · 5 · 4 + 숨김 1 / 리뷰 없음 / 5점 1개 / 숨김 5점 1개뿐 → 상세 · 목록 모두 「4.3 (4)」 / 「리뷰 없음」 / 「5.0 (1)」 / 「리뷰 없음」
    def test_c1_detail_rating_matches_list(self):
        cake = make_category("케이크", "cake", 1)
        main = make_store("본점")
        cases = {
            make_product("평균 롤", cake, stocks=[(main, 3)], reviews=[4, 4, 5, 4, (1, True)]): "4.3 (4)",
            make_product("없음 롤", cake): "리뷰 없음",
            make_product("한 개 롤", cake, reviews=[5]): "5.0 (1)",
            make_product("숨김만 롤", cake, reviews=[(5, True)]): "리뷰 없음",
        }
        rows = by_name(list_rows(self.client))
        for product, expected in cases.items():
            with self.subTest(product=product.name):
                self.assertEqual(detail_rating(self.client, product.slug), expected, f"{product.name} 상세 별점 → {expected}")
                self.assertEqual(rows[product.name]["rating"], expected, f"{product.name} 목록 별점 → {expected}")

    # 기능: 종류를 고르면 그 종류의 상품만 보이고, 위쪽 개수가 보이는 줄 수와 같다 (C2) · F-CATALOG-009 · T-CATALOG-009-FUNC-001
    # 경우: 케이크 판매 중 2개 + 케이크 판매 중지 1개 + 식빵 1개 → 케이크 녹차 롤, 호두 롤 · 위쪽 「2개」 / 식빵 우유 식빵 / 전체 「3개」
    def test_c2_category_filter_and_count(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        shown = names(list_rows(self.client, "/products/?category=cake"))
        self.assertEqual(shown, ["녹차 롤", "호두 롤"], "케이크를 고르면 판매 중인 케이크 2개만, 가나다순")
        self.assertEqual(row_count(self.client, "/products/?category=cake"), 2, "케이크 → 위쪽 개수 2개")
        self.assertEqual(names(list_rows(self.client, "/products/?category=bread")), ["우유 식빵"], "식빵 → 1개")
        self.assertEqual(row_count(self.client, "/products/"), 3, "전체 → 판매 중 3개(판매 중지 제외)")
