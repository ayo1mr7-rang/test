# 기능 · 코드 · 테스트 매핑

파일을 고쳤을 때 **영향 범위의 테스트만 골라 돌리기 위한** 표다. 한 행 = 기능 하나. 기능 → 그 기능이 실행하는 코드 → 그 기능을 지키는 테스트를 한 줄로 잇는다.

- 쓰는 규칙: CLAUDE.md 「공통 규칙」의 「선별 규칙」 · 「매핑 유지 규칙」, ID 형식과 주석 꼴은 「이름 규칙」의 「ID 규칙」.
- 두 담당이 함께 쓰는 파일이라 담당은 직접 쓰지 않는다. 담당의 보고를 받아 메인 대화가 한 번에 적는다.
- 열: 기능 ID | 기능(검증 기준 표의 말 그대로) | 코드(`파일:함수`, 템플릿은 파일만) | 테스트 | 검증 기준 번호(없으면 `-`)
- 코드 칸에서 「공용」이 붙은 파일은 아래 「공용 코드」에 있는 파일이다. 줄이 여럿이면 `<br>`로 나눈다.
- **테스트 칸의 꼴(문제 1 · 2 · 3 모두 같다)**: 테스트마다 한 줄, `테스트 ID → 테스트 이름 (경우 → 정답)`. 줄은 `<br>`로 나눈다.
  - 「경우 → 정답」은 그 테스트의 위 주석 `# 경우: …` 줄과 글자가 같다. 체크리스트(`notes/keep-N.md`)의 정답 데이터셋과 테스트 본문에서 옮기고 새로 짓지 않는다.
  - 테스트 위 주석 두 줄: `# 기능: 기능 이름 (번호) · F-… · T-…` / `# 경우: 입력 → 정답`. 기능 이름 · 번호 · ID는 이 표와 같아야 한다.
- 테스트 칸이 비어 있으면 아직 테스트를 만들기 전인 기능이다(ID 검사 테스트가 건너뛴다).
- 이 파일을 읽는 검사: `catalog/tests/test_1_ids.py` · `test_2_ids.py` · `reservations/tests/test_3_ids.py`(공통 로직 `catalog/tests/ids.py`, 그 검사의 자체 시험 `catalog/tests/test_ids_selftest.py`). 표 모양과 아래 「공용 코드」 절 모양을 바꾸면 이 검사도 함께 고친다.

## 공용 코드

모든 화면이 실행하는 코드다. 이 파일이 바뀌면 매핑에서 골라 돌리지 않고 테스트를 전부 돌린다.

- `bakery/settings.py` — 설정(모든 요청)
- `bakery/urls.py` — 주소 연결(모든 요청)
- `bakery/diagnostics.py` — 모든 요청이 지나는 미들웨어
- `catalog/models.py` — 상품 · 재고 · 리뷰 · 주문 모델(모든 화면이 읽는다)
- `catalog/context_processors.py` — 모든 화면에 회원 등급 · 장바구니 개수를 넘긴다
- `templates/base.html` — 모든 화면의 바탕 템플릿
- `templates/partials/nav_extra.html` — 모든 화면의 머리글 메뉴
- `templates/partials/header_extra.html` — 모든 화면의 머리글 배너

## 문제 1 — 상품 목록

