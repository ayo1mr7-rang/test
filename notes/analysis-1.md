# 문제 1 상품 목록 — 원인 분석 (코드는 고치지 않았다)

읽은 것: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」 · 아래 코드.
추적 순서: 주소 → 뷰 → 템플릿 → 모델.

## 1. 왜 느린가

### 코드를 따라간 길

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `products/` → `views.product_list` |
| 뷰 | `catalog/views.py:29-34` | `Product.objects.filter(is_active=True).order_by(...)` — `select_related` · `prefetch_related` 없음. `?category=`가 있으면 `get_object_or_404(Category)` 1번 + `filter(category=selected)` |
| 뷰 | `catalog/views.py:37` | `category_nav()` — 종류별 판매 상품 수, 쿼리 1번(상품 수와 무관) |
| 템플릿 | `templates/catalog/product_list.html:5` | `{{ products\|length }}` — 상품 쿼리 1번을 여기서 실행하고 결과를 캐시한다. 아래 `{% for %}`는 같은 결과를 다시 쓴다(추가 쿼리 없음) |
| 템플릿 | `product_list.html:17-28` | 상품 한 줄마다 아래 표의 속성을 읽는다 |
| 모델 | `catalog/models.py:51-72` | 속성마다 DB를 다시 조회한다 |

### 한 줄(상품 1개)이 내는 쿼리

| 칸 | 템플릿 | 코드 | 쿼리 |
|---|---|---|---|
| 종류 | `product_list.html:20` `product.category.name` | `Product.category`를 처음 읽을 때 종류를 조회(`select_related` 없음) | 1 |
| 주요 재료 | `:23` `product.ingredient_names` | `models.py:54` `self.ingredients.order_by("name")` | 1 |
| 재고 | `:24` `product.stock_total` (`{% with %}`라 한 번만) | `models.py:62` `self.stocks.filter(...).aggregate(...)` | 1 |
| 별점 | `:27` `product.rating_summary` **두 번 쓴다**(`== '리뷰 없음'` 비교 + 출력) | `models.py:68` `self.reviews.filter(...).aggregate(...)` — 속성은 값을 저장하지 않아 부를 때마다 실행 | 2 |
| 합계 | | | **5** |

정가(`price`) · 회원가(`member_price` 필터는 정가로 계산만) · 상품명 · 링크(`product.slug`)는 상품 행에 이미 있어 쿼리가 없다.

### 계산한 쿼리 수 = 잰 숫자

쿼리 수 = 상품 수 × 5 + 고정 쿼리. 고정 쿼리 = 상품 목록 1 + 종류 필터 1(`category_nav`) = 2, `?category=`가 있으면 `get_object_or_404` 1개가 더 붙어 3.
(세션은 `signed_cookies`(`bakery/settings.py:31`)라 DB 쿼리가 없다. `base.html` · `partials/`에도 DB를 읽는 곳이 없다.)

| 화면 | 상품 수 | 계산 | 잰 값(`harness/results/1/measure-repro.json`, CONTRACT 재현 표) | 일치 |
|---|---|---|---|---|
| 케이크 | 20 | 20×5 + 3 = 103 | 103 | ✓ |
| 식빵·하드빵 | 120 | 120×5 + 3 = 603 | 603 | ✓ |
| 전체 | 600 | 600×5 + 2 = 3,002 | 3,002 | ✓ |

세 값이 모두 맞으므로 원인으로 본다(추측이 아니다). 시간(449.5 → 1,879.4 → 7,813.6ms)도 상품 수를 따라 늘었다.

**원인**: 목록 한 줄마다 종류 · 재료 · 재고 · 별점(두 번)을 상품별로 따로 조회하는 N+1. 뷰가 필요한 것을 한꺼번에 읽어 오지 않고, 모델 속성이 읽을 때마다 새 쿼리를 낸다.

### 뷰만 고쳐서는 안 되는 이유 (가장 중요한 함정)

