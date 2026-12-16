# 문제 1 코드 리뷰 (review-diff)

결론: 필수 수정 없음. 범위 · 기능 · 요청 모두 근거로 확인했다.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일이 수정 파일(`catalog/views.py` · `catalog/models.py`)뿐인가 | 통과 | `git diff baseline-1 --stat`에 두 파일만 나옴 |
| 범위 | 테스트 · 검증 도구 · 제공 테스트 도구 · seed · `bakery/diagnostics.py` 그대로인가 | 통과 | 위 diff에 없음 |
| 범위 | 건드리지 않을 파일(`product_list.html` · `shop_views.py` · `product_detail.html`) 그대로인가 | 통과 | diff에 없음 |
| 범위 | 일반적인 코드인가(테스트 값에 맞춘 분기 · 상수 없음) | 통과 | `models.py:51-70`, `views.py:29-38` — `.all()`로 미리 읽은 값에서 계산, `ROUND_HALF_UP` 유지 |
| 기능 | 주요 재료 · 재고 · 별점 · 목록 · 상세 · 종류 필터 | 통과 | `[회귀 테스트] 9개 중 9개 통과` |
| 기능 | 화면 결과를 저장하지 않음(제약 2) · 페이지 나누기 없음(제약 1) | 통과 | 캐시 · 페이징 없음, R7 통과 |
| 요청 | 상품이 늘어도 목록을 여는 시간이 함께 늘지 않는다 | 통과 | `[재현 테스트] 1개 중 1개 통과`, 쿼리 3,002 → 5 |

## 참고(조치 불필요)

- `catalog/models.py:61` `stock_total`은 미리 읽지 않은 곳에서 부르면 재고 행마다 쿼리가 나간다. 지금은 목록에서만 쓴다.
- `catalog/views.py:34` · `models.py:66` 숨김 리뷰를 미리 읽을 때와 속성에서 두 번 거른다. 상세 화면은 미리 읽지 않아 속성의 거르기가 필요하다.
- `harness/results/1/measure-after.json`은 커밋 전(dirty) 상태에서 쟀다. 커밋 뒤 after만 다시 재면 기록이 깔끔하다.