| 기능 ID | 기능 | 코드(파일:함수) | 테스트 | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed (판매 중 5개 + 판매 중지 1개 → 5줄만 보이고 판매 중지 상품은 없다) | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order (식빵(2) 우유 식빵을 먼저, 케이크(1) 호두 롤 → 녹차 롤 순으로 등록 → 녹차 롤, 호두 롤, 우유 식빵) | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names (공용)<br>templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_all_shown_without_remainder (재료 3개 호두, 밀가루, 버터 → 「밀가루, 버터, 호두」)<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_show_three_and_remainder (재료 4개 호두, 버터, 밀가루, 설탕 → 「밀가루, 버터, 설탕 외 1개」)<br>T-CATALOG-003-FUNC-003 → test_r3_five_ingredients_added_unsorted_show_sorted (이름순과 다르게 넣은 재료 5개 호두, 버터, 밀가루, 설탕, 달걀 → 「달걀, 밀가루, 버터 외 2개」) | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total (공용)<br>templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → test_r4_closed_store_stock_is_not_counted (영업 본점 3 + 강남점 4 + 휴업 수원점 10, 리뷰 3개 함께 → 「7개」 · 휴업 매장에만 재고 5 → 「품절」)<br>T-CATALOG-004-FUNC-002 → test_r4_zero_is_sold_out_and_one_is_shown (영업 매장 재고 0개 → 「품절」 · 재고 기록 없음 → 「품절」 · 영업 매장 재고 1개 → 「1개」) | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary (공용)<br>templates/catalog/product_list.html | T-CATALOG-005-FUNC-001 → test_r5_average_excludes_hidden_and_rounds_half_up (보이는 리뷰 4 · 4 · 5 · 4점 + 숨김 1점, 재고 2곳 함께 → 「4.3 (4)」)<br>T-CATALOG-005-FUNC-002 → test_r5_rounds_down_when_second_decimal_is_below_five (5점 6개 + 4점 19개 → 「4.2 (25)」)<br>T-CATALOG-005-FUNC-003 → test_r5_no_visible_review_shows_no_review (리뷰 0개 → 「리뷰 없음」 · 숨김 5점 1개뿐 → 「리뷰 없음」)<br>T-CATALOG-005-FUNC-004 → test_r5_single_review (리뷰 1개 5점 → 「5.0 (1)」) | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html<br>catalog/urls.py | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail (slug cake-001 상품 → 링크 /products/cake-001/, 그 주소를 열면 상품명이 보인다) | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request (본점 3 + 강남점 4, 리뷰 4 · 4 → 「7개」 「4.0 (2)」 · 본점 3→8, 5점 리뷰 추가 → 「12개」 「4.3 (3)」 · 4점 리뷰 둘 숨김 → 「5.0 (1)」) | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | catalog/models.py:Product.rating_summary (공용)<br>catalog/shop_views.py:product_detail<br>templates/catalog/product_detail.html | T-CATALOG-008-FUNC-001 → test_c1_detail_rating_matches_list (4 · 4 · 5 · 4 + 숨김 1 / 리뷰 없음 / 5점 1개 / 숨김 5점 1개뿐 → 상세 · 목록 모두 「4.3 (4)」 / 「리뷰 없음」 / 「5.0 (1)」 / 「리뷰 없음」) | C1 |
| F-CATALOG-009 | 종류를 고르면 그 종류의 상품만 보이고, 위쪽 개수가 보이는 줄 수와 같다 | catalog/views.py:product_list<br>catalog/views.py:category_nav<br>templates/catalog/product_list.html | T-CATALOG-009-FUNC-001 → test_c2_category_filter_and_count (케이크 판매 중 2개 + 케이크 판매 중지 1개 + 식빵 1개 → 케이크 녹차 롤, 호두 롤 · 위쪽 「2개」 / 식빵 우유 식빵 / 전체 「3개」) | C2 |
| F-CATALOG-010 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list<br>catalog/models.py:Product.ingredient_names (공용)<br>catalog/models.py:Product.stock_total (공용)<br>catalog/models.py:Product.rating_summary (공용) | T-CATALOG-010-REG-001 → test_g1_query_count_does_not_grow_with_products (상품 5개와 25개로 /products/ 열기 → 쿼리 수 증가 0개, 8개 이하) | G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 종류 선택 · 상품 상세 화면이 열린다 | catalog/views.py:home<br>catalog/views.py:product_list<br>catalog/shop_views.py:product_detail<br>templates/base.html (공용) | T-COMMON-001-FUNC-001 → test_pages_open (홈 · 상품 목록 · 종류 선택 · 상품 상세 주소 열기 → 모두 200(열림)) | - |

## 문제 2 — 골드 회원 금액

