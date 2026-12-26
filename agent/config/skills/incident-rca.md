# 장애 원인 분석
1. 알림의 대상, 발생 시각, 심각도를 확인하고 `SearchMemory`로 `shop architecture`와 `past incident <증상>`을 검색합니다. 찾은 문서는 이름과 함께 인용합니다.
2. 5xx 추이와 시작 시각을 확인합니다.
```kusto
ContainerLogV2
| where TimeGenerated > ago(1h) and PodNamespace == "shop"
| extend m = parse_json(tostring(LogMessage))
| where isnotempty(m.status)
| summarize total=count(), errors=countif(toint(m.status) >= 500) by bin(TimeGenerated, 1m), service=tostring(m.service), release=tostring(m.release)
| order by TimeGenerated asc
```
3. 오류를 `m.error`, `m.release`별로 묶어 가장 많은 원인을 찾습니다.
4. 배포 이력을 비교합니다: `kubectl rollout history deployment/<이름> -n shop`, `kubectl get rs -n shop -o yaml`. ReplicaSet별로 달라진 환경 변수나 이미지를 찾습니다.
5. 오류 시작 시각과 배포 시각이 맞는지 확인합니다.
6. Application Insights `appi-shop`의 `dependencies`에서 실패한 호출의 `target`을 확인합니다. `QueryAppInsightsByResourceId`를 씁니다.
```kusto
dependencies
| where timestamp > ago(1h) and success == false
| summarize Failures = count(), FirstSeen = min(timestamp) by cloud_RoleName, target, resultCode, application_Version
```
7. 요청 수와 5xx를 `PlotAreaChartWithCorrelation`으로 그리고 배포 시각을 표시합니다.
8. 호출 대상 서비스와 Pod가 정상인지 확인해 다른 가설을 제외합니다.

되돌리기 방법은 명령으로 제안하고, 실행은 CI/CD 승인 절차로 넘깁니다.
