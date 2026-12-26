# MySQL 업그레이드 영향 분석
1. `az mysql flexible-server show`로 버전, SKU, HA, 백업 보존 기간, 네트워크를 확인합니다.
2. `az mysql flexible-server replica list`로 복제본을 확인합니다. 복제본이 있으면 먼저 업그레이드합니다.
3. `az mysql flexible-server parameter list`에서 기본값과 다른 항목(`source == 'user-override'`)을 찾습니다.
4. 유지보수 시간을 확인합니다. 마이너 버전은 플랫폼이 유지보수 시간에 적용하며 특정 버전을 고를 수 없습니다.
5. 메이저 업그레이드는 되돌릴 수 없습니다. 복원한 서버에서 먼저 검증하고, 되돌리기는 백업 시점 복원으로 안내합니다.
6. 계정 인증 플러그인 등 DB에 접속해야 아는 항목은 "미확인"으로 남기고 확인 방법(MySQL Shell upgrade checker)을 적습니다.
