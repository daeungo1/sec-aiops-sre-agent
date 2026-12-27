# 그림으로 보는 SRE Agent 구성

> **TL;DR**
> - SRE Agent는 **지침**(어떻게 행동할지), **Skill**(어떤 순서로 일할지), **지식과 Memory**(무엇을 참고할지), **도구**(무엇으로 확인할지), **시작 조건**(언제 일할지), **통제**(무엇을 막을지)를 조합해 만듭니다.
> - 모든 Agent에 적용할 원칙은 **Global instructions**에 한 번만 적습니다. 반드시 막아야 하는 일은 지침에 맡기지 말고 **도구 정책과 Hook**으로 막습니다.
> - 팀이 정한 기준은 **지식 문서**에, Agent가 일하다 알게 된 사실은 **Memory**에 둡니다.

기준일: 2026-12-26. 모든 설정은 시연용 Agent `sre-aiops-demo`에 적용돼 있습니다. Agent 6종 각각의 구성은 [Agent 6종 구성 방법](six-agents-on-azure.md)에 있습니다.

## 1. 전체 지도

![SRE Agent 구성 지도](images/config-map.svg)

| 번호 | 기능 | 하는 일 | 포털 위치 | 저장소 파일 |
| --- | --- | --- | --- | --- |
| 1 | Global instructions | 모든 Agent의 공통 원칙 | Extensions > Global instructions | `agent/config/global-instructions.md` |
| 2 | Custom agent | 업무별 담당자와 역할 지침 | Agent Canvas | `agent/config/subagents/` |
| 2 | 공통 지침(common prompt) | 연결한 custom agent의 조사 규칙 | custom agent 편집 화면 | `agent/config/common-prompts/` |
| 3 | Skill | 업무 절차서 | Extensions > Skills, Skill builder | `agent/config/skills/` |
| 4 | 지식 문서 | 팀 기준과 과거 장애 | Context > Knowledge sources | `agent/data/` |
| 5 | Memory | Agent가 스스로 적는 환경 지식 | 대화 기록의 `memory:` 항목 | 대화로 생성([요청문](../agent/config/memory-seed.md)) |
| 6 | Tool과 Connector | 조회 수단과 외부 연결 | Extensions > Tools, Connectors | `agent/config/tools/`, `agent/config/connectors/` |
| 7 | 도구 정책 | 쓰는 도구와 막는 도구 | Extensions > Tools > Advanced permissions | `agent/tool-permissions.json` |
| 7 | Hook | 명령 차단과 답변 검사 | Extensions > Hooks | `agent/config/hooks/` |
| 8 | 응답 계획 | 알림을 담당 Agent에 배정 | Incidents > Triggers & response plans | `agent/automations/incident-filters/` |
| 9 | 예약 작업 | 정해진 시각에 시작 | Automation | `agent/automations/scheduled-tasks/` |
| 10 | HTTP trigger | 외부 시스템이 호출 | Automation | `agent/automations/http-triggers/` |

- 왼쪽 메뉴 이름(Context, Extensions, Monitor 아래)은 2026-12-27 포털 화면으로 확인했습니다. Incidents와 Automation은 공식 문서를 따랐습니다. 바로 가는 주소는 [포털 시연 가이드](portal-walkthrough.md)에 있습니다.
- 실행 전 Hook(`block-changes-and-secrets`)은 API로 만들며 포털 Hook 목록에 나오지 않습니다. 대화 기록의 `Hook:` 줄에서 확인합니다.
- Slack은 채널에 로그인한 뒤 켭니다([연동 절차](slack-integration.md)).

## 2. 어디에 무엇을 넣을까

![내용별 구성 위치](images/config-choose.svg)

기존 Agent의 프롬프트를 옮길 때도 이 표로 나누면 됩니다. 긴 프롬프트 하나를 그대로 붙여 넣으면 기준이 바뀔 때마다 Agent 6개를 모두 고쳐야 합니다.

## 3. 지침: 세 단계로 나누기

![지침의 적용 범위](images/config-instructions.svg)

- **Global instructions:** 기본 Agent, 내장 Agent, custom agent에 모두 적용됩니다. 여기에는 언어, 근거 표시, 변경 금지, 정보 보호, 업무별 담당 표, Memory에 저장할 기준만 적었습니다.
- **공통 지침:** 연결한 custom agent에만 적용됩니다. 영어로 검색하기, KQL에서 피할 이름, 조회 범위처럼 조사할 때만 필요한 규칙입니다.
- **역할 지침:** Agent 하나에만 적용됩니다. 담당 범위와 보고서 형식을 적습니다.

