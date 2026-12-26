# Azure 자원 기준 (Azure resource standard)
Keywords: azure resource standard, IaC review, NSG, public access, tag, container image, unused disk, public IP

예시 기준입니다. 고객 환경에서는 팀의 실제 기준으로 바꿉니다.

| 항목 | 기준 |
| --- | --- |
| 네트워크 | 인터넷(`*`, `0.0.0.0/0`)에서 관리 포트(22, 3389)와 DB 포트를 열지 않음 |
| 컨테이너 | `latest` 태그 금지. `resources.requests`, `resources.limits`, `readinessProbe` 필수 |
| 비밀값 | 코드와 매니페스트에 적지 않음. 관리 ID를 우선 사용 |
| 태그 | 모든 자원에 `purpose` 태그 필수 |
| 유휴 자원 | 연결되지 않은 디스크와 공용 IP는 14일 안에 삭제하거나 이유를 태그로 남김 |
| 데이터베이스 | 운영은 백업 보존 14일 이상, 고가용성 사용. 시험 환경은 예외 |
