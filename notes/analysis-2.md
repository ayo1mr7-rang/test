# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

(담당 서브에이전트의 분석 메모를 메인 대화가 옮겨 적었다. 추천안 · 영향 범위 표는 `harness/CONTRACT-2.md`에 있다.)

사람이 본 것: 호두 깜빠뉴(정가 4,350원)가 상세에서는 3,910원, 장바구니 단가는 3,920원. 재현 기록(`harness/CONTRACT-2.md` 「재현」): 목록 3,910 · 상세 3,910 · 장바구니 3,920 / 7,840 · 주문 7,820 · 배너 「골드 회원 10% 할인」. 규칙 P2: 4,350×90÷100=3,915 → 10원 미만 버림 3,910원.

**원인**: 회원가 계산이 화면마다 따로 있고, 장바구니(`catalog/shop_views.py:70`)만 10원 단위를 버림이 아니라 반올림한다. 이 계산으로 3,910원(상세)과 3,920원(장바구니) 두 금액이 모두 나온다.

## 1. 코드를 따라간 경로

| 화면 | 주소 | 뷰 / 필터 | 템플릿 | 계산 |
|---|---|---|---|---|
| 목록 | `catalog/urls.py:9` `/products/` | `catalog/views.py:product_list` | `templates/catalog/product_list.html:22` | `catalog/templatetags/member.py:16-18`: `price*(100-rate)//100`, `-d%10`(버림), 설정 `settings.MEMBER_DISCOUNT_RATES[tier]` |
| 상세 | `urls.py:10` | `catalog/shop_views.py:14-28` product_detail | `product_detail.html:9` | `shop_views.py:17-19` 설정값, 버림 |
| 장바구니 | `urls.py:12` `/cart/` | `shop_views.py:59-75` cart_view | `cart.html:13,15` | `shop_views.py:70` `Decimal(price*0.9).quantize(Decimal("1E1"), ROUND_HALF_UP)`: 0.9 직접 적음, **반올림** |
| 주문 | `urls.py:15-16` | `shop_views.py:78-101` order_create / order_complete(104-106) | `order_complete.html:12,14,19` | `shop_views.py:92` `int(price*0.9)//10*10`: 0.9 직접 적음, 버림. 주문 때 OrderLine에 저장한 값을 화면이 읽는다 |
| 배너 | `base.html:57` include | (뷰 없음) | `templates/partials/header_extra.html:11` | 문구 「골드 회원 10% 할인」을 직접 적음(설정 안 읽음) |

회원 등급은 `catalog/context_processors.py:member`(7-13)가 세션에서 읽어 모든 화면에 넘긴다.

## 2. 계산식과 잰 값 대조 (원인 기준: 두 금액이 다 나와야 한다)

| 화면 | 코드에서 읽은 계산 (정가 4,350) | 계산 결과 | 재현 표에서 잰 값 | 맞나 |
|---|---|---|---|---|
| 목록 | 4350×90//100=3915 → 3915−5 | 3,910 | 3,910원 | 맞음 |
| 상세 | 같은 식 (`shop_views.py:17-19`) | 3,910 | 3,910원 | 맞음 |
| 장바구니 단가 | 4350×0.9=3915.0 (직접 실행해 `3915.0` 확인) → 10원 단위 HALF_UP | **3,920** | 3,920원 | 맞음 |
| 장바구니 합계 | 3,920×2 | 7,840 | 7,840원 | 맞음 |
| 주문 단가 | int(3915.0)//10*10 | 3,910 | (주문 금액 7,820 = 3,910×2) | 맞음 |
| 주문 금액 | 3,910×2 | 7,820 | 7,820원 | 맞음 |
| 배너 | 문구 상수 | 「골드 회원 10% 할인」 | 같음 | 맞음 |

화면 다섯 곳 모두 계산과 잰 값이 일치한다. 3,915처럼 끝자리가 5인 값에서만 반올림(3,920)과 버림(3,910)이 갈린다. 끝자리가 0~4면 두 방식이 같아 일부 상품에서는 안 드러난다(추측: 다른 정가는 확인하지 않았다).

버린 후보: 「주문만 틀림」(7,820은 규칙과 같다), 「목록 · 상세의 설정값 오류」(3,910은 규칙과 같다). 이 후보로는 3,920이 나오지 않는다.

## 3. 고칠 방법 두 가지 비교

| 항목 | 방법 A (추천): 기존 `member_price` 함수를 재사용 | 방법 B: 새 모듈 `catalog/pricing.py`에 계산을 모음 |
|---|---|---|
| 바꾸는 파일 | shop_views.py · templatetags/member.py(할인율 읽는 필터 추가, 기존 함수는 그대로) · header_extra.html (3개) | pricing.py(신규) · shop_views.py · member.py · header_extra.html · context_processors.py(공용) (5개) |
| 효과 | 장바구니 · 주문 · 상세가 목록과 같은 한 함수로 계산, 배너가 설정값을 읽음 | 같음, 모듈 이름이 분명 |
| 화면 값 위험 | 현재 10%에서 3,910 / 7,820 그대로, 장바구니만 3,910 / 7,820으로 바뀜 | 같음 |
| 다른 화면에 미치는 영향 | 목록 칸이 쓰는 함수는 로직을 안 바꾼다. 헤더(모든 화면)는 문구만 바뀐다 | 공용 파일(context_processors)까지 건드려 전체 테스트 대상이 커진다 |
| 제약 | 제약 1 · 2 충족(숫자와 버림 규칙이 한 함수에만 남음). 제약 4 유지 | 같음 |