**확인한 결과:** 영어로 질문해도 한국어로 답했고, 기본 Agent는 Pod 재시작 질문을 직접 조사하지 않고 `k8s-expert`에 맡겼습니다([시험 기록](test-results.md#global-instructions와-memory-시험)).

> **주의:** Global instructions와 도구 정책은 API에서 같은 객체(`globalSettings`)에 들어 있고, 저장하면 전체가 바뀝니다. 하나만 보내면 나머지가 지워집니다. `scripts/deploy_agent.py`는 현재 값을 읽어 둘을 함께 저장한 뒤 다시 읽어 확인합니다.

## 4. Skill: 필요할 때만 펼치는 절차서

Agent는 평소에 Skill의 이름과 설명만 알고 있다가, 상황에 맞는 Skill만 열어 읽습니다. 그래서 절차를 자세히 적어도 다른 업무의 답변에 영향을 주지 않습니다.

- 설명(`description`)에는 **언제 쓰는지**를 적습니다. Agent는 이 문장을 보고 고릅니다.
- 본문에는 순서, 실행할 명령, 판단 기준을 적습니다. 기준값은 적지 않고 지식 문서 이름을 적습니다.
- 이 저장소에는 10개가 있습니다. Agent별로 쓰는 Skill은 [README 표](../README.md#agent-6종)에 있습니다.

## 5. 지식과 Memory: 어디에 저장되고 언제 읽나

![지식과 Memory](images/config-memory.svg)

Memory의 실제 위치는 Agent 안의 `memories/synthesizedKnowledge/` 폴더입니다. 파일을 직접 올리는 화면은 없고, 대화로 요청하거나 Agent가 조사하면서 씁니다.

```text
memories/synthesizedKnowledge/
├── overview.md          매 대화를 시작할 때 자동으로 읽음(약 2,000자). 상세 파일의 목차
├── team.md              담당 Agent, 팀 용어
├── architecture.md      호출 관계
├── logs.md              로그 테이블과 칼럼
├── deployment.md        버전 확인, 롤백 흔적
├── auth.md              조회 가능한 범위
├── debugging.md         증상별 조사 순서
├── azure-resources.md   자원 점검 방법
└── queries/             실행해 본 KQL
```

| 하고 싶은 일 | 대화에 입력할 문장 |
| --- | --- |
| 구조를 갖춰 저장 | `이 내용을 Memory에 저장해 주세요: …` |
| 사실 하나 저장 | `#remember 팀 용어: '월간 배치'는 report-worker가 돌리는 월간 리포트 작업이다` |
| 저장한 내용 찾기 | `#retrieve 월간 배치` |
| 저장한 내용 지우기 | `#forget 월간 배치` |
| 전체 확인 | `Memory 폴더의 파일을 모두 보여 주세요` |

운영하면서 배운 점은 세 가지입니다.

1. **정책 값을 Memory에 복사하지 않습니다.** 문서가 바뀌면 Memory에는 예전 값이 남습니다. 문서 이름만 적게 했습니다.
2. **Agent가 틀린 사실을 저장할 수 있습니다.** 검색 결과가 0건이었을 뿐인데 "문서가 없다"고 적은 적이 있습니다. 한 달에 한 번은 전체 내용을 확인하세요.
3. **공식 문서와 조금 다르게 저장됐습니다.** 문서는 `#remember`를 별도 기억 저장소라고 설명하지만, 이번 시험에서는 `team.md`에 기록됐습니다.

## 6. 한 번 실행될 때 일어나는 일

![실행 순서](images/config-run.svg)

6단계에서 Hook이 답변을 돌려보내면 Agent는 5단계로 돌아가 부족한 근거를 찾고 보고서를 다시 씁니다. 비율 오류는 1번, 근거 부족은 최대 2번까지 돌려보내며, 그 뒤에는 답변이 그대로 나갑니다. 따라서 이 검사는 품질을 높이는 장치이지 보증은 아닙니다.

## 7. 통제: 지침과 잠금장치의 차이

![통제 구조](images/config-control.svg)

지침은 모델이 읽고 따르는 글이므로 드물게 어길 수 있습니다. 그래서 운영 변경은 도구 정책, 실행 전 Hook, Azure 권한으로 막고, 비밀값 조회는 실행 전 Hook과 Azure 권한으로 막았습니다.

## 8. 고치고 배포하기

```bash
python scripts/deploy_agent.py --check                                          # 파일 문법 확인
python scripts/deploy_agent.py -g <리소스 그룹> -n <Agent 이름> --only settings   # Global instructions와 도구 정책
python scripts/deploy_agent.py -g <리소스 그룹> -n <Agent 이름> --only skills agents
```

> **주의:** Slack을 연결한 뒤에는 `--slack-channel <채널 ID>`를 항상 붙입니다. 빼고 실행하면 Agent 6개에서 Slack 도구가 빠집니다.

포털에서 먼저 시험한 뒤 파일로 옮기고 PR로 바꾸면 변경 이력이 Git에 남습니다. PR을 `main`에 합치면 [워크플로](../README.md#pr을-합치면-agent에-자동-반영)가 Skill과 지침을 Agent에 반영합니다. Memory만 예외입니다. 파일로 배포하지 않고 [요청문](../agent/config/memory-seed.md)을 대화에 붙여 넣어 만듭니다. 새 Agent용(직접 조회해서 채움)과 이미 쓰던 Agent용(기존 내용을 정리) 두 가지가 있습니다.

공식 문서: [Memory와 지식](https://learn.microsoft.com/azure/sre-agent/memory) · [Custom agent](https://learn.microsoft.com/azure/sre-agent/sub-agents) · [Skill](https://learn.microsoft.com/azure/sre-agent/skills) · [Tool과 Skill 상속](https://learn.microsoft.com/azure/sre-agent/default-agent-override-info) · [도구 정책](https://learn.microsoft.com/azure/sre-agent/tool-access-policies) · [Hook](https://learn.microsoft.com/azure/sre-agent/agent-hooks)
