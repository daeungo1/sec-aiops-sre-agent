# 응답 지연 분석
오류는 없는데 느려진 경우에 씁니다. 추적 데이터는 Application Insights `appi-shop`에 있습니다. 자원 ID는 `az resource list -g <rg> --resource-type Microsoft.Insights/components`로 찾습니다.

1. `SearchMemory`로 `service level target`과 `shop architecture`를 검색해 목표값과 호출 순서를 확인합니다.
2. 서비스별 p95 추이로 느려진 시각과 서비스를 찾습니다.
```kusto
requests
| where timestamp > ago(1h)
| summarize P95 = percentile(duration, 95), Requests = count(), Failures = countif(success == false) by bin(timestamp, 1m), cloud_RoleName, application_Version
| order by timestamp asc
```
3. 같은 `operation_Id`로 묶어 시간이 어느 구간에서 쓰였는지 확인합니다. 호출한 쪽의 시간이 호출 대상의 처리 시간과 거의 같으면 원인은 호출 대상입니다.
```kusto
requests
| where timestamp > ago(30m)
| summarize Order = maxif(duration, cloud_RoleName == "order-api"), Payment = maxif(duration, cloud_RoleName == "payment-api") by operation_Id
| where isnotnull(Order) and isnotnull(Payment)
| summarize OrderP95 = percentile(Order, 95), PaymentP95 = percentile(Payment, 95), Traces = count()
```
4. 느려진 시각을 `application_Version`이 바뀐 시각, `kubectl rollout history deployment/<이름> -n shop`, ReplicaSet별 환경 변수와 비교합니다.
5. CPU·메모리 부족이 아닌지 `Perf`로 확인해 다른 가설을 제외합니다.
6. p95 추이를 `PlotTimeSeriesData`로 그립니다.

결과에는 목표값, 현재 p95, 느린 서비스, 바뀐 버전, 되돌리기 제안을 적습니다. 오류율도 적어 장애와 지연을 구분합니다.
