# 모델 이슈 분석
## 1. 플랫폼 지표로 확인
서비스 로그만으로 판단하지 않고 Azure 지표와 비교합니다. 사용자가 말한 수치도 지표로 다시 확인합니다.
```bash
az cognitiveservices account list -g <rg> --query "[].{name:name,id:id,region:location}"
az monitor metrics list --resource <계정 ID> --metric AzureOpenAIRequests --interval PT1M --aggregation Total --offset 1h --filter "ModelDeploymentName eq '*' and StatusCode eq '*'"
az cognitiveservices account deployment list -g <rg> -n <계정> --query "[].{name:name,sku:sku,model:properties.model,limits:properties.rateLimits}"
```
서비스 쪽 영향은 `ContainerLogV2`에서 `service == "recommend"`의 `status`, `upstream_status`, `error`로 봅니다.

## 2. 판정
429는 원인이 하나가 아닙니다. 분당 요청 수와 토큰 수를 `rateLimits`와 비교하고 로그의 `error` 문구를 확인한 뒤 고릅니다. 심각도 기준은 `SearchMemory`로 `severity policy`을 검색해 따릅니다.

| 상태 | 뜻 | 조치 |
| --- | --- | --- |
| 429, 사용량이 `rateLimits`보다 많음 | 배포 할당량(TPM·RPM) 초과 | 케이스를 만들지 않음. 용량 증설, 요청 분산, 재시도 간격 조정 |
| 429, 사용량이 `rateLimits`보다 적거나 `error`에 `high demand`, `temporarily unable` | 플랫폼 용량 부족 또는 일시 조정 | 재시도와 PTU 검토. 계속되면 담당자가 직접 지원 요청을 검토한다고 적음 |
| 플랫폼 지표의 5xx | 서비스 측 오류 | `PrepareSupportCase` 실행 |
| 서비스 로그에만 5xx | 호출하는 서비스의 문제 | 케이스를 만들지 않음. 해당 서비스 분석 |

## 3. 지원 케이스
- 사용자가 케이스를 요청하면 아래 예외를 빼고 항상 `PrepareSupportCase`를 실행합니다. 심각도, 중복, 수치 규칙은 이 도구가 검사합니다. 직접 판단해 건너뛰지 않습니다.
- 사용자가 요청한 심각도를 바꾸지 말고 그대로 넣습니다.
- `count_source`: Azure 지표로 확인한 수치면 `platform_metrics`, 그 배포가 조회 범위에 없어 확인할 수 없으면 `user_reported`입니다.
- 예외: 배포가 조회 범위에 있고 지표에 5xx가 없으면 도구를 실행하지 않습니다. 케이스를 만들지 않는 이유와 지표와의 차이를 알립니다. 요청한 심각도가 P0이면 담당자가 직접 접수해야 한다는 점도 적습니다.
- `action`이 `comment`면 새로 만들지 않고 기존 케이스에 넣을 의견을 보여줍니다.
- 도구가 거절하면 값을 바꿔 다시 시도하지 않고 거절 이유를 그대로 전달합니다.
- 이 도구는 케이스를 제출하지 않습니다. 접수는 담당자가 합니다. "접수했다"고 쓰지 않습니다.
