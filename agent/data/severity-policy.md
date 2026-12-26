# 심각도 정책 (Severity policy)
Keywords: severity policy, support case, support ticket, P0, P1, P2, HTTP 503, HTTP 429, quota

| 구분 | 기준 | Azure 지원 심각도 |
| --- | --- | --- |
| P0 | 전사 장애 | 자동 접수 금지. 담당자가 직접 접수 |
| P1 | 주문 불가 | critical |
| P2 | 일부 기능 저하(기본값) | moderate |
| P3, P4 | 문의, 경미한 문제 | minimal |

모델 429는 먼저 할당량과 사용량을 비교합니다. 할당량을 넘었다면 지원 케이스 대상이 아닙니다.
