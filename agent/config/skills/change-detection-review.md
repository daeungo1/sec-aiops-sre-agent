# 감지된 변경 검토
활동 로그 알림으로 시작합니다. 변경을 되돌리지 않고, 정책에 맞는 변경인지 판정합니다.

1. `SearchMemory`로 `change policy`를 검색해 변경 시간과 승인 조건을 확인합니다.
2. 활동 로그에서 변경을 찾습니다.
   `az monitor activity-log list -g <rg> --offset 2h --query "[?category.value=='Administrative' && status.value=='Succeeded'].{time:eventTimestamp, operation:operationName.value, resource:resourceId, actorType:claims.idtyp}" -o json`
3. 대상 자원의 현재 구성을 조회합니다. 이전 값과 새 값은 Resource Graph 변경 기록에서 찾습니다: `az graph query -q "resourcechanges | where resourceGroup =~ '<rg>' | extend t=todatetime(properties.changeAttributes.timestamp) | where t > ago(2h) | project t, properties.targetResourceId, properties.changes"`. 없으면 미확인으로 적습니다. 추측하지 않습니다.
4. 변경 시각을 KST로 바꿔 변경 시간 안인지 판정합니다.
5. 사람이 한 변경인지, 파이프라인(서비스 주체)이 한 변경인지 구분합니다. 변경한 사람의 이름과 이메일은 보고서에 적지 않습니다.
6. 변경 뒤 관련 알림이나 오류가 늘었는지 확인합니다.

첫 줄에 **정책 준수 / 정책 위반 / 판정 불가** 중 하나를 적습니다. 정책 위반이면 사후 승인 요청 문구를 함께 씁니다.