원인 분석(2단계)이 끝나 기능 · 코드를 채웠다. 테스트 칸은 3단계(기능 중심 테스트) 뒤에 채운다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트 | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/templatetags/member.py:member_price<br>catalog/context_processors.py:member (공용)<br>templates/catalog/product_list.html<br>templates/catalog/product_detail.html<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere (정가 4,350원 상품을 일반 등급으로 → 4,350원 · 같은 상품을 골드 등급으로 → 3,910원 · 일반 등급, 정가 2,995원 상품 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음) | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/templatetags/member.py:member_price<br>catalog/context_processors.py:member (공용)<br>templates/catalog/product_list.html<br>templates/catalog/product_detail.html<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_ten_won (정가 4,350원(버릴 끝자리가 있다) → 3,910원 · 정가 5,000원(버릴 끝자리가 없다) → 4,500원) | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_line_amount_and_total (골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원 · 골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원) | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html (공용)<br>catalog/templatetags/member.py:discount_rate<br>bakery/settings.py (공용) | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate (할인율 10%인 골드 등급 → 「골드 회원 10% 할인」) | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:cart_view<br>catalog/shop_views.py:product_detail<br>catalog/shop_views.py:order_create<br>templates/catalog/cart.html<br>templates/catalog/product_detail.html | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail (골드, 정가 4,350원 호두 깜빠뉴 2개 → 장바구니 단가 = 상세 회원가 3,910원, 장바구니 합계 = 주문 금액 7,820원) | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | bakery/settings.py (공용)<br>catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/templatetags/member.py:member_price<br>catalog/templatetags/member.py:discount_rate<br>templates/partials/header_extra.html (공용) | T-PRICING-006-REG-001 → test_g1_all_screens_follow_setting (할인율 15%인 골드 등급, 정가 4,350원 2개 → 목록 · 상세 · 장바구니 · 주문 단가 3,690원, 배너 「골드 회원 15% 할인」) | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | bakery/settings.py (공용)<br>catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/templatetags/member.py:member_price<br>catalog/templatetags/member.py:discount_rate<br>templates/partials/header_extra.html (공용) | T-PRICING-007-REG-001 → test_g2_rate_read_once_and_not_hardcoded (앱 코드를 훑는다 → 설정 참조 1곳 · 하드코딩 0곳) | G2 |

## 문제 3 — 픽업 예약

원인 분석(2단계)이 끝나 기능 · 코드를 채웠다. 테스트 칸은 3단계(기능 중심 테스트) 뒤에 채운다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트 | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new<br>templates/reservations/done.html | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saved_with_notification (수요일 11:00, 2개 → 「예약 완료」 · 예약 1건 · 알림 1건) | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30_minutes_before_close (수요일 19:30 → 예약 완료 · 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」 · 08:00 → 예약 완료 · 07:59 → 같은 안내로 거절) | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_after_now (지금이 14:00일 때 오늘 16:00 → 예약 완료 · 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」) | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days (오늘 12-01 기준 12-08(7일째) 11:00 → 예약 완료 · 12-09(8일째) 11:00 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」) | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten (수요일 11:00에 1개 → 예약 완료 · 10개 → 예약 완료 · 11개 → 「한 번에 1~10개까지 예약할 수 있습니다.」 · 0개 → 같은 안내로 거절) | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_shows_remaining (한도 12개, 수요일 11:00에 10개가 있을 때 같은 11:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 · 같은 11:00에 2개 → 예약 완료) | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_first_broken_rule_message_only (11개 + 12-09 → 수량 안내 · 12-09 19:45 → 날짜 안내 · 오늘 07:00 → 영업시간 안내 · 오늘 15:30에 3개(같은 15:30에 10개, 한도 12개) → 2시간 안내) | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_and_other_day_accepted (12-07(월) 11:00, 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」 · 저장 0건 / 12-06(일) 11:00, 2개 → 예약 완료) | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_all_times_of_the_day (한도 12개, 12-02 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 · 12:00에 2개 → 예약 완료 · 12-03 11:00에 10개가 있을 때 12-02 12:00에 10개 → 예약 완료) | C2 |
