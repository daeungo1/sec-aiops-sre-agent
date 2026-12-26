# KQL 로그 분석
## 규칙
- 항상 `TimeGenerated`로 기간을 먼저 제한합니다. 사용자가 정하지 않으면 최근 1시간, 최대 7일입니다. "어제"는 KST 기준 0시~24시를 UTC로 바꿔 씁니다.
- 필요한 칼럼만 `project`하고, 원본 행 대신 `summarize` 결과를 봅니다. 원본은 최대 20행만 확인합니다.
- 같은 쿼리를 반복하지 않습니다. 결과가 없으면 "데이터 없음"으로 적습니다.

## 테이블
| 테이블 | 내용 |
| --- | --- |
| `ContainerLogV2` | 앱 로그. `parse_json(tostring(LogMessage))`에서 `service`, `release`, `status`, `ms`, `error`, `upstream_status` |
| `KubePodInventory` | Pod 상태와 `ContainerRestartCount` |
| `KubeEvents` | 쿠버네티스 이벤트 |
| `AzureDiagnostics` | 모델 호출(`Category == "RequestResponse"`, 상태는 `ResultSignature`) |

## 답변
사용한 KQL, 조회 기간, 전체 건수를 함께 적습니다. 원인을 단정할 근거가 없으면 확인 방법을 제안합니다.
