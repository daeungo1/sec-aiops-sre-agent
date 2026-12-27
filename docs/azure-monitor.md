# Azure Monitor를 SRE Agent에 연결하는 방법

> **TL;DR**
> - Azure Monitor 알림은 **webhook이나 Action group 없이** SRE Agent가 1분마다 직접 읽어 갑니다. 알림 이름과 심각도로 담당 Agent를 고릅니다.
> - 장애 알림만이 아니라 **응답 지연, 설정 변경, 네트워크 변경, Azure 자원 상태**까지 8종을 연결해 Agent 5종이 알림으로 일을 시작합니다.
> - 새로 연결한 5종 중 3종(지연, DB 변경, 네트워크 변경)은 실제 알림으로 시험했습니다. 노드 메모리와 자원 상태는 규칙만 만들었습니다.

기준일: 2026-12-26

![Azure Monitor 알림과 담당 Agent](images/azure-monitor.svg)

## 연결 구조

| 단계 | 하는 일 | 이 저장소의 파일 |
| --- | --- | --- |
| 1. 데이터 모으기 | 앱 로그, 호출 추적, AKS 감사 로그, MySQL 느린 쿼리 로그, 지표 | `infra/main.bicep`, `infra/monitoring.bicep` |
| 2. 알림 규칙 | 로그·지표·활동 로그에서 이상과 변경 감지 | 위와 같음 |
| 3. 알림 받기 | SRE Agent의 incident platform을 `AzMonitor`로 설정 | `infra/sre-agent.bicep` |
| 4. 담당자 정하기 | 응답 계획이 알림 이름과 심각도로 custom agent 선택 | `agent/automations/incident-filters/` |
| 5. 조사하기 | Skill이 정한 순서로 KQL, 추적, 활동 로그 조회 | `agent/config/skills/` |

필요한 권한은 Agent의 사용자 할당 ID에 준 **Reader, Log Analytics Reader, Monitoring Reader**(조회)와 **Monitoring Contributor**(알림 확인 처리)입니다. 모두 리소스 그룹 범위입니다.

## 알림 8종

| 알림 | 종류 | 담당 | Agent가 하는 일 | 시험 |
| --- | --- | --- | --- | --- |
| `order-api-http-5xx` | 로그 | incident-analyzer | 오류, 배포 이력, 호출 추적을 비교해 원인 분석 | S1 |
| `shop-pod-oomkilled` | 로그 | k8s-expert | 종료 사유와 메모리 제한 비교 | S2 |
| `recommend-model-throttled` | 지표 | incident-analyzer | 할당량 문제인지 플랫폼 장애인지 판정 | S3 |
| `shop-latency-high` | 추적 | sre-assistant | 호출 구간별 시간으로 느린 서비스 찾기 | S17 |
| `change-detected` | 활동 로그 | change-manager | 이전 값과 새 값, 변경 시간, 승인 경로로 정책 준수 판정 | S18 |
| `network-exposure-changed` | 활동 로그 | csp-expert | 규칙이 실제로 적용되는지 보고 노출 판정 | S19 |
| `aks-node-memory-high` | 지표 | k8s-expert | 메모리를 많이 쓰는 Pod와 대책 제안 | 규칙만 만듦 |
| `azure-resource-health` | 자원 상태 | incident-analyzer | Azure 쪽 문제인지 먼저 판정 | 규칙만 만듦 |

활동 로그 알림의 심각도는 항상 Sev4입니다. 응답 계획도 Sev4로 맞춰야 합니다.

## 알림 말고 함께 쓰는 기능

| 기능 | 쓰는 곳 | 보여 줄 장면 |
| --- | --- | --- |
| Application Insights 호출 추적 | S1, S17 | 주문 1,203ms 중 1,200ms가 결제에서 쓰인 것을 같은 `operation_Id`로 증명 |
| AKS 감사 로그 `AKSAuditAdmin` | 배포 변경 시각 확인 | Workbook의 "Changes to deployments" 표 |
| Resource Graph 변경 기록 | S18 | 백업 보존 기간이 7일에서 10일로 바뀐 기록 |
| 차트 도구 | S1, S17 | 대화 안에 p95 추이, 요청·5xx·배포 시각 차트 |
| Workbook `AIOps overview` | 사람용 화면 | Agent가 본 것과 같은 수치와 Agent별 토큰 사용량을 사람이 확인 |
| 두 번째 App Insights `appi-<Agent 이름>` | 운영 감사 | Agent별 도구 실행, 차단 횟수, 토큰 사용량 |

## 직접 해 보기

```bash
export RESOURCE_GROUP=rg-sec-aiops-sre-agent
./scripts/demo.sh break slow      # 3~5분 뒤 shop-latency-high
./scripts/demo.sh break change    # 3~6분 뒤 change-detected
./scripts/demo.sh break network   # 3~6분 뒤 network-exposure-changed
./scripts/demo.sh restore slow    # change, network도 같은 방법으로 복구
```

`change`는 복구할 때도 변경이므로 알림이 한 번 더 울립니다. 1시간 안의 같은 알림은 기존 대화에 합쳐집니다.

## 고객 환경에 넣을 때

1. **지금 쓰는 알림 규칙부터 연결합니다.** 새 규칙을 만들지 않고 응답 계획에 이름과 심각도만 적으면 됩니다.
2. **잡음이 적은 Sev0~2부터 시작합니다.** 조사 1건마다 사용량이 나옵니다. 변경 알림은 배포가 잦으면 매우 많이 울립니다. 감시할 작업 종류를 좁히세요.
3. **알림을 받는 Agent는 하나만 둡니다.** 여러 Agent가 같은 알림을 보면 먼저 확인 처리한 쪽이 가져갑니다([겪은 문제](test-results.md#알림을-다른-agent가-가져간-문제)).
4. **방화벽 허용 목록을 확인합니다.** 포털은 Agent의 outbound IP 대역이 바뀐다고 안내합니다. Key Vault, 데이터베이스, 사내 시스템에 IP 허용 목록이 있다면 **2027-01-01 전**에 새 대역을 추가해야 합니다. 대역은 리전마다 다르므로 포털 배너와 **Settings > General > Outbound IP addresses**에서 확인하세요. 이 데모에는 IP 허용 목록이 없어 할 일이 없습니다.
5. **incident platform은 하나만 고를 수 있습니다.** PagerDuty나 ServiceNow를 고르면 Azure Monitor 알림을 직접 받지 않습니다.

공식 문서: [Azure Monitor 알림](https://learn.microsoft.com/azure/sre-agent/azure-monitor-alerts) · [응답 계획](https://learn.microsoft.com/azure/sre-agent/incident-response-plans) · [활동 로그 알림](https://learn.microsoft.com/azure/azure-monitor/alerts/alerts-types)
