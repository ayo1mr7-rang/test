# 문제 3 코드 리뷰 (review-diff · fixed-2 기준)

비교 기준은 `fixed-2`(문제 2를 고친 커밋)다. 테스트는 `baseline-3`에 커밋한 그대로다.
필수 수정: **없음**.

## 1. 확인한 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 수정 파일이 승인 목록과 같다 | 통과 | `git diff fixed-2 --name-only`가 `reservations/views.py` 1개만 보여 준다. CONTRACT-3 「수정 파일」과 같다. |
| 범위 | 테스트 · harness · 제공 테스트 도구 · seed · `bakery/diagnostics.py` · models · settings는 그대로다 | 통과 | `git status --short`가 ` M reservations/views.py` 한 줄뿐이다. 추적하지 않는 파일도 없다. |
| 범위 | 요청하지 않은 커밋 · 태그가 없다 | 통과 | `git log`의 HEAD는 `c813f39`(fixed-2)다. 그 위에 커밋이 없고, 태그는 start · baseline-1/2/3 · fixed-2뿐이다. |
| 범위 | 두 줄만 바꿨다 | 통과 | 바뀐 줄은 `views.py:51`(휴무 비교)과 `views.py:66`(한도 합계 필터)이다. 원인 분석의 추천과 일치한다. |
| 기능 | 영향 범위 기능 OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO | 통과 | 검사 출력: `[회귀 테스트] … 7개 중 7개 통과` |
| 기능 | 안내 문구 · 확인 순서(제약 1 · 3) | 통과 | 문구와 `if/elif` 순서는 그대로이고, 비교식과 필터만 바뀌었다(`views.py:47-70`). |
| 요청 | 휴무 요일(RP1) 판단이 규칙과 같다 | 통과 | `weekday()`는 0=월요일이라 `closed_weekday`(`models.py:10,14`)와 체계가 같다. 재현 테스트 C1 통과: `[재현 테스트] 2개 중 2개 통과` |
| 요청 | 하루 한도(RP6)를 그날 합계로 센다 | 통과 | `pickup_at__date=pickup_date`로 바꿨다. `USE_TZ=True` · `TIME_ZONE="Asia/Seoul"`(`settings.py:59,61`)이라 서울 날짜 기준이다. 재현 테스트 C2 통과. |
| 요청 | 나머지 규칙, 예약 저장, 매장 알림이 그대로다 | 통과 | 저장 · 알림 코드는 diff 밖이다. 회귀 7개 통과. |
| 명령 | `check.py 3` | 통과 | `[회귀 테스트] 7개 중 7개 통과` · `[재현 테스트] 2개 중 2개 통과` · `[그 밖의 테스트] test_3_ids.py 5개 중 5개 통과` |
| 명령 | `check.py all` | 통과 | 문제 1: 회귀 9/9 · 재현 1/1. 문제 2: 회귀 4/4 · 재현 3/3. 문제 3: 회귀 7/7 · 재현 2/2. 그 밖의 테스트는 각각 5/5다. |
| 기록 | 측정 기록 `harness/results/3/` | 확인 | `measure-before.json` · `measure-after.json` · `measure-repro.json`이 있다. 이번 리뷰에서는 내용을 열어 전후를 견주지 않았다. |

## 2. 지적

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `reservations/views.py:51` | 인라인 주석 `# weekday()와 closed_weekday 모두 0=월요일`은 요일 번호 체계 불일치라는 원인을 남겨 준다. 문제는 아니고 유지하면 좋다. | 조치 불필요. |
| 참고 | `reservations/views.py:66` | 한도 합계가 이제 `pickup_date` 하루 전체를 센다. 그래서 「예약 현황」 표(`status.py:daily_status`)의 한도 초과 행은 앞으로 새로 생기지 않는다. 분석서가 예고한 동작이다. 이미 쌓인 과거 초과 데이터가 있으면 표에 남을 수 있다. 이 부분은 직접 확인하지 못했다(추측). | 필요하면 seed를 다시 돌려 표를 초기화한다. 코드 수정은 필요 없다. |
| 참고 | `reservations/views.py:66` | 이 줄은 DB의 `pickup_at__date` 변환에 의존한다. 시간대 변환이 SQLite · 다른 DB에서 같은지는 이 테스트 구성에서 직접 확인하지 못했다(추측). 현재 검사에서는 통과한다. | 조치 불필요. DB를 바꿀 때만 다시 확인한다. |
| 참고 | `reservations/views.py` | `git diff`가 LF→CRLF 경고를 낸다. 줄 끝 설정 때문으로 보이며 내용 변경은 아니다(추측). | 조치 불필요. |

## 3. 메인 대화가 덧붙인 확인

- 리뷰의 「서울 날짜 기준 추측」은 직접 확인했다: 한도 20개인 상태에서 서울 08:00(UTC로는 전날) 10개 + 19:30 10개를 예약한 뒤 12:00에 1개를 넣으면 「남은 수량 0개」로 거절된다(`reservations.tests.flow`의 `reserve`로 테스트 DB에서 실행, 화면용 DB는 바뀌지 않음).
- 위 「DB를 바꿀 때」의 추측은 SQLite에서만 확인한 것이다.

