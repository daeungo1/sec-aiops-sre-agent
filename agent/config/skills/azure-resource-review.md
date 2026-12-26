# Azure 자원 점검
0. `SearchMemory`로 `azure resource standard`를 검색해 허용 예외와 필수 태그를 확인하고, 판정에 문서 이름을 적습니다.
1. `az resource list -g <rg>`로 목록을 확인합니다.
2. 인터넷에 열린 규칙: `az network nsg list -g <rg>`에서 Inbound Allow이고 원본이 `*`, `Internet`, `0.0.0.0/0`인 규칙. NSG가 서브넷이나 NIC에 연결됐는지도 확인해 실제 노출과 잠재 위험을 구분합니다.
3. 쓰지 않는 디스크: `az disk list -g <rg>`에서 `diskState == 'Unattached'`.
4. 쓰지 않는 공용 IP: `az network public-ip list -g <rg>`에서 `ipConfiguration`과 `natGateway`가 없는 것.
5. 데이터베이스와 AKS: 공용 접근, HA, 백업 보존 기간, 버전 지원 종료일.
6. 권장 사항은 `learn-docs` 도구로 확인한 Microsoft Learn URL을 근거로 적습니다.

AKS가 만든 관리 자원은 따로 표시합니다.
