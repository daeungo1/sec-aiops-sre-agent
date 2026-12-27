# sec-aiops-sre-agent

> **TL;DR**
> - 운영팀이 쓰는 AIOps Agent 6종을 [Azure SRE Agent](https://learn.microsoft.com/azure/sre-agent/overview) **1개**와 custom agent 6개로 구성한 예제입니다. 서비스 이름과 데이터는 모두 가상입니다.
> - 스크립트 2개로 배포합니다. 장애와 변경 6종을 일부러 일으켜 알림부터 원인 보고서까지 실제로 확인할 수 있습니다.
> - Agent는 조회와 제안만 합니다. 실제 변경은 GitHub Actions에서 사람이 승인한 뒤 실행합니다.
> - 지우지 않으면 Agent 상시 요금만 월 약 2,920 AAU가 나옵니다. 시험이 끝나면 [정리](#정리)하세요.

## 전체 아키텍처

![전체 아키텍처](docs/images/architecture.svg)

왼쪽의 신호가 들어오면 담당 Agent가 배정되고, 오른쪽 자원을 조회해 원인과 근거를 보고합니다. 변경은 사람이 승인한 뒤 GitHub Actions가 실행합니다.

## 전체 workflow

![전체 workflow](docs/images/workflow.svg)

번호별 설명과 Agent 6종 각각의 workflow는 **[그림으로 보는 전체 아키텍처와 workflow](docs/architecture-and-workflow.md)**에 있습니다.

Agent마다 무엇을 어떻게 설정했는지는 **[Agent 6종 구성 방법](docs/six-agents-on-azure.md)**에서, 기능별 역할과 저장 위치는 **[그림으로 보는 SRE Agent 구성](docs/sre-agent-configuration.md)**에서 설명합니다.

## Agent 6종

| Agent | 하는 일 | Skill | 시작 방법 |
| --- | --- | --- | --- |
| `incident-analyzer` | 장애 원인 분석, 모델 이슈 판정, 지원 케이스 초안 | `incident-rca`, `model-issue-triage` | 알림(5xx, 모델 429, Azure 자원 상태), 대화 |
| `change-manager` | 변경 계획서 작성, 감지된 변경의 정책 준수 판정 | `mysql-upgrade-assessment`, `change-detection-review` | 알림(DB·AKS 변경), 매월 예약 작업, 대화 |
| `code-reviewer` | 인프라 PR 리뷰 | `iac-pr-review` | HTTP trigger(PR), 대화 |
| `csp-expert` | Azure 보안 노출과 유휴 자원 점검 | `azure-resource-review` | 알림(네트워크 변경), 매주 예약 작업, 대화 |
| `k8s-expert` | AKS 워크로드 진단 | `aks-workload-diagnosis` | 알림(OOMKilled, 노드 메모리), 대화 |
| `sre-assistant` | 자연어 로그 분석, 응답 지연 분석, 일일 점검 보고 | `kql-log-analysis`, `latency-analysis`, `daily-health-report` | 알림(응답 지연), 매일 예약 작업, 대화 |

## 문서

| 문서 | 내용 |
| --- | --- |
| [그림으로 보는 전체 아키텍처와 workflow](docs/architecture-and-workflow.md) | 전체 구조, 7단계 흐름, Agent 6종의 workflow를 그림 3장으로 설명. **처음이라면 여기부터** |
| [그림으로 보는 SRE Agent 구성](docs/sre-agent-configuration.md) | 지침, Skill, 지식, Memory, 도구, 통제가 어디에 있고 어떻게 연결되는지 그림 6장으로 설명 |
| [Agent 6종 구성 방법](docs/six-agents-on-azure.md) | 기존 Agent의 역할을 instruction, Skill, 지식, 시작 조건으로 옮기는 방법 |
| [포털 시연 가이드](docs/portal-walkthrough.md) | SRE Agent 포털에서 하나씩 보여 주는 순서와 설명 문구 |
| [Azure Monitor 연동](docs/azure-monitor.md) | 알림 8종, 추적, 감사 로그를 Agent에 연결하는 방법과 넓히는 순서 |
| [Slack 연동 절차](docs/slack-integration.md) | 채널에 보고 올리기와 Slack에서 질문하기 |
| [시험 결과](docs/test-results.md) | 시나리오 19개의 실제 결과, 소요 시간, 사용량, 발견한 문제 |
| [초안에서 바꾼 것](docs/changes-from-draft.md) | 무엇을 왜 바꿨는지 |
| [Deck 준비 자료](docs/deck-outline.md) | 고객 소개 자료의 장별 메시지와 근거 |

## 배포

필요한 것: Bash, Azure CLI, `kubectl`, `kubelogin`, Python 3.10 이상, 배포할 리소스 그룹의 Contributor와 User Access Administrator 역할(그룹을 새로 만들려면 구독의 Contributor도 필요).

```bash
export SUBSCRIPTION_ID=<구독 ID> RESOURCE_GROUP=rg-sec-aiops-sre-agent LOCATION=koreacentral
az login && az account set --subscription "$SUBSCRIPTION_ID"
python -m pip install pyyaml pytest

./scripts/deploy-workload.sh          # AKS, MySQL, Foundry, Log Analytics, Application Insights, 알림 8종, 가상 서비스

# 위 스크립트가 마지막 줄에 이름을 채운 명령을 출력합니다. 그대로 실행하세요.
az deployment group create -g "$RESOURCE_GROUP" -n aiops-sre-agent -f infra/sre-agent.bicep -p aksName=... workspaceName=...

python scripts/deploy_agent.py -g "$RESOURCE_GROUP" -n sre-aiops-demo   # Agent, Skill, 지식, Hook, 응답 계획, 예약 작업
```

`deploy_agent.py`는 여러 번 실행해도 됩니다. 일부만 바꿨다면 `--only skills agents`처럼 종류를 지정합니다. Slack을 쓰려면 `--slack-channel <채널 ID>`를 붙입니다.

> **구독에 다른 SRE Agent가 있다면 먼저 확인하세요.** 구독 전체에 Monitoring Contributor 권한을 가진 Agent는 이 데모의 알림도 먼저 확인 처리할 수 있습니다. 그러면 이 Agent에는 조사 스레드가 생기지 않습니다. [시험에서 실제로 겪은 문제](docs/test-results.md#알림을-다른-agent가-가져간-문제)입니다.

## 장애 재현

```bash
./scripts/demo.sh break order     # 잘못된 결제 주소로 1.1.0 배포 → HTTP 500
./scripts/demo.sh break oom       # 메모리 64Mi 제한에 200MiB 사용 → OOMKilled
./scripts/demo.sh break model     # 모델 배포 할당량을 넘는 요청 → HTTP 429
./scripts/demo.sh break slow      # 결제 응답 1.2초 지연 → 오류 없이 p95만 상승
./scripts/demo.sh break change    # DB 백업 보존 기간 변경 → 변경 정책 위반 감지
./scripts/demo.sh break network   # 쓰지 않는 NSG에 내부 대역 규칙 추가 → 노출 여부 판정
./scripts/demo.sh restore order   # 나머지도 같은 방법으로 복구
```

## 시험

```bash
python -m pytest tests/unit                                                    # Azure 없이 설정·도구·훅 검사
python tests/e2e/run.py -g "$RESOURCE_GROUP" -n sre-aiops-demo S6 S7 S10       # 실제 Agent로 시나리오 실행
```

시나리오와 판정 기준은 [`tests/e2e/scenarios.yaml`](tests/e2e/scenarios.yaml)에 있습니다. `setup`이 있는 시나리오는 해당 장애를 먼저 일으켜야 합니다. 실행기는 답변 내용과 함께, 기대한 도구가 실제로 실행됐는지와 금지한 도구가 실행되지 않았는지를 App Insights 기록으로 확인합니다.

## GitHub Actions 연결

비밀번호를 저장하지 않고 OIDC로 로그인합니다. 관리 ID는 작업마다 따로 있고 리소스 그룹 안에 만들어집니다. PR 리뷰용은 Agent 호출만, MySQL 업그레이드용은 이 리소스 그룹의 MySQL 서버만 다룹니다. Agent 배포용은 이 Agent 1개의 관리자입니다.

```bash
# 최근에 만든 저장소는 OIDC subject에 숫자 ID가 들어갑니다. 예전 저장소는 owner/name을 그대로 씁니다.
SUBJECT=$(gh api repos/<owner>/<name> --jq '"\(.owner.login)@\(.owner.id)/\(.name)@\(.id)"')
az deployment group create -g "$RESOURCE_GROUP" -n aiops-github -f infra/github-oidc.bicep -p repository="$SUBJECT" --query properties.outputs
```

1. 출력된 `reviewClientId`를 저장소 secret `AZURE_CLIENT_ID`로, 테넌트 ID와 `pr-review` trigger URL을 `AZURE_TENANT_ID`, `SRE_AGENT_TRIGGER_URL`로 등록하고 변수 `PR_REVIEW_ENABLED=true`를 만듭니다.
2. 환경 `rehearsal`과 `production`을 만들어 `main` 브랜치만 허용합니다. 두 환경 모두 승인자를 지정합니다. `rehearsal`의 신원도 이 리소스 그룹의 DB 서버를 지울 수 있기 때문입니다.
3. 두 환경에 `upgradeClientId`를 `AZURE_CLIENT_ID`로, `AZURE_TENANT_ID`와 `AZURE_SUBSCRIPTION_ID`도 등록합니다.

운영에서는 예행연습용 리소스 그룹과 관리 ID를 따로 두세요. 이 예제는 두 환경이 같은 관리 ID를 씁니다.

### PR을 합치면 Agent에 자동 반영

[`deploy-agent.yml`](.github/workflows/deploy-agent.yml)은 `agent/config/`나 `agent/tool-permissions.json`이 `main`에서 바뀌면 Skill, 공통 지침, Agent, 전역 설정을 Agent에 반영합니다.

1. 환경 `sre-agent`를 만들어 `main` 브랜치만 허용합니다. **ID를 만들기 전에 먼저 합니다.** 이 제한이 없으면 다른 브랜치에서 워크플로를 고쳐 승인 없이 배포할 수 있습니다.
2. 위 배포 명령에 `allowAgentDeploy=true`를 더해 배포용 ID를 만듭니다.
3. 환경 `sre-agent`에 secret `AZURE_CLIENT_ID`(출력된 `deployClientId`), `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `SLACK_CHANNEL_ID`와 변수 `RESOURCE_GROUP`, `AGENT_NAME`을 등록합니다.
4. 여러 사람이 쓰는 저장소라면 `main`에 승인 없이 합치지 못하도록 브랜치 보호를 켭니다. 이 데모 저장소는 쓰는 사람이 한 명이라 켜지 않았습니다.

이름이 같은 항목을 바꾸기만 하고 지우지는 않습니다. 저장소에서 뺀 항목은 포털에서 지웁니다. 포털에서 직접 고친 내용은 다음 배포 때 저장소 내용으로 바뀝니다.

## 폴더

```
agent/      Agent 지침, Skill, 도구, 훅, 응답 계획, 예약 작업, 지식 문서, 도구 정책, Slack 규칙
infra/      Bicep: 시험용 자원, Azure Monitor 알림, SRE Agent, GitHub 로그인, Slack 질문을 받는 Logic App
k8s/        가상 서비스 shop과 장애 재현 파일
samples/    리뷰 시험용 PR diff(위험한 것, 안전한 것)
scripts/    배포와 장애 재현
tests/      단위 테스트와 E2E 시나리오
.github/    CI, PR 리뷰 요청, 승인 후 MySQL 업그레이드
```

## 이번 범위에 없는 것

- **다른 변경의 자동화:** 승인 후 실행하는 예제는 MySQL 업그레이드 하나입니다. Kubernetes 롤백 같은 변경은 고객의 배포 파이프라인을 씁니다.
- **원본 MySQL 서버의 업그레이드:** 되돌릴 수 없어 실행하지 않았습니다. 복원한 사본에서 같은 명령으로 8.4까지 올려 봤습니다. `mysql-upgrade.yml` 워크플로 전체는 아직 실행하지 않았습니다.
- **실제 지원 케이스 접수:** `PrepareSupportCase`는 초안만 만들고 접수하지 않습니다. 기존 케이스 목록도 예시 데이터입니다.

## 정리

AKS, MySQL, 공용 IP, 디스크, SRE Agent는 쓰지 않아도 요금이 나옵니다. SRE Agent는 중지해도 상시 요금이 계속되며, 삭제해야 멈춥니다([요금 문서](https://learn.microsoft.com/azure/sre-agent/pricing-billing)).

```bash
az group delete --subscription "$SUBSCRIPTION_ID" -n "$RESOURCE_GROUP"
```

삭제한 Foundry 계정 이름은 48시간 동안 다시 쓸 수 없습니다. 같은 리소스 그룹 이름으로 그 안에 다시 배포하려면 계정을 완전히 삭제하세요.

```bash
az cognitiveservices account list-deleted --query "[].name" -o tsv
az cognitiveservices account purge -g "$RESOURCE_GROUP" -l "$LOCATION" -n <위에서 나온 이름>
```
