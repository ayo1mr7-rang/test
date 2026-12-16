"""문제 2 골드 회원 금액 — 지킬 기능 회귀 테스트(고치기 전후 모두 통과).

맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
장바구니 단가가 정답과 다르게 나오는 알려진 버그(C1)는 이 파일에서 확인하지 않는다(test_2_problem.py가 맡는다).
테스트 이름의 번호는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _text, screen_prices, set_tier


class FeatureTests(TestCase):
    def product(self, price, slug):
        return make_product(f"상품 {slug}", make_category(slug=f"cat-{slug}"), price=price, slug=slug)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    # 경우: 정가 4,350원 상품을 일반 등급으로 → 4,350원 · 같은 상품을 골드 등급으로 → 3,910원 · 일반 등급, 정가 2,995원 상품 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        # Given
        walnut = self.product(4350, "walnut")
        bread = self.product(2995, "bread")
        # When
        basic = screen_prices(self.client, walnut.slug, quantity=1, tier="basic")
        # Then
        with self.subTest(case="일반 등급 4,350원"):
            for screen in ("list", "detail", "cart_unit", "order_unit"):
                self.assertEqual(basic[screen], "4,350원", f"일반 등급 정가 4,350원 → {screen} 화면 {basic[screen]}(4,350원이어야 함)")
        # When
        gold = screen_prices(self.client, walnut.slug, quantity=1, tier="gold")
        # Then (장바구니 단가는 알려진 버그라 C1이 맡는다)
        with self.subTest(case="같은 상품 골드 등급"):
            for screen in ("list", "detail", "order_unit"):
                self.assertEqual(gold[screen], "3,910원", f"골드 4,350 × 90 ÷ 100 = 3,915 → 3,910원, {screen} 화면 {gold[screen]}")
        # When
        three = screen_prices(self.client, bread.slug, quantity=3, tier="basic")
        # Then
        with self.subTest(case="일반 등급 2,995원 3개"):
            expected = {"cart_unit": "2,995원", "cart_line": "8,985원", "cart_total": "8,985원", "order_total": "8,985원", "banner": ""}
            for screen, value in expected.items():
                self.assertEqual(three[screen], value, f"일반 등급 2,995원 3개 → {screen} {three[screen]!r}({value!r}이어야 함)")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    # 경우: 정가 4,350원(버릴 끝자리가 있다) → 3,910원 · 정가 5,000원(버릴 끝자리가 없다) → 4,500원
    def test_p2_gold_price_floors_to_ten_won(self):
        # (정가, 규칙으로 계산한 금액, 장바구니 단가도 확인하나) — 4,350원 장바구니 단가는 알려진 버그(C1)라 뺀다
        for price, expected, check_cart in [(4350, "3,910원", False), (5000, "4,500원", True)]:
            with self.subTest(정가=price):
                # Given
                product = self.product(price, f"p{price}")
                # When
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
                # Then
                screens = ["list", "detail", "order_unit"] + (["cart_unit"] if check_cart else [])
                for screen in screens:
                    self.assertEqual(seen[screen], expected, f"골드 정가 {price:,}원 → {screen} 화면 {seen[screen]}({expected}이어야 함)")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    # 경우: 골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원 · 골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원
    def test_p3_line_amount_and_total(self):
        # Given
        walnut = self.product(4350, "walnut")
        plain = self.product(5000, "plain")
        # When
        one_line = screen_prices(self.client, walnut.slug, quantity=2, tier="gold")
        # Then
        with self.subTest(case="3,910원 2개"):
            self.assertEqual(one_line["order_total"], "7,820원", f"골드 3,910 × 2 = 7,820원, 주문 금액 {one_line['order_total']}")
        # When
        set_tier(self.client, "gold")
        self.client.post("/cart/clear/")
        self.client.post(f"/cart/add/{walnut.slug}/", {"quantity": 2})
        self.client.post(f"/cart/add/{plain.slug}/", {"quantity": 1})
        order_page = self.client.post("/order/", follow=True).content.decode("utf-8")
        # Then
        with self.subTest(case="3,910원 2개 + 4,500원 1개"):
            total = _text(order_page, "order-total")
            self.assertEqual(total, "12,320원", f"골드 3,910 × 2 + 4,500 × 1 = 12,320원, 주문 금액 {total}")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    # 경우: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」
    def test_p4_banner_shows_applied_rate(self):
        # Given
        product = self.product(4350, "walnut")
        # When
        seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
        # Then
        with self.subTest(할인율=10):
            self.assertEqual(seen["banner"], "골드 회원 10% 할인", f"할인율 10% → 배너 {seen['banner']!r}")
