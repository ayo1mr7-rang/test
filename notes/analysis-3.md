# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

(담당 서브에이전트의 분석 메모를 메인 대화가 옮겨 적었다. 추천안 · 영향 범위 표는 `harness/CONTRACT-3.md`에 있다.)

**원인**: 서로 다른 두 줄의 버그다. 둘 다 `reservations/views.py:reservation_new` 안에 있어서 한 파일만 고치면 된다.
- 휴무 요일 판단: `strftime("%w")`(0=일요일)와 `closed_weekday`(0=월요일)의 요일 번호 체계가 어긋난다(`reservations/views.py:51`, `reservations/models.py:9,14`).
- 하루 한도 합계: `pickup_at=pickup_at`으로 시각이 똑같은 예약만 더한다. RP6은 그날 합계다(`reservations/views.py:66`).

## 1. 코드를 따라간 경로

| 단계 | 파일:줄 | 하는 일 |
|---|---|---|
| 주소 | `bakery/urls.py:5` → `reservations/urls.py:8` | `/reservations/new/` → `views.reservation_new` |
| 입력 해석 | `reservations/views.py:30-39` | 매장 · 상품 · 수량 · 날짜 · 시각을 읽음 |
| 시각 계산 | `reservations/views.py:41-43` | `now`는 서울 시각, `pickup_at`은 aware 일시, `setting`은 `store.pickup_setting` |
| 규칙 판단 | `reservations/views.py:47-70` | if/elif 사슬. 수량(47) → 날짜 범위(49) → **휴무(51)** → 영업시간(58) → 2시간(60) → **한도(63-70)** 순서(제약 1) |
| 저장 · 알림 | `reservations/views.py:78-84` | 예약 1건, 알림 1건 |
| 모델 | `reservations/models.py:9,14` | `closed_weekday`는 0=월요일 … 6=일요일 |
| 모델 | `reservations/models.py:21-29,36` | `DailyCapacity.daily_limit`, `Reservation.pickup_at`(DateTimeField) |
| 설정 | `bakery/settings.py:59,61,72-76` | `TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`, `RESERVATION_*` 숫자 |
| 화면 | `templates/reservations/new.html`(`_status.html` 포함), `done.html` | 판단은 하지 않고 표시만 한다 |
| 예약 현황 표 | `reservations/status.py:15-40` | 판단과 따로 파이썬에서 날짜별로 더한다. `status.py:3`의 주석도 판단은 여기서 하지 않는다고 적었다 |

## 2. 세 결과의 계산과 잰 값 대조

측정 조건은 매장 본점(`closed_weekday=0`), 호두 깜빠뉴(한도 12), 지금 2026-12-01(화) 14:00이다.

| 결과 | 코드에서 읽은 대로 계산 | 계산 결과 | 잰 값(`harness/CONTRACT-3.md` 재현 표) | 일치 |
|---|---|---|---|---|
| 월요일 12-07 11:00, 2개 | `%w`는 1이고 `1 == 0`은 False라 휴무 분기(51)를 지나간다. 영업시간 · 2시간 · 한도(0+2≤12)도 통과해 저장 | 예약 완료 | 「예약 완료: 확인 번호 P00002」 | 일치 |
| 일요일 12-06 11:00, 2개 | `%w`는 0이고 `0 == 0`은 True라 거절. 문구는 `WEEKDAYS[0]`이라 「월」 | 「선택한 날(월요일)은 본점 휴무일입니다.」 | 같은 문구 | 일치 |
| 12-02 11:00에 10개가 있고 12:00에 3개 | `already`는 `pickup_at`이 12:00과 정확히 같은 예약만 더해 0. 0+3≤12라 통과 | 예약 완료 | 「예약 완료: 확인 번호 P00003」 | 일치 |
| 12-02 11:00에 10개가 있고 12:00에 2개 | 같은 이유로 `already`는 0. 0+2≤12 | 예약 완료 | 예약 완료(규칙과도 같음) | 일치 |
| 12-03 11:00에 10개가 있고 12-02 12:00에 10개 | `already`는 0. 0+10≤12 | 예약 완료 | 예약 완료 | 일치 |
| 사람이 본 것: 한도 12개 상품이 시각만 바꾸면 20개까지 받아짐 | 11:00에 10개(0+10≤12) 저장 → 12:00에 10개(`already`가 0이라 0+10≤12)도 저장. 합 20 | 20개 | 사람이 본 20개 | 일치 |

마지막 줄의 20개는 사람이 화면에서 본 값이고 하네스 재현 표에는 없다. 계산상 같은 날 다른 시각에 10개씩 두 번 넣으면 20개가 되므로 코드와 일치한다고 읽었다. 직접 20개를 넣어 재 본 것은 아니다(추측).

## 3. 한 원인인지 두 원인인지

판정은 서로 다른 두 원인이다.

| 비교 항목 | 휴무 요일 | 하루 한도 |
|---|---|---|
| 줄 | `views.py:51` | `views.py:66` |
| 비교하는 값 | `pickup_date.strftime("%w")`와 `setting.closed_weekday` | `Reservation.pickup_at`과 `pickup_at` |
| 틀린 이유 | 요일 번호 체계(일요일=0 대 월요일=0) 불일치 | 같은 날이 아니라 같은 시각으로만 묶음 |
| 같은 줄 · 같은 공유 값을 쓰나 | 공유하는 값이 없다. 모델 · 설정 · seed에 원인이 없다 | 마찬가지다 |
| 공유하는 것 | 같은 함수(`reservation_new`)와 같은 파일(`views.py`) | 같음 |
| 한쪽을 고치면 다른 쪽이 해결되나 | 아니다 | 아니다 |

