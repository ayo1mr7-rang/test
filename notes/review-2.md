# 문제 2 코드 리뷰 (review-diff · baseline-2 기준)

필수 수정: **없음**. 승인된 수정 파일 3개만 바뀌었고, 계산이 `member_price` 한 곳으로 모였으며, `check.py 2`의 회귀 · 재현이 모두 통과한다.

## 확인한 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일이 「수정 파일」 3개와 같은가 | 통과 | `git diff baseline-2 --stat`의 앱 파일은 `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` 셋뿐이다. 그 밖에 `notes/FEATURE_MAP.md`가 바뀌었다(문서). |
| 범위 | 테스트 · harness · docs · seed · `settings.py` · `diagnostics.py` · 제공 도구가 그대로인가 | 통과 | 위 diff 목록에 없다. `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`도 그대로다(제약 3). |
| 범위 | 요청하지 않은 커밋 · 태그가 있는가 | 통과 | `git log`의 마지막 커밋이 `eef5559`(베이스라인)이고, 새 태그는 없다. |
| 기능 | 장바구니 · 주문 · 상세 · 목록이 같은 `member_price`를 쓰는가 | 통과 | `shop_views.py`의 `product_detail` · `cart_view`(63행) · `order_create`(85행)가 모두 `member_price(product.price, tier)`를 부른다. |
| 기능 | P1~P4 회귀 | 통과 | `[회귀 테스트] 4개 중 4개 통과` |
| 기능 | 영향 범위 표의 기능에 테스트가 있는가 | 통과 | `[영향 범위] 바꿀 코드 5곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개` |
| 요청 | 골드 금액이 모든 화면에서 P1~P4대로 같다 | 통과 | `[재현 테스트] 3개 중 3개 통과`에 C1이 들어 있다. 반올림하던 장바구니가 버림 함수로 바뀌어 3,910원 / 7,820원이 된다. |
| 요청 | 설정만 바꾸면 다섯 화면이 따라간다 (G1) | 통과 | 배너가 `{{ member_tier|discount_rate }}`를 읽는다(`header_extra.html:12`). 그 값은 `member.py`의 `discount_rate`가 설정에서 읽는다. G1 통과. |
| 요청 | 화면 코드에 할인 숫자가 없고 설정 참조가 1곳이다 (G2) | 통과 | G2 통과. `0.9` · `10%`는 앱 코드에서 지워졌다(grep 확인). |
| 요청 | 금액 표시 형식과 화면 구성이 그대로인가 (제약 4) | 통과 | 템플릿 변경은 `{% load member %}`와 배너 숫자 치환뿐이다. 금액은 같은 정수 함수가 만든다. |
| 전체 | `check.py 2` | 통과 | `[회귀 테스트] 4개 중 4개 통과` · `[재현 테스트] 3개 중 3개 통과` · `[그 밖의 테스트] test_2_ids.py 5개 중 5개 통과` |
| 전체 | `check.py all` | 문제 2는 통과 | `문제 1 회귀 9/9 · 재현 1/1` · `문제 2 회귀 4/4 · 재현 3/3` · `문제 3 회귀 7/7 · 재현 0/2`. 문제 3 재현 실패는 아직 고치지 않은 문제다. |
| 전체 | 측정 기록 | 있음 | `harness/results/2/`에 `measure-before.json` · `measure-after.json` · `measure-repro.json`이 있다(이번 리뷰에서 읽어 견주지는 않았다). |

## 지적

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `catalog/shop_views.py:4` | 뷰가 템플릿태그 모듈(`templatetags.member`)을 import한다. 동작은 맞고 제약 2(화면 코드에 규칙을 적지 않는다)도 지키지만, 의존 방향이 뷰 → 템플릿태그가 되었다. 추천안이 승인한 구조다. | 나중에 `catalog/pricing.py` 같은 공용 모듈로 옮길 수 있다. 이번 범위에서는 하지 않는다. |
| 참고 | `catalog/templatetags/member.py:discount_rate` | 등급이 `MEMBER_DISCOUNT_RATES`에 없으면 `KeyError`가 난다. 기존 코드도 같았고, 등급은 `TIERS`로 걸러지므로 회귀는 아니다. | 조치 불필요. |
| 참고 | `notes/FEATURE_MAP.md` | `discount_rate`를 F-PRICING-004 · 006 · 007에 더했다. 문제 2 매핑의 갱신 규칙에 맞다. | 없음. |
| 참고 | `harness/CONTRACT-2.md` 「영향 범위」 | 「영향 범위」 표에는 `discount_rate`가 없다. 새 함수이고, 같은 파일(`member.py`)과 `header_extra.html` 행에 이미 걸려 있다. | 조치 불필요. |