`prefetch_related`로 재료 · 재고 · 리뷰를 미리 읽어 와도, 지금 속성은 그 결과를 쓰지 못한다.
`self.ingredients.order_by("name")` · `self.stocks.filter(...).aggregate(...)` · `self.reviews.filter(...).aggregate(...)`는 관계 매니저에서 **새 쿼리를 만들어** 미리 읽은 값을 건너뛴다. 그래서 `views.py`만 고치면 `select_related("category")`가 줄이는 1개(종류)만 줄고 나머지 4개는 그대로다.
→ 속성 계산(`models.py`)도 미리 읽은 값을 쓰도록 바꿔야 한다.

## 2. 어떻게 고칠까 — 두 방법

| | 방법 A: 미리 읽기 + 메모리에서 계산 | 방법 B: DB에서 합계를 계산해 붙이기 |
|---|---|---|
| 뷰(`views.py`) | `select_related("category")` + `prefetch_related`(재료는 `order_by("name")`, 재고는 `select_related("store")`, 리뷰는 숨김 제외) | `annotate`로 재고 합 · 별점 합 · 별점 수를 붙이고 재료는 `prefetch_related` |
| 모델(`models.py`) | 세 속성이 `.all()`을 읽어 파이썬에서 계산(가나다순 3개 · 영업 매장 재고 합 · 숨김 제외 평균을 `ROUND_HALF_UP`) | 속성 이름과 같은 이름으로는 `annotate`할 수 없어(속성에 값을 넣지 못한다) 새 이름을 쓰거나 속성을 없애야 한다 |
| 템플릿 | 그대로 | 새 이름을 읽도록 바꿔야 한다 |
| 바꾸는 파일 | **2개**: `catalog/views.py` · `catalog/models.py` | **3개**: `views.py` · `models.py` · `product_list.html` |
| 쿼리 수(전체 목록) | 상품 1 + 재료 1 + 재고 1 + 리뷰 1 + 종류 필터 1 = **5**(종류 선택 시 6). 상품 수와 무관 | 재료 prefetch 포함 3~4 |
| 화면 값 위험 | 계산을 파이썬으로 옮기므로 R3(가나다순 · 3개)과 R5(`ROUND_HALF_UP`)를 그대로 옮겨야 한다. 재료 정렬은 prefetch 쿼리에서 한다 | 재고와 리뷰를 한 쿼리에서 합치면 합계가 부풀려진다(재고 × 리뷰 JOIN — 하네스의 `inflated-aggregate`와 같은 실수). 하나씩 서브쿼리로 따로 계산해야 한다 |
| 상세 화면 | 같은 속성을 쓰는 상세(`product_detail.html:21`)도 그대로 동작(prefetch가 없으면 쿼리 1번씩, 지금과 같다) | 상세는 annotate가 없으므로 속성이 둘로 갈라진다 |

**추천: 방법 A.** 화면에 보이는 값의 계산은 그대로 두고(옮길 뿐), 바꾸는 파일이 2개로 더 적고, 쿼리 수가 상품 수와 무관하며, 합계가 부풀려지는 JOIN 함정이 없다. 업무 규칙의 제약도 지킨다 — 한 화면에 모두 보이고(제약 1), 결과를 저장해 두지 않아 다음 요청에 바로 반영된다(제약 2, R7).

방법 A의 주의점(고칠 때 지킬 것):
- 재료 prefetch는 `order_by("name")`로 읽는다(안 하면 넣은 순서로 보인다 — 하네스 뮤테이션 `ingredients-unsorted`).
- 재고는 영업 중인 매장(`store.is_open`)만 더한다(R4, 뮤테이션 `closed-store-stock`).
- 별점 평균은 `ROUND_HALF_UP`(R5, 뮤테이션 `python-round`), 숨김 리뷰는 개수에서도 뺀다.
- 재료가 정확히 3개면 「외 0개」를 붙이지 않는다(R3 경계, 뮤테이션 `ingredients-limit-boundary`).
- 속성은 prefetch가 없는 곳(상세 화면)에서도 같은 값을 내야 한다.
- 화면 결과 캐시(`cache_page`)는 쓰지 않는다(제약 2, 뮤테이션 `page-cache`).

