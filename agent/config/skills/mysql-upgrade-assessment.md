# MySQL 8.0 → 8.4 업그레이드 영향 분석
## 확인할 정보
서버 이름을 모르면 추측하지 않습니다. `az mysql flexible-server list -g <rg>`로 후보를 보여주고 어느 서버인지 묻습니다.

후보가 한 대뿐이면 그 서버라고 가정했다는 점을 첫 줄에 밝히고 확인을 요청합니다.

## 단계
0. **팀 기준**: `SearchMemory`로 `change policy maintenance window backup`을 검색해 변경 시간, 백업, 승인 조건을 확인하고 계획서에 문서 이름과 함께 적습니다. 부하가 낮아 보여도 정책의 변경 시간을 벗어나지 않습니다.
1. **현재 상태**: `az mysql flexible-server show -g <rg> -n <서버>`로 버전, SKU, HA, 백업 보존 기간, 네트워크, 유지보수 시간을 확인합니다.
2. **복제본**: `az mysql flexible-server replica list`. 복제본이 있으면 주 서버보다 먼저 업그레이드합니다.
3. **서버 매개변수**: `az mysql flexible-server parameter list`에서 `source == 'user-override'`인 항목과 아래 항목을 봅니다.
   - `default_authentication_plugin`: MySQL 8.4에서 없어진 변수입니다. Azure는 8.4에서도 `mysql_native_password`를 계속 지원하므로 기존 계정은 로그인됩니다. 새 계정의 기본값은 `caching_sha2_password`이고 전환을 권장합니다([버전 정책](https://learn.microsoft.com/azure/mysql/concepts-version-policy)). MySQL 원본 문서와 다르므로 Azure 문서를 따릅니다.
   - `sql_mode`: `NO_AUTO_CREATE_USER`, `NO_FIELD_OPTIONS`, `NO_KEY_OPTIONS`, `NO_TABLE_OPTIONS`가 있으면 제거해야 합니다.
4. **부하**: 최근 24시간 `cpu_percent`, `active_connections` 지표로 정책의 변경 시간 안에서 부하가 낮은 시간을 고릅니다.
5. **공식 문서**: 제약과 지원 종료일은 `learn-docs` 도구로 Microsoft Learn에서 확인하고 URL을 적습니다.

## 알아야 할 제약
- Azure의 MySQL 8.0 표준 지원은 2027-01-31에 끝나고, 2027-02-01부터 유료 Extended Support가 자동으로 적용됩니다(같은 문서).
- 업그레이드 요청에 다른 속성 변경이 섞이면 실패합니다. 태그를 바꾸는 Azure Policy(Modify)가 있는지 확인합니다.
- 메이저 업그레이드는 성공하면 되돌릴 수 없습니다. 되돌리려면 업그레이드 전 백업을 새 서버로 복원합니다.
- Burstable 등급은 바로 업그레이드할 수 없습니다. 포털은 General Purpose로 자동 전환하지만 Azure CLI는 거절합니다. 워크플로가 등급을 먼저 올리므로, 바뀐 등급의 비용과 작업 뒤 되돌릴지를 계획서에 적습니다.
- 복원한 서버에서 먼저 업그레이드와 응용 프로그램 시험을 합니다.
- 계정 인증 방식, XA 트랜잭션, 스키마 호환성은 DB에 접속해야 알 수 있습니다. "미확인"으로 남기고 MySQL Shell의 `util.checkForServerUpgrade()`로 확인하도록 적습니다.

## 승인 요청
실행은 GitHub Actions `mysql-upgrade` 워크플로가 하고, `production` 환경의 승인자가 승인해야 진행됩니다. Agent는 승인 요청에 넣을 내용까지만 작성합니다.
