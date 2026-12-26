# shop 서비스 구성 (Service architecture)
Keywords: shop architecture, service dependency, order-api, payment-api, recommend-api, recommend-model, HTTP 500, HTTP 429, logs

- 네임스페이스: `shop`(AKS). 모든 서비스는 8080 포트를 사용합니다.
- 주문 호출 순서: loadgen → order-api → payment-api
- 추천 호출 순서: modelgen → recommend-api → Foundry 모델 배포 `recommend-model`(키 없이 워크로드 ID로 인증)
- 로그: 표준 출력 JSON(`service`, `release`, `status`, `ms`, `error`) → Log Analytics `ContainerLogV2`
- 추적: Application Insights `appi-shop`(`requests`, `dependencies`). 서비스 이름은 `cloud_RoleName`, 버전은 `application_Version`
- 배포: 운영 변경은 GitHub Actions에서 승인을 받은 뒤 실행합니다. Agent는 직접 변경하지 않습니다.
- 데이터베이스: Azure Database for MySQL Flexible Server. shop 서비스와는 아직 연결되지 않았습니다.
