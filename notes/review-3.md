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
