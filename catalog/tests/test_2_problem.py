"""문제 2 골드 회원 금액 — 문제 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

테스트 이름의 번호는 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class ProblemTests(TestCase):
    def walnut(self):
        return make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    # 경우: 골드, 정가 4,350원 호두 깜빠뉴 2개 → 장바구니 단가 = 상세 회원가 3,910원, 장바구니 합계 = 주문 금액 7,820원
    def test_c1_cart_unit_matches_detail(self):
        # Given
        self.walnut()
        # When
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then
        with self.subTest(case="단가"):
            self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} · 상세 회원가 {seen['detail']}(3,910원으로 같아야 함)")
        with self.subTest(case="합계"):
            self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} · 주문 금액 {seen['order_total']}(7,820원으로 같아야 함)")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    # 경우: 할인율 15%인 골드 등급, 정가 4,350원 2개 → 목록 · 상세 · 장바구니 · 주문 단가 3,690원, 배너 「골드 회원 15% 할인」
    def test_g1_all_screens_follow_setting(self):
        # Given
        self.walnut()
        # When
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then
        for screen, (follows, shown) in report.items():
            with self.subTest(화면=screen):
                self.assertTrue(follows, f"할인율 15% → {screen} 화면 {shown}(규칙대로 따라와야 함)")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    # 경우: 앱 코드를 훑는다 → 설정 참조 1곳 · 하드코딩 0곳
    def test_g2_rate_read_once_and_not_hardcoded(self):
        # Given (앱 코드 전체)
        # When
        found = source_report()
        # Then
        with self.subTest(case="설정 참조"):
            self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳(1곳이어야 함): {found['setting_reads']}")
        with self.subTest(case="하드코딩"):
            self.assertEqual(found["literals"], [], f"하드코딩 {len(found['literals'])}곳(0곳이어야 함): {found['literals']}")