---

# 두 번째 리뷰 (code-review 스킬 · Standards + Spec · `fixed-2`..`HEAD`)

담당 서브에이전트가 두 축을 직접 차례로 보았다(하위 에이전트 · 리뷰 스킬 재호출 없음). 명세는 `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`, 규칙은 CLAUDE.md(이슈 트래커 · 용어집 · 설계 결정 기록은 없다).

**결론**: 승인 범위 안의 두 줄 변경이고, 업무 규칙 RP1~RP6와 결정 테이블 E1~E9를 모두 만족한다. **필수 수정 없음.**

## Standards 축

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | `git diff fixed-2 HEAD` 중 앱 코드는 `reservations/views.py` 2줄(51, 66)뿐이다. CONTRACT-3 「수정 파일」과 같다. 상수나 테스트 값에 맞춘 분기가 없고, 안내 문구와 if/elif 순서는 그대로다. | - |
| 참고 | `reservations/views.py:51` | 인라인 주석은 요일 번호 체계(0=월요일)를 남겨 주므로 유지해도 된다. 매직 넘버, 중복, 불필요한 일반화는 없다. | 조치 불필요 |
| 참고 | `reservations/views.py:66` | 줄이 길다. 같은 파일 기존 스타일과 같아 지적할 만큼은 아니다(도구가 강제하는지는 확인하지 않았다). | 조치 불필요 |

diff의 notes/ 변경(review-2/3, FEATURE_MAP)은 허용된 메모다. 이 diff에는 `catalog/` · `templates/` 변경이 없다.

## Spec 축

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 아래 규칙 대조에서 어긋난 행이 없다. | - |
| 참고 | `reservations/views.py:66` | 첫 리뷰의 「서울 날짜 기준」과 같은 내용. `pickup_at__date`는 `USE_TZ=True` · `Asia/Seoul`(`settings.py:59,61`)이라 서울 날짜로 계산된다. SQLite에서만 확인한 것이다(DB를 바꾸면 추측 영역). | 조치 불필요 |
| 참고 (추측) | `reservations/views.py:58-59` | `closes − 30분`이 자정을 넘는 매장 설정(예: 00:10 마감)이면 `last_pickup` 계산이 어긋날 수 있다. 이번 변경과 무관하고 현재 데이터(20:00 마감)에는 영향이 없다(열어 보지 않음). | 조치 불필요 |

## 확인한 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 테스트 · harness 그대로 | 통과 | `git diff --stat baseline-3 HEAD -- reservations/tests catalog/tests harness`(CONTRACT · results 제외)의 출력이 비었다. baseline-3 대비 바뀐 파일은 문제 2 수정 3개, 문제 3 수정(`reservations/views.py`), notes 4개뿐이다. |
| RP1 · E2 · E3 | 휴무 요일 | 통과 | `views.py:51` `weekday()`는 월=0이고 `models.py:10,14`의 `closed_weekday`도 월=0이다. 12-07(월) 거절, 12-06(일) 통과, 문구는 `WEEKDAYS[closed_weekday]` 그대로(`views.py:52`). |
| RP2 · E4 | 영업시간 경계 | 통과 | `views.py:54-59` `opens ≤ t ≤ 20:00−30분`이라 08:00과 19:30을 포함한다. 19:45는 거절. |
| RP3 · E5 | 2시간 경계 | 통과 | `views.py:60` `pickup_at < now+2h`만 거절한다. 정확히 2시간 뒤는 통과. |
| RP4 · E6 | 7일 경계 | 통과 | `views.py:49` `pickup_date > 오늘+7`만 거절한다. 12-08 통과, 12-09 거절. |
| RP5 · E7 | 수량 | 통과 | `views.py:47` 1~10 포함, 11과 0은 거절. |
| RP6 · E8 · E9 | 하루 합계 한도 | 통과 | `views.py:63-70` 같은 날 합계(시각 무관)에 `already+quantity > limit`만 거절한다. 10+3>12는 「남은 수량 2개」, 10+2=12는 통과. 한도 행이 없으면 20. |
| 제약 1 · 3 | 우선순위 · 문구 | 통과 | if/elif 순서가 수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도 그대로. 문구는 diff 밖. |
| 제약 2 | 저장 · 알림 | 통과 | `views.py:72-84`는 diff 밖이다. 메시지가 있으면 저장 전에 반환한다. |
| 명령 | `manage.py test reservations.tests.test_3_features reservations.tests.test_3_problem` | 통과 | `Ran 9 tests … OK`(회귀 7 + 재현 2) |

참고: 휴무(RP1)가 낀 우선순위 조합(예: 월요일 + 영업시간 밖)의 회귀 테스트는 베이스라인에서 빠져 있다. 코드는 순서대로라 문제는 없다(`views.py:49-59`로 확인).

사람이 판단할 것: 필수 수정이 없으니 그대로 둬도 된다. 휴무와 다른 규칙이 겹치는 우선순위 케이스를 테스트로 지키려면 베이스라인 이후 테스트는 못 고치므로 별도 작업으로 정한다. DB를 SQLite 외로 바꿀 계획이 있으면 `pickup_at__date` 시간대 변환을 그때 다시 확인한다.
