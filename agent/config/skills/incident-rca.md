# 장애 원인 분석
1. 5xx 추이와 시작 시각을 확인합니다.
```kusto
ContainerLogV2
| where TimeGenerated > ago(1h) and PodNamespace == "shop"
| extend m = parse_json(tostring(LogMessage))
| where isnotempty(m.status)
| summarize total=count(), errors=countif(toint(m.status) >= 500) by bin(TimeGenerated, 1m), ContainerName
| order by TimeGenerated asc
```
2. 오류 메시지를 묶어 가장 많은 원인을 찾습니다(`m.error`, `m.payment_url`, `m.release`).
3. 배포 이력을 비교합니다: `kubectl rollout history deployment/<이름> -n shop`과 ReplicaSet별 환경 변수.
4. 오류 시작 시각과 배포 시각이 맞는지 확인합니다.
5. 의존 서비스가 실제로 정상인지 확인해 다른 가설을 제외합니다.