## 3. 고치면 어디까지 영향이 가나

### 수정 파일 · 건드리지 않을 파일

| 구분 | 파일 | 근거 |
|---|---|---|
| 수정 | `catalog/views.py` | `product_list`의 쿼리셋 (`views.py:29`) |
| 수정 | `catalog/models.py` | `Product.ingredient_names` · `stock_total` · `rating_summary` (`models.py:51-72`) |
| 건드리지 않음 | `templates/catalog/product_list.html` | 방법 A에서는 읽는 이름이 그대로라 바꿀 필요 없음 |
| 건드리지 않음 | `catalog/shop_views.py` · `templates/catalog/product_detail.html` | 상세 화면 코드. 속성이 같은 값을 내므로 바꿀 필요 없음(읽기만) |
| 건드리지 않음 | `catalog/templatetags/member.py` · `catalog/context_processors.py` | 회원가는 문제 2 · 정가로 계산만 하고 쿼리 없음 |
| 건드리지 않음 | `reservations/` 전체 | 문제 3. `reservations/views.py:21`은 `select_related("category")`만 쓰고 이 속성들을 쓰지 않는다 |
| 건드리지 않음 | `catalog/seeding.py` · `bakery/diagnostics.py` · `harness/` · 테스트 도구 | CLAUDE.md 「폴더」 표 |

### 함께 영향받는 화면 · 기능 (검색 결과)

속성 세 개를 쓰는 곳을 `Grep ingredient_names|stock_total|rating_summary`로 찾았다.

| 바꿀 코드 | 쓰는 곳 | 영향받는 화면 · 기능 |
|---|---|---|
| `Product.ingredient_names` | `product_list.html:23` 한 곳 | 상품 목록의 「주요 재료」 칸(R3) |
| `Product.stock_total` | `product_list.html:24` 한 곳 | 상품 목록의 「재고」 칸과 「품절」 표시(R4) |
| `Product.rating_summary` | `product_list.html:27` (두 번) · **`product_detail.html:21`** | 상품 목록의 「별점」 칸과 「리뷰 없음」 회색 표시(R5) · **상품 상세의 리뷰 제목 옆 별점(R5)** |
| `views.product_list` 쿼리셋 | `urls.py:9` | 상품 목록 전체(R1 판매 중지 제외 · R2 정렬 · R6 링크 · 종류 필터 · 상품 수 표시) |

- **함께 영향받는 화면 = 상품 상세**(`/products/<slug>/`). 속성 `rating_summary`를 공유한다. 상세의 재료 · 재고 · 리뷰 목록은 속성이 아니라 `shop_views.py:24-26`이 따로 조회하므로 영향이 없다.
- 상세 화면의 별점이 R5대로 나오는지는 지금 `keep-1.md`에 **없다**. 테스트로 지켜야 한다(아래).

### 왜 이 두 파일인가 — 검색 근거

| 검색 | 결과 | 뜻 |
|---|---|---|
| `ingredient_names\|stock_total\|rating_summary` (앱 전체, `.venv` 제외) | 정의 `models.py:52` · `:60` · `:66`. 쓰는 곳은 템플릿뿐: `product_list.html:23` · `:24` · `:27`(×2), `product_detail.html:21`. 파이썬 코드(`views` · `shop_views` · `reservations` · `seeding` · `harness`)에서는 안 쓴다 | 세 속성의 사용처가 두 화면(목록 · 상세)으로 닫힌다 |
| `\.ingredients\|\.stocks\|\.reviews` | `models.py:54` · `:62` · `:68`(세 속성 안), `shop_views.py:24-26`(상세가 직접 조회), `seeding.py`·`factories.py`(데이터 만들기) | 목록의 쿼리는 세 속성 안에서 나온다. 상세의 재료 · 재고 · 리뷰 목록은 속성이 아니라 영향 없다 |
| `product_list\|catalog.views` | `urls.py:9` 이 뷰 하나만 연결, `views.py:40`이 `product_list.html`만 렌더. 나머지는 `{% url 'catalog:product_list' %}` 링크(`base.html:54` · `home.html:11` · `:13` · `order_complete.html:20` · `product_detail.html:5`) | 링크는 주소만 쓰므로 뷰가 어떻게 읽든 영향 없음. 목록 쿼리셋은 `views.py:29` 한 곳 |
| `Product\b` | `views.py:18`(홈 개수) · `shop_views.py:15` · `:42` · `:62` · `:82` · `reservations/views.py:21` · `:32` · `seeding.py` · 테스트 도구 — 모두 세 속성을 쓰지 않는다 | `Product` 모델 클래스 자체의 다른 부분을 바꾸지 않으므로 다른 화면에 영향 없음 |

