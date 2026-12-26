# 서비스 목표 (Service level targets)
Keywords: service level target, SLO, error rate, daily health report, threshold, restart, latency

예시 기준입니다. 일일 점검의 정상, 주의 판정에 씁니다.

| 항목 | 정상 | 주의 |
| --- | --- | --- |
| order-api 5xx 비율(24시간) | 0.1% 이하 | 0.1% 초과 |
| recommend-api 429 비율(24시간) | 1% 이하 | 1% 초과 |
| order-api p95 응답 시간(5분) | 500ms 이하 | 500ms 초과 |
| Pod 재시작(24시간) | 3회 이하 | 3회 초과 또는 OOMKilled 발생 |
| 해결되지 않은 알림 | 없음 | 1건 이상 |
| MySQL 표준 지원 종료일 | 180일 넘게 남음 | 180일 이하 |
