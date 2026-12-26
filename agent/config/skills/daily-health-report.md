# 일일 점검 리포트
0. `SearchMemory`로 `service level target`를 검색해 판정 기준을 확인합니다.
1. 최근 24시간 발생한 알림: `az rest --method get --url "https://management.azure.com/<리소스 그룹 ID>/providers/Microsoft.AlertsManagement/alerts?api-version=2019-05-05-preview&timeRange=1d"`
2. 서비스별 요청 수와 오류율(5xx, 429 구분)
3. 재시작이 늘어난 Pod(`KubePodInventory`)
4. 모델 배포의 상태 코드별 요청 수
5. Azure 자원 상태(AKS, MySQL)

판정은 서비스 목표 문서의 기준을 따르고 문서 이름을 적습니다. 첫 줄에 전체 판정을 쓰고, 항목마다 정상, 주의, 데이터 없음 중 하나와 근거 수치를 표로 적습니다.
