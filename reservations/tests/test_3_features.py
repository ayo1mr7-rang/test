"""문제 3 픽업 예약 — 지킬 기능 회귀 테스트(고치기 전후 모두 통과).

맞다고 보는 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 상품 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각.
날짜는 화~토요일로 잡는다(월요일 · 일요일은 재현 테스트 C1이 맡는다).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
DONE = re.compile(r"^예약 완료: 확인 번호 P\d{5}$")
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_LIMIT_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class FeatureTests(TestCase):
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

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    # 경우: 수요일 11:00, 2개 → 「예약 완료」 · 예약 1건 · 알림 1건
    def test_ok_valid_reservation_saved_with_notification(self):
        # Given
        self.make_walnut("walnut")
        # When
        with frozen_now(NOW):
            result = reserve(self.client, self.store, "walnut", 2, "2026-12-02", "11:00")
        # Then
        self.assertRegex(result["message"], DONE)
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    # 경우: 수요일 19:30 → 예약 완료 · 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」 · 08:00 → 예약 완료 · 07:59 → 같은 안내로 거절
    def test_rp2_pickup_time_within_hours_until_30_minutes_before_close(self):
        # Given
        self.make_walnut("walnut")
        cases = [("19:30", True), ("19:31", False), ("08:00", True), ("07:59", False)]
        for pickup_time, accepted in cases:
            with self.subTest(픽업시각=pickup_time):
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut", 2, "2026-12-02", pickup_time)
                # Then
                if accepted:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved_counts(), {"reservations": before["reservations"] + 1, "notifications": before["notifications"] + 1})
                else:
                    self.assertEqual(result["message"], MSG_HOURS)
                    self.assertEqual(saved_counts(), before)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    # 경우: 지금이 14:00일 때 오늘 16:00 → 예약 완료 · 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」
    def test_rp3_pickup_from_two_hours_after_now(self):
        # Given
        self.make_walnut("walnut")
        cases = [("16:00", True), ("15:59", False)]
        for pickup_time, accepted in cases:
            with self.subTest(픽업시각=pickup_time):
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut", 2, "2026-12-01", pickup_time)
                # Then
                if accepted:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved_counts(), {"reservations": before["reservations"] + 1, "notifications": before["notifications"] + 1})
                else:
                    self.assertEqual(result["message"], MSG_LEAD)
                    self.assertEqual(saved_counts(), before)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    # 경우: 오늘 12-01 기준 12-08(7일째) 11:00 → 예약 완료 · 12-09(8일째) 11:00 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」
    def test_rp4_pickup_date_within_seven_days(self):
        # Given
        self.make_walnut("walnut")
        cases = [("2026-12-08", True), ("2026-12-09", False)]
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
                    self.assertEqual(result["message"], MSG_DAYS)
                    self.assertEqual(saved_counts(), before)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    # 경우: 수요일 11:00에 1개 → 예약 완료 · 10개 → 예약 완료 · 11개 → 「한 번에 1~10개까지 예약할 수 있습니다.」 · 0개 → 같은 안내로 거절
    def test_rp5_quantity_one_to_ten(self):
        # Given(행마다 다른 날짜로 잡아 하루 한도와 섞이지 않게 한다)
        self.make_walnut("walnut")
        cases = [(1, "2026-12-02", True), (10, "2026-12-03", True), (11, "2026-12-04", False), (0, "2026-12-05", False)]
        for quantity, pickup_date, accepted in cases:
            with self.subTest(수량=quantity):
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut", quantity, pickup_date, "11:00")
                # Then
                if accepted:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved_counts(), {"reservations": before["reservations"] + 1, "notifications": before["notifications"] + 1})
                else:
                    self.assertEqual(result["message"], MSG_QUANTITY)
                    self.assertEqual(saved_counts(), before)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    # 경우: 한도 12개, 수요일 11:00에 10개가 있을 때 같은 11:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 · 같은 11:00에 2개 → 예약 완료
    def test_rp6_same_time_over_daily_limit_shows_remaining(self):
        # Given
        self.make_walnut("walnut", limit=12)
        with frozen_now(NOW):
            first = reserve(self.client, self.store, "walnut", 10, "2026-12-02", "11:00")
        self.assertRegex(first["message"], DONE)
        cases = [(3, False), (2, True)]
        for quantity, accepted in cases:
            with self.subTest(수량=quantity):
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut", quantity, "2026-12-02", "11:00")
                # Then
                if accepted:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved_counts(), {"reservations": before["reservations"] + 1, "notifications": before["notifications"] + 1})
                else:
                    self.assertEqual(result["message"], MSG_LIMIT_2)
                    self.assertEqual(saved_counts(), before)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    # 경우: 11개 + 12-09 → 수량 안내 · 12-09 19:45 → 날짜 안내 · 오늘 07:00 → 영업시간 안내 · 오늘 15:30에 3개(같은 15:30에 10개, 한도 12개) → 2시간 안내
    def test_prio_first_broken_rule_message_only(self):
        # Given
        self.make_walnut("walnut", limit=12)
        with frozen_now("2026-12-01 10:00"):
            first = reserve(self.client, self.store, "walnut", 10, "2026-12-01", "15:30")
        self.assertRegex(first["message"], DONE)
        cases = [
            (11, "2026-12-09", "11:00", MSG_QUANTITY),
            (2, "2026-12-09", "19:45", MSG_DAYS),
            (2, "2026-12-01", "07:00", MSG_HOURS),
            (3, "2026-12-01", "15:30", MSG_LEAD),
        ]
        for quantity, pickup_date, pickup_time, expected in cases:
            with self.subTest(수량=quantity, 날짜=pickup_date, 시각=pickup_time):
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut", quantity, pickup_date, pickup_time)
                # Then
                self.assertEqual(result["message"], expected)
                self.assertEqual(saved_counts(), before)
