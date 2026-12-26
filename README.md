# sec-aiops-sre-agent

운영팀이 쓰는 AIOps Agent 6종을 [Azure SRE Agent](https://learn.microsoft.com/azure/sre-agent/overview) 1개로 구성하고 실제 장애 시나리오로 시험하는 예제입니다. 서비스 이름과 데이터는 모두 가상입니다.

| Agent | 하는 일 | Skill |
| --- | --- | --- |
| `incident-analyzer` | 장애 원인 분석, 모델 이슈 확인 | `incident-rca`, `model-issue-triage` |
| `change-manager` | 변경 영향 분석과 계획서 작성 | `mysql-upgrade-assessment` |
| `code-reviewer` | 인프라 PR 리뷰 | `iac-pr-review` |
| `csp-expert` | Azure 자원 점검 | `azure-resource-review` |
| `k8s-expert` | AKS 워크로드 진단 | `aks-workload-diagnosis` |
| `sre-assistant` | 로그 분석, 정기 점검 리포트 | `kql-log-analysis`, `daily-health-report` |

## 구성

```
agent/    Agent 6종의 Instruction, Skill, Hook, Python tool, 자동 실행 설정
infra/    시험용 자원(AKS, MySQL, Log Analytics, 알림)
k8s/      가상 쇼핑 서비스와 장애 재현 파일
scripts/  배포 스크립트
tests/    단위 테스트와 E2E 시나리오
```

Agent에는 읽기 권한만 주고, 쓰기 명령과 비밀값 조회는 도구 정책과 Hook에서 모두 막습니다.

## 배포

Azure CLI, Bicep, jq, Python 3(PyYAML)이 필요합니다. 구독에 역할을 할당할 수 있는 권한도 있어야 합니다.

```bash
git clone --depth 1 https://github.com/microsoft/sre-agent ../sre-agent
export SUBSCRIPTION_ID=<구독 ID> RESOURCE_GROUP=rg-sec-aiops-sre-agent LOCATION=koreacentral
export SRE_TEMPLATES=$PWD/../sre-agent/sreagent-templates
./scripts/deploy-workload.sh
./scripts/deploy-agent.sh
```

## 시험

```bash
python3 -m pytest tests/unit
```

E2E 시나리오와 판정 기준은 [`tests/e2e/scenarios.yaml`](tests/e2e/scenarios.yaml)에 있습니다.

## 정리

AKS, MySQL, SRE Agent는 쓰지 않아도 요금이 나옵니다. 시험이 끝나면 리소스 그룹을 삭제하세요.

```bash
az group delete -n "$RESOURCE_GROUP"
```