- `models.py`가 이유: 쿼리를 내는 줄이 세 속성 안이다. 관계 매니저의 `order_by` · `filter` · `aggregate`는 미리 읽은 값을 건너뛰므로 뷰만 고쳐서는 줄지 않는다.
- `views.py`가 이유: 목록의 상품은 `views.py:29` 쿼리셋 한 곳에서 만들어지고, 미리 읽기는 쿼리셋을 만드는 곳에서만 걸 수 있다.
- 템플릿 · `shop_views.py`가 아닌 이유: 읽는 이름이 그대로이고, 상세 화면은 미리 읽지 않아도(속성이 쿼리 1번씩 내는 지금 방식 그대로) 같은 값을 낸다.
- 한 파일만 고치는 길은 부족하다. `models.py`만(`cached_property`): 별점 두 번 읽기가 한 번으로 줄어 5 → 4개/줄이지만 여전히 상품 수에 비례. `views.py`만: 종류 1개만 줄어 4개/줄.

### 지킬 기능 후보

`notes/keep-1.md`에는 예시 한 줄(재고가 없으면 「품절」)만 있다. 후보(규칙 R1~R7과 영향 범위에서):

| 후보 | 근거 | 이번 수정 영향 |
|---|---|---|
| 판매 중인 상품만 보인다(R1) | `views.py:29` | ★ 쿼리셋을 바꾼다 |
| 종류 순서 → 상품명 가나다순(R2) | `views.py:29` | ★ 쿼리셋을 바꾼다 |
| 주요 재료 가나다순 3개 + 「외 N개」(R3) — 3개 · 4개 경계 | `models.py:54-57` | ★ 계산을 옮긴다 |
| 재고는 영업 매장만 더하고 0이면 「품절」(R4) — 휴업 매장 포함 값으로 구분 | `models.py:62` | ★ 계산을 옮긴다 |
| 별점은 숨김 제외 평균 + 리뷰 수, 없으면 「리뷰 없음」(R5) — 4.25 → 4.3 | `models.py:68-72` | ★ 계산을 옮긴다 |
| 상품명 링크 → 상세(R6) | `product_list.html:19` | 영향 낮음 |
| 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다(R7) | 제약 2 | ★ 캐시를 쓰지 않는다 |
| **새 기능**: 상품 상세의 별점도 같은 R5 값(숨김 제외 · 반올림) | `product_detail.html:21` | ★ 속성을 공유한다 |
| 새 기능: 종류를 고르면 그 종류만 보인다 · 목록 위 개수 | `views.py:32-34` · `product_list.html:5` | 쿼리셋 변경 · 확인 필요 |
| 같은 화면의 회원가 칸 | 문제 2 | 건드리지 않는다(제외 범위) |

## 4. 고치는 중 · 뒤에 확인할 것

- 고치기 전후 비교: `check.py 1 --label before` · `--label after`. 쿼리 수가 상품 수와 무관해야 하고(`G1`: 8개 이하, 증가 0), 계산상 5개(전체) · 6개(종류 선택)가 나와야 한다.
- 수정 파일 밖이 바뀌면 `[범위]`가 알린다.
