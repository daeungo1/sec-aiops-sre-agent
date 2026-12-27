# 그림으로 보는 전체 아키텍처와 workflow

> **TL;DR**
> - 기존 AIOps Agent 6종은 **Azure SRE Agent 1개 안의 custom agent 6개**로 옮깁니다. 실행 환경, Memory, 알림 수신, 예약 실행은 SRE Agent가 제공합니다.
> - 모든 업무는 **시작 → 배정 → 준비 → 조사 → 검사 → 보고 → 변경과 학습**의 같은 순서로 진행됩니다. Agent마다 다른 것은 시작 조건과 Skill입니다.
> - Agent는 조회와 제안만 합니다. 실제 변경은 **사람이 승인한 뒤 GitHub Actions**가 실행합니다.

기준일: 2026-12-27. 그림의 구성은 시연용 Agent `sre-aiops-demo`에 적용한 상태입니다. 서비스와 데이터는 가상입니다.

## 1. 전체 아키텍처

![전체 아키텍처](images/architecture.svg)

| 번호 | 구성 요소 | 핵심 설명 | 자세히 |
| --- | --- | --- | --- |
| 1 | 시작 조건 | 알림, 정해진 시각, PR, Slack 질문, 포털 대화 중 하나로 시작합니다. | [Azure Monitor](azure-monitor.md), [Slack](slack-integration.md) |
| 2 | 담당 배정 | 알림은 **응답 계획**이 이름과 심각도로 배정합니다. 예약 작업과 PR은 담당이 미리 정해져 있습니다. 포털 대화와 Slack 질문은 **기본 Agent**가 내용을 보고 위임합니다. | [응답 계획](../agent/automations/incident-filters) |
| 3 | Custom agent 6개 | 분야마다 담당 1명이 있습니다. 필요한 Skill과 도구만 줍니다. | [Agent 6종 구성](six-agents-on-azure.md) |
| 4 | 판단 근거 | **지침**은 지킬 원칙, **Skill**은 일하는 순서, **지식 문서**는 팀 기준, **Memory**는 일하며 알게 된 사실입니다. | [SRE Agent 구성](sre-agent-configuration.md) |
| 5 | 통제와 검사 | 도구 정책과 실행 전 Hook이 쓰기 명령과 비밀값 조회를 막습니다. 답변 전 Hook 2개가 최종 보고서의 비율을 다시 계산하고 근거가 있는지 봅니다. | [통제 구조](sre-agent-configuration.md) |
| 6 | 조회 대상 | Azure CLI, kubectl, KQL, MCP로 읽습니다. 예외로 알림을 확인 처리하는 역할(Monitoring Contributor)이 있습니다. | [남은 보완점](test-results.md) |
| 7 | 결과와 변경 | 보고서는 포털 대화에, 요약은 Slack에 남습니다. 대화로 시작한 업무는 요청할 때만 Slack에 올립니다. 변경은 승인, 예행연습, 운영 승인을 거칩니다. 구현한 예제는 MySQL 업그레이드입니다. | [`mysql-upgrade.yml`](../.github/workflows/mysql-upgrade.yml) |

맨 아래 점선은 순환을 뜻합니다. 자원의 로그와 메트릭이 다시 알림이 되므로, 변경한 뒤의 상태도 같은 알림이 감시합니다.

## 2. 전체 workflow

![전체 workflow](images/workflow.svg)

| 단계 | 하는 일 | 쓰는 SRE Agent 기능 |
| --- | --- | --- |
| 1. 시작 | 신호를 받아 새 대화를 만듭니다. | 응답 계획, 예약 작업, HTTP trigger, 대화 |
| 2. 배정 | 담당 Agent를 정합니다. 여러 분야를 묻는 질문은 담당 여러 명에게 동시에 맡깁니다. | 응답 계획의 담당 Agent, 기본 Agent의 위임 |
| 3. 준비 | 지침과 Memory 요약을 읽고 팀 기준을 찾습니다. | Global instructions, 공통 지침, 역할 지침, Memory, 지식 문서 |
| 4. 조사 | Skill의 순서대로 가설을 확인하거나 제외합니다. 모든 도구 호출은 도구 정책을, Azure CLI와 kubectl 명령은 Hook까지 거칩니다. | Skill, Azure CLI, kubectl, KQL, MCP, 실행 전 Hook, 도구 정책 |
| 5. 검사 | 계산이 틀리거나 근거가 없으면 보고서를 돌려보냅니다. 비율 오류는 1번, 근거 부족은 최대 2번까지이고, 그 뒤에는 그대로 나갑니다. | Hook `report-numbers`, `report-quality` |
| 6. 보고 | 전체 보고서는 포털에 남습니다. Slack 요약은 5단계 검사 **전에** 올라가므로, 확정 내용은 포털 보고서로 확인합니다. | 대화 기록, Slack Connector |
| 7. 변경, 학습 | 사람이 변경 여부를 정합니다. 조사 중 새로 알게 된 사실은 Memory에 남아 다음 조사에 쓰입니다. | GitHub Actions 승인, Memory |

그림 아래의 실제 예는 [시험 S1](test-results.md#최종-구성으로-다시-시험)입니다. 알림부터 보고서 작성까지 2분 55초 걸렸습니다. 이전 조사 내용이 Memory에 있는 상태였으며, 처음 보는 장애로는 재지 않았습니다.

## 3. Agent 6종의 workflow

![Agent 6종의 workflow](images/agent-workflows.svg)

- **읽는 법:** 왼쪽에서 오른쪽으로 시작 조건, 조사 순서, 결과, 사람이 할 일입니다. 화살표 아래는 실제 Skill 이름입니다. 조사 순서는 핵심 네 단계만 줄여 적었습니다.
- **공통 부분:** 여섯 Agent 모두 같은 지침, Memory, Hook을 씁니다. 그래서 새 Agent를 추가할 때는 역할 지침, Skill, 시작 조건만 만들면 됩니다.
- **이름 주의:** 그림의 `SRE Agent(업무 지원)`는 기존 6종 중 하나이고, Azure 이름은 `sre-assistant`입니다. 제품 이름인 Azure SRE Agent와 다릅니다.

## 4. 포털에서 확인하기

| 보고 싶은 것 | 포털 위치 |
| --- | --- |
| 시작 조건과 배정 | Incidents > Triggers & response plans, Automation |
| Agent와 지침 | Agent Canvas, Extensions > Global instructions |
| Skill, 도구, 연결 | Extensions > Skills, Tools, Connectors |
| 지식 문서 | Context > Knowledge sources |
| 조사 과정과 Hook 실행 | 각 대화의 실행 기록 |

시연 순서와 설명 문구는 [포털 시연 가이드](portal-walkthrough.md)에 있습니다.