**추천 A.** 바꾸는 파일이 적고 이미 규칙대로(설정값 · 버림) 동작하는 함수를 쓰므로 화면 값이 그대로다. **한 파일만으로는 부족하다**: `shop_views.py`만 고치면 장바구니 금액은 맞아도 배너 「10%」(`header_extra.html:11`)가 남아 할인율 15%에서 G1 다섯 곳 중 배너가 안 따라간다.

고칠 때 주의점
- 10원 단위는 반드시 정수 연산으로 버린다(`0.9` 같은 실수 곱 금지: 15%면 4,350×0.85=3,697.5 같은 값에서 실수 오차가 생길 수 있다, 추측).
- 상세(`shop_views.py:17-19`)에도 같은 계산이 있으니 장바구니 · 주문과 함께 한 함수를 쓰게 한다(안 그러면 4벌 → 2벌이 남는다).
- 금액 형식(`won` 필터)과 화면 구성은 그대로(제약 4). `bakery/settings.py`의 실제 할인율은 안 바꾼다(제약 3).
- 배너 문구는 「골드 회원 {할인율}% 할인」 꼴을 그대로 유지한다(P4).
- `header_extra.html`은 모든 화면이 쓰므로 고친 뒤 `check.py all`까지 돌린다.

## 4. 범위와 영향받는 기능

검색: `MEMBER_DISCOUNT|0\.9|10%|member_price|tier` (앱 코드 `.py` · `.html`, harness · notes · docs · .claude 제외)

- 수정 파일: `catalog/shop_views.py`(`:17-19` · `:68-73` · `:91-96` 안의 계산) · `catalog/templatetags/member.py`(`:16` 설정 참조, 필터를 쓰는 곳은 `product_list.html:22` 하나) · `templates/partials/header_extra.html`(`:11` 문구)
- 건드리지 않을 파일: `bakery/settings.py`(`:69` 설정값은 운영팀 몫, 제약 3) · `catalog/views.py` · `catalog/models.py`(검색에 `member_price` 안 나옴) · `catalog/context_processors.py`(`:11`은 등급만 넘긴다) · `catalog/urls.py` · `templates/catalog/{cart,order_complete,product_detail,product_list}.html`(금액을 받아 `won`으로 찍기만 한다) · `templates/base.html`(`:57` include만) · 테스트 · harness · docs · seed
- 함께 영향받는 화면: 상품 목록 골드 회원가 칸 · 상품 상세 회원가 · 주문 완료 금액 · 모든 화면 머리글 배너(`header_extra.html`은 `base.html:57`이 모든 화면에 포함)
- 지킬 기능 후보: 일반 등급 정가(P1) · 골드 회원가 정가×(100−율)÷100 버림(P2) · 줄 금액 · 합계(P3) · 배너 할인율(P4). `notes/keep-2.md`에는 지금 F-PRICING-001(P1)만 있다. P2 · P3 · P4와 장바구니 기능(수량 합계 등)은 keep-2.md에 아직 없으니 테스트로 지키려면 체크리스트에 더해야 한다.

## 5. 할인율 15%로 바꾸려면 지금 코드로 몇 곳을 고쳐야 하나: **4곳**

| # | 위치 | 내용 | 종류 |
|---|---|---|---|
| 1 | `bakery/settings.py:69` | `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}` → gold 15 | 설정 (운영팀이 바꾸는 값, 제약 3) |
| 2 | `catalog/shop_views.py:70` | 장바구니 `product.price * 0.9` | 파이썬 하드코딩 |
| 3 | `catalog/shop_views.py:92` | 주문 `int(product.price * 0.9) // 10 * 10` | 파이썬 하드코딩 |
| 4 | `templates/partials/header_extra.html:11` | 문구 「골드 회원 10% 할인」 | 템플릿 문구 |

근거(검색어 → 결과): `MEMBER_DISCOUNT` → settings.py:69 · shop_views.py:17 · member.py:16 (읽는 곳 2는 설정을 따라가므로 안 고쳐도 된다). `0\.9` → shop_views.py:70, 92. `10%` → header_extra.html:11 (그 밖에 `shop_views.py:69` · `:92`의 주석에도 「10%」가 있으나 동작하지 않는 설명이라 센 곳에서 제외; 하네스의 하드코딩 3곳이 이 주석을 세는지는 확인하지 못함, 추측). 하네스 부수 측정 「설정 참조 2곳 · 하드코딩 3곳」과 맞는다(참조 2 = shop_views:17, member.py:16 / 하드코딩 3 = :70, :92, header:11). 지금 15%로 바꾸면 설정만 고친 경우 목록 · 상세만 따라가고 장바구니 · 주문 · 배너는 안 따라가 3곳을 더 고쳐야 한다. 고친 뒤 목표는 설정 1곳만 바꾸면 되는 상태(G1 5/5, G2 참조 1곳 · 하드코딩 0곳)다. 참고: 설정 참조가 2곳(`shop_views.py:17`, `member.py:16`)이라 G2 「설정 참조 1곳」을 맞추려면 방법 A에서 상세도 `member_price`를 쓰게 해 참조를 member.py 한 곳으로 모아야 한다.

## 6. 주의점(요약)

정수 연산으로 버림, 상세 · 장바구니 · 주문이 한 함수 사용, 형식 · 화면 구성 유지, 설정값 안 바꿈, 끝에 `check.py all`.