고칠 곳은 줄이 겹치지 않는다(51행과 66행). 다만 파일은 겹쳐서, 수정 허용은 `reservations/views.py` 하나면 된다. 한쪽만 고치면 나머지 증상은 그대로 남는다.

## 4. 고칠 방법 두 가지 비교

| 항목 | A. `views.py`의 두 줄만 바로 고침 | B. 규칙 판단을 모델 메서드와 `views.py`로 나눠 고침 |
|---|---|---|
| 내용 | 51행을 `pickup_date.weekday() == setting.closed_weekday`로, 66행을 `pickup_at__date=pickup_date`로 바꾼다 | `PickupSetting.is_closed_on(date)` 같은 메서드를 `models.py`에 넣고 `views.py`에서 부른다. 하루 합계도 모델 쪽 질의로 옮긴다 |
| 바꾸는 파일 | 1개(`reservations/views.py`) | 2개 이상(`reservations/models.py` · `reservations/views.py`) |
| 효과 | 두 증상 모두 해결 | 두 증상 모두 해결, 구조는 더 깔끔함 |
| 화면 값 위험 | 안내 문구 · 숫자 · 확인 순서가 그대로다. 월요일은 거절, 일요일은 받는다 | 같다. 다만 `models.py`는 마이그레이션이 필요 없지만 바꾸는 범위가 넓다 |
| 다른 화면 영향 | `reservation_new`는 한 화면에서만 쓰므로 없다 | `PickupSetting`은 `status.py:31`의 라벨 · `seeding.py:34`도 쓰므로 검토 범위가 늘어난다 |
| 제약 사항 | 제약 1 · 2 · 3 모두 지킨다 | 지키려면 확인할 것이 늘어난다 |

**추천은 A.** 화면 값이 그대로이고 바꾸는 파일이 1개로 가장 적다. 한 파일로 충분한 이유는 두 원인이 모두 `views.py`의 비교식이고, 모델이나 설정의 값(0=월요일, 한도)은 규칙과 맞기 때문이다. 이 경우 한 파일 수정이 부족하지는 않다.

주의점:
- `pickup_at__date`는 현재 시간대(서울) 기준으로 날짜를 자른다. 08:00 서울 예약은 UTC로는 전날이므로, 서울 시각 기준인지 수정 뒤 테스트로 꼭 확인한다(`status.py:19-20` 주석도 같은 점을 경고한다). 직접 실행해 보지는 않았다(추측).
- `weekday()`는 월요일=0이라 `closed_weekday`와 같은 체계다. 안내 문구(`views.py:52`)는 이미 맞는 체계이므로 바꾸지 않는다. 제약 3을 지킨다.
- 한도 비교(`already + quantity > daily_limit`)와 안내 문구(`views.py:69-70`)는 그대로 둔다.
- 확인 순서(제약 1)를 바꾸지 않는다. 휴무가 한도보다 먼저다.

## 5. 범위와 영향받는 기능

- 수정 파일: `reservations/views.py`
- 건드리지 않을 파일: `reservations/models.py` · `reservations/status.py` · `reservations/seeding.py` · `reservations/urls.py` · `bakery/settings.py` · `bakery/urls.py` · `templates/reservations/` 세 파일 · `catalog/` 전체 · 테스트 · `harness/` · `docs/`

| 파일 | 왜 이 파일인가 / 왜 아닌가 | 검색 근거 |
|---|---|---|
| `reservations/views.py` | 51행 · 66행이 원인이다 | 직접 열어 읽음 |
| `reservations/models.py` | `closed_weekday`의 뜻(0=월요일)이 규칙과 맞다. `Reservation.pickup_at`은 필드일 뿐이다 | `models.py:9,14,36` |
| `reservations/status.py` | 판단하지 않는 표시용이다. 자기 코드로 서울 날짜를 구해 더한다 | `status.py:3,25` |
| `bakery/settings.py` | `TIME_ZONE`과 `RESERVATION_*` 숫자는 규칙과 맞다(제약 3) | `settings.py:59,61,72-76` |
| `templates/reservations/*` | 문구를 `error`/`done`으로 표시만 한다 | 검색 `weekdays|status` 결과 |

- 함께 영향받는 화면: 없다. 검색어 `reservation_new` · `reservations.views`로 쓰는 곳이 `reservations/urls.py:8` 한 곳뿐이다. `templates/partials/nav_extra.html:2`는 링크만 건다. 예약 현황 표(`status.py:daily_status`)는 코드가 따로라 바뀌지 않는다.
- 지킬 기능 후보(`harness/CONTRACT-3.md` 「지킬 기능」 표): OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO, 재현 C1 · C2. 같은 `if/elif` 사슬과 저장 구간을 같은 파일에서 고치므로 모두 영향권이다.
- `notes/keep-3.md`에는 예시 한 줄(F-PICKUP-002, 즉 RP2)만 있다. 나머지 기능은 체크리스트에 없으므로 테스트로 지키려면 보강이 필요하다.

## 6. 주의점

- 앱 코드는 아직 아무것도 고치지 않았다. 테스트 · 수정 허용은 다음 단계다.
- 위 2절의 20개는 코드 계산과 사람이 본 값의 대조이고, 직접 재어 확인한 것은 아니다(추측).
