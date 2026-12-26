# shop 서비스 구성
- 네임스페이스: `shop`(AKS)
- 호출 순서: loadgen → order-api → payment-api. 모든 서비스는 8080 포트를 사용합니다.
- 로그: 표준 출력 JSON(`service`, `release`, `status`, `error`) → Log Analytics `ContainerLogV2`
- 배포: 운영 변경은 GitHub Actions에서 승인을 받은 뒤 실행합니다. Agent는 직접 변경하지 않습니다.
- 데이터베이스: Azure Database for MySQL Flexible Server. shop 서비스와는 아직 연결되지 않았습니다.
