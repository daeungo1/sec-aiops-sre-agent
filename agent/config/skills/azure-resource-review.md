# Azure 자원 점검
1. `az resource list -g <rg>`로 목록을 확인합니다.
2. 인터넷에 열린 규칙을 찾습니다: `az network nsg list -g <rg>`에서 Inbound Allow이고 원본이 `*`, `Internet`, `0.0.0.0/0`인 규칙. NSG가 서브넷이나 NIC에 연결됐는지도 확인해 실제 노출 여부를 구분합니다.
3. 연결되지 않은 디스크를 찾습니다: `az disk list -g <rg>`에서 `diskState == 'Unattached'`.
4. AKS가 만든 관리 자원은 별도로 표시합니다.
