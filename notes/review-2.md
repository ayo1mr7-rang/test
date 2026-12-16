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

---

# 두 번째 리뷰 (code-review 스킬 · Standards + Spec · `baseline-2`..`fixed-2`)

담당 서브에이전트가 두 축을 직접 차례로 보았다(하위 에이전트 · 리뷰 스킬 재호출 없음). 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 규칙은 CLAUDE.md(이슈 트래커 · 용어집 · 설계 결정 기록은 없다).

**결론**: 변경은 승인된 수정 파일 3개와 허용 문서(notes/)에 한정되고, 계산이 `member_price` 한 곳으로 모였다. **필수 수정 없음.** 참고 3건.
확인한 diff 파일 5개: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` · `notes/FEATURE_MAP.md` · `notes/review-2.md`.

## Standards 축

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 수정 파일 범위 · 일반적인 코드 · 테스트 값 맞춤 분기 금지를 모두 지켰다. | - |
| 참고 (기존 구조) | `catalog/shop_views.py:63-67` · `:85-89` | `if tier == "gold": member_price(...) else: product.price`가 장바구니와 주문에 같은 꼴로 두 번 있다. 이번에 생긴 중복은 아니지만 회원가 규칙이 「등급이 gold인가」라는 문자열 비교에 걸려 있다. | 이번 범위에서는 하지 않는다. 다음에 공용 함수로 모을 수 있다. |
| 참고 (추측) | `catalog/templatetags/member.py:22` · `shop_views.py:17` | `member_price`는 `basic`(할인율 0)에도 10원 미만 버림을 적용한다(`2,995`는 `2,990`이 된다). `product_detail`은 등급과 무관하게 이 함수를 부르지만 `show_member_price`가 false라 화면에 안 나온다. 누가 일반 등급 단가에 이 함수를 쓰면 P1(정가 그대로)이 깨진다. | 조치 불필요. 뷰의 `if tier == "gold"` 분기를 지우지 않도록 주의한다. |
| 참고 | `catalog/templatetags/member.py:13-16` | `discount_rate`는 설정 한 줄을 읽는 얇은 래퍼다. 배너(템플릿)와 `member_price`가 설정 접근 한 곳(G2)을 공유하게 하려는 이유가 있어 정당하다. | 없음. |

첫 리뷰가 짚은 `뷰 → 템플릿태그` import 방향과 `KeyError` 가능성에는 동의한다(되풀이하지 않음).

## Spec 축

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | P1~P4, 제약 1~4, 완료 조건 두 가지에 어긋남이 없다. | - |
| 참고 (제약 2 해석) | `catalog/templatetags/member.py:22-23` | 제약 2는 「화면 코드(뷰 · 템플릿)에 … 10원 미만 버림을 직접 적지 않는다」다. 버림 로직은 `templatetags/member.py`에만 남았고 뷰 · 템플릿에는 없다. 이 파일이 「화면 코드」인지는 문서에 없다. 승인된 추천안의 구조이고, 수정 전에도 같은 위치에 버림이 있었다. | 조치 불필요. 엄격하게 읽는다면 나중에 `catalog/pricing.py` 같은 비화면 모듈로 옮길 수 있다(이번 범위 밖). |
| 참고 | `notes/FEATURE_MAP.md` | `discount_rate` 행 추가는 매핑 갱신으로 허용되는 메모다. 스코프 크리프가 아니다. | 없음. |

## 확인한 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 앱 파일이 수정 파일 3개와 같은가 | 통과 | `git diff --stat baseline-2 fixed-2`: 앱 파일은 `shop_views.py` · `member.py` · `header_extra.html` 셋뿐 |
| 범위 | 제약 3: 설정값을 바꾸지 않았는가 | 통과 | `bakery/settings.py:69`가 diff에 없다 |
| 규칙 | 테스트 값 맞춤 분기 · 상수 | 없음 | diff 전체에 금액 상수나 정가 비교 분기가 없다. 모든 값이 `settings`에서 나온다 |
| 규칙 | 원인에 직접 관련된 코드만 | 통과 | 제거: `Decimal` 반올림과 `0.9` 곱셈, 상세의 중복 계산, 배너 하드코딩 `10%`. 추가: `discount_rate` 필터와 `{% load member %}` |
| 요청 | 장바구니가 버림으로 바뀜 | 통과 | `shop_views.py:64`가 `member_price`를 호출. 4,350원은 3,910원 |
| 요청 | 설정만 바꾸면 따라감 · 설정 참조 1곳 · 하드코딩 0곳 | 통과 | `header_extra.html:12`가 `discount_rate`를 읽고 설정 접근은 `member.py:16` 한 곳. `0.9` · `10%`는 앱 코드에 없다 |
| 요청 | 형식 · 화면 구성(제약 4) | 통과 | 템플릿 변경은 `{% load member %}`와 배너 숫자 치환뿐 |
| 전체 | 테스트 실행 | 통과 | `manage.py test catalog.tests.test_2_features catalog.tests.test_2_problem` → `Ran 7 tests ... OK` |

미확인: 이 리뷰에서는 `check.py all`과 `harness/results/2/*.json` 수치를 다시 돌리거나 읽지 않았다.

사람이 판단할 것: `member_price`를 `catalog/templatetags/`에 두고 뷰가 import하는 구조를 둘지, 나중에 `catalog/pricing.py`로 뺄지(이번 범위 밖, 첫 리뷰와 같은 안건).
