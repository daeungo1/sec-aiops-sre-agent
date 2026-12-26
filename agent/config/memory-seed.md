# Memory 만들기 요청문

포털 대화에 붙여 넣는 글입니다. 상황에 맞는 첫 문장을 고르고, 그 아래에 "공통 내용"을 이어 붙입니다.

**새 Agent(Memory가 비어 있음):** 시연 Agent에서는 실행해 보지 않았습니다.

> 이 리소스 그룹을 조회만 해서 Memory(`memories/synthesizedKnowledge/`)를 아래 구조로 만들어 주세요. 지식 문서를 먼저 읽고, Azure CLI, kubectl, KQL로 직접 확인한 사실만 적습니다. 확인하지 못한 항목은 "미확인"으로 남깁니다.

**이미 쓰던 Agent:** 시연 Agent에 사용했습니다.

> Memory(`memories/synthesizedKnowledge/`)를 아래 구조로 정리해 주세요. 이미 확인한 사실과 쿼리는 버리지 말고 맞는 파일로 옮깁니다. 새로 조사하지는 마세요.

## 공통 내용

| 파일 | 담을 내용 |
| --- | --- |
| `overview.md` | 매 대화에 읽는 첫 화면. 1,800자 이내. 서비스 한 줄 요약, 호출 관계, 첫 조회, 상세 파일 링크 |
| `team.md` | 업무별 담당 Agent, 기준 문서 이름 |
| `architecture.md` | 구성 요소와 호출 흐름, 장애가 번지는 방향 |
| `logs.md` | 로그와 추적 테이블, 칼럼, 수집 지연, 알림 규칙 8개의 이름과 유형 |
| `deployment.md` | 실행 중 버전 확인, 배포와 롤백 흔적 확인 |
| `auth.md` | 조회할 수 있는 범위, 권한이나 훅 때문에 막히는 조회와 대신 쓸 방법 |
| `debugging.md` | 증상별 조사 순서(주문 5xx, 응답 지연, 모델 429, Pod 재시작, 네트워크 노출)와 실패했던 조회 |
| `azure-resources.md` | 자원 점검 순서, 조회할 때 주의할 점 |
| `queries/order-5xx.md`, `queries/latency.md`, `queries/pod-restart.md` | 실행해 본 KQL |

규칙:
1. 정책과 목표값(변경 시간, 오류율, 보존 기간 등)은 숫자를 적지 말고 원본 문서 이름만 적습니다: `change-policy.md`, `service-level-targets.md`, `azure-resource-standard.md`, `shop-architecture.md`, `past-incident-inventory-oom.md`, `severity-policy.md`. 이 문서들은 SearchMemory에서 영어 검색어로 찾습니다.
2. 점검할 때마다 달라지는 결과(지금 붙어 있는 규칙, 미사용 자원 목록, 건수)는 지웁니다. 점검 방법만 남깁니다.
3. 자원을 누가 왜 만들었는지 추측한 표현(planted, demo, 시연용, probe 등)은 지우고 중립적으로 씁니다.
4. 구독 ID와 workspace ID는 적지 않습니다. 이름으로 찾는 명령만 적습니다.
5. 본문은 한국어로 쓰고, 각 파일 첫 줄에 언제 읽는지 한 문장으로 적습니다.
6. 쓰지 않게 된 파일은 지울 수 없으므로 안내 한 줄만 남기고, 다른 파일에 있는 링크를 고칩니다.

끝나면 파일별 글자 수와 역할을 표로 알려 주세요.
