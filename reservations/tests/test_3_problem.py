"""문제 3 픽업 예약 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

맞다고 보는 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면의 결과(월요일 예약 완료 · 한도를 넘긴 예약 완료)는 알려진 버그라 정답이 아니다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 상품 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
DONE = re.compile(r"^예약 완료: 확인 번호 P\d{5}$")
MSG_CLOSED_MONDAY = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_LIMIT_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class ProblemTests(TestCase):
    def setUp(self):
        # Given(공통): 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.cake = make_category("빵", "bread", 1)

    def make_walnut(self, slug, limit=None):
        """호두 깜빠뉴 하나. limit을 주면 본점 하루 한도를 그 값으로 둔다."""
        product = make_product("호두 깜빠뉴", self.cake, slug=slug)
        if limit is not None:
            DailyCapacity.objects.create(store=self.store, product=product, daily_limit=limit)
        return product

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    # 경우: 12-07(월) 11:00, 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」 · 저장 0건 / 12-06(일) 11:00, 2개 → 예약 완료
    def test_c1_closed_weekday_rejected_and_other_day_accepted(self):
        # Given
        self.make_walnut("walnut")
        cases = [("2026-12-07", False), ("2026-12-06", True)]
        for pickup_date, accepted in cases:
            with self.subTest(픽업날짜=pickup_date):
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut", 2, pickup_date, "11:00")
                # Then
                if accepted:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved_counts(), {"reservations": before["reservations"] + 1, "notifications": before["notifications"] + 1})
                else:
                    self.assertEqual(result["message"], MSG_CLOSED_MONDAY)
                    self.assertEqual(saved_counts(), before)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    # 경우: 한도 12개, 12-02 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 · 12:00에 2개 → 예약 완료 · 12-03 11:00에 10개가 있을 때 12-02 12:00에 10개 → 예약 완료
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        # Given(행마다 다른 상품으로 잡아 서로 섞이지 않게 한다)
        cases = [
            ("c2-over", "2026-12-02", 3, False),
            ("c2-exact", "2026-12-02", 2, True),
            ("c2-other-day", "2026-12-03", 10, True),
        ]
        for slug, existing_date, quantity, accepted in cases:
            with self.subTest(상품=slug, 수량=quantity):
                self.make_walnut(slug, limit=12)
                with frozen_now(NOW):
                    existing = reserve(self.client, self.store, slug, 10, existing_date, "11:00")
                self.assertRegex(existing["message"], DONE)
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, slug, quantity, "2026-12-02", "12:00")
                # Then
                if accepted:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved_counts(), {"reservations": before["reservations"] + 1, "notifications": before["notifications"] + 1})
                else:
                    self.assertEqual(result["message"], MSG_LIMIT_2)
                    self.assertEqual(saved_counts(), before)
