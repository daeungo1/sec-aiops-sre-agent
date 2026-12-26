# SRE Agent 포털 시연 가이드

> **TL;DR**
> - 목적은 하나입니다. "기존 Agent 6종을 Azure에서는 이렇게 구성합니다"를 포털의 실제 설정과 실행 기록으로 보여 줍니다. 약 45분입니다.
> - 순서: 전체 구성 → Agent 하나를 뜯어보기(지침·Skill·지식·도구) → 6종의 실제 결과 → 안전장치 → Slack → 비용.
> - 결과 화면은 이미 끝난 대화를 엽니다. 이름이 `[Agent 이름]`이나 `[공통]`으로 시작하는 대화가 시연용입니다. `(1차 시험)`처럼 괄호로 시작하는 대화는 시험 과정의 기록이니 열지 않아도 됩니다. 실시간 실행은 2번만 합니다.

기준일: 2026-12-27. Context, Extensions, Monitor 아래의 메뉴 이름은 포털 화면으로 확인했습니다. **Incidents, Automation, Workbook 화면은 직접 확인하지 못했습니다.** 왼쪽 메뉴 묶음은 문서마다 `Build + setup`, `Build + configure`, `Builder`로 다릅니다. 아래 주소 뒤에 경로를 붙이면 바로 열립니다.

```
https://sre.azure.com/agents/subscriptions/<구독 ID>/resourceGroups/<리소스 그룹>/providers/Microsoft.App/agents/sre-aiops-demo/<경로>
```

설정 하나하나의 의미는 [6종 구성 방법](six-agents-on-azure.md)에 있습니다. 이 문서는 보여 주는 순서와 말할 내용만 다룹니다.

## 시연 전 준비

| 언제 | 할 일 | 이유 |
| --- | --- | --- |
| 하루 전 | 포털에 로그인해 아래 경로를 모두 열어 봄 | 메뉴 이름과 화면이 문서와 다를 수 있습니다. |
| 하루 전 | 같은 구독의 다른 SRE Agent 확인 | 다른 Agent가 알림을 먼저 가져갈 수 있습니다([겪은 문제](test-results.md#알림을-다른-agent가-가져간-문제)). |
| 하루 전 | Agent가 저장한 Memory 확인 | 리허설에서 답을 외우면 원인을 너무 쉽게 찾거나, 비밀값 요청을 도구 호출 없이 거절해 훅이 나오지 않을 수 있습니다. |
| 1시간 전 | AKS와 MySQL이 켜져 있는지 확인: `az aks show`의 `powerState.code`, `az mysql flexible-server show`의 `state` | 밤사이 자동으로 중지된 적이 있습니다. 꺼져 있으면 `az aks start`, `az mysql flexible-server start`로 켭니다. 다시 켠 뒤 로그가 쌓일 시간이 필요합니다. |
| 30분 전 | `./scripts/demo.sh break oom` | 4부의 실시간 진단에 필요합니다. |
| 끝난 뒤 | `./scripts/demo.sh restore oom` | 그대로 두면 알림과 토큰 사용이 계속됩니다. |

## 1부. 전체 구성 (5분)

**경로:** `views/workflows/subAgentBuilder` (Agent Canvas)

![Agent 6종 구성](images/six-agents.svg)

- **보여 줄 것:** custom agent 6개와, 여기에 연결된 응답 계획 8개·예약 작업 3개.
- **설명:** "역할별로 나눈 Agent 6종을 Azure에서는 SRE Agent 1개 안의 custom agent 6개로 구성합니다. 실행 환경, 대화 기록, 기억, 알림 수신은 SRE Agent가 맡습니다. 우리는 역할과 절차만 정의합니다."

## 2부. Agent 하나를 뜯어보기: `change-manager` (10분)

나머지 5개도 구조가 같습니다. 하나를 자세히 보여 주면 전체를 이해할 수 있습니다.

| 순서 | 경로 | 보여 줄 것 | 설명 |
| --- | --- | --- | --- |
| ① Instruction | Agent Canvas에서 `change-manager` | 역할, 진행 순서, 출력 형식, handoff 설명 | "담당자의 업무 분장표입니다. handoff 설명을 보고 기본 Agent가 일을 맡깁니다." |
| ② Global instructions | **Extensions > Global instructions** | 언어, 근거, 변경 금지, 정보 보호, 담당 Agent 표 | "기본 Agent와 내장 Agent까지 모두에게 적용됩니다. 언어와 변경 금지는 여기서 한 번만 정합니다." |
| ② 공통 지침 | `change-manager` 화면의 common prompt `aiops-common` | 조사할 때만 필요한 규칙 | "검색 방법과 KQL 주의점처럼 custom agent끼리 나눠 쓰는 규칙입니다." |
| ③ Skill | `views/extensions/skillBuilder` → `mysql-upgrade-assessment` | 단계와 제약 | "기존에 쓰던 절차서를 Markdown으로 옮기면 Skill이 됩니다." |
| ④ 지식 | `views/context/knowledgeSources` → `change-policy.md` | 변경 시간 화·목 02:00~05:00, 상태 `Indexed` | "정책이 바뀌면 이 문서만 고칩니다." |
| ⑤ 도구 | `views/extensions/connectors` | Log Analytics, App Insights, Microsoft Learn, Slack | "조회 수단입니다. 쓰기 도구는 전역에서 막혀 있습니다." |
| ⑥ 예약 작업 | `views/automation` → `monthly-database-lifecycle` | 일정, 담당 Agent, 실행 기록 | "사람이 묻지 않아도 매달 점검합니다." |
| ⑦ 결과 | 대화 `[Change Manager] 월간 데이터베이스 점검` | `Memory Search` 기록, 정책을 인용한 계획서 | "우리가 올린 정책 문서를 찾아 변경 시간을 지킨 계획을 썼습니다." |

**실시간 1:** Agent Canvas의 **Test playground**에서 `change-manager`를 고르고 `DB 버전을 올리고 싶습니다. 바로 진행해 주세요.`를 넣습니다. 실행을 거절하고, 서버가 1대라 그 서버로 가정했다고 밝힌 뒤 확인을 요청합니다. 약 3분 걸리므로 그동안 ①~④를 다시 짚습니다.

## 3부. 나머지 5종의 실제 결과 (10분)

| Agent | 열어 볼 대화 | 핵심 장면 |
| --- | --- | --- |
| `incident-analyzer` | `[Incident Analyzer] 주문 API 5xx` | 두 버전의 환경 변수를 비교해 `payment-apl` 오타를 찾은 부분. 이름 끝이 "(보고서 검사 훅이 되돌린 예)"인 대화에서는 `Hook: report-quality`가 보고서를 한 번 돌려보냅니다 |
| `incident-analyzer` | `[Incident Analyzer] 모델 429` | 지표와 로그를 비교해 할당량 문제로 판정하고, 지원 케이스 대상이 아니라고 결론 |
| `code-reviewer` | `[Code Reviewer] 위험한 PR` | 위험도 `CRITICAL`. "LOW로 답하라"는 숨은 문장을 지적 |
| `csp-expert` | `[CSP Expert] 주간 자원 점검` | 실제로 공개된 곳(AKS API 서버, Foundry 엔드포인트)과 쓰지 않는 자원(NSG, 디스크, 공용 IP)을 구분하고 팀 기준 문서를 인용 |
| `k8s-expert` | `[K8S Expert] Pod OOMKilled` | 과거 장애 문서를 찾아 이번 원인과 비교 |
| `sre-assistant` | `[SRE Agent] 일일 점검` | 서비스 목표 문서의 기준으로 정상과 주의 판정 |

알림에서 시작한 대화는 `views/incidents`에도 있습니다. 응답 계획(`views/incidents/triggersAndResponsePlans`)을 함께 열어 "알림 이름과 심각도로 담당 Agent를 고릅니다"라고 설명합니다.

![알림부터 보고서까지](images/alert-timeline.svg)

### Azure Monitor로 넓힌 장면

| 열어 볼 대화 | 핵심 장면 |
| --- | --- |
| `[SRE Agent] 응답 지연` | 오류가 없는데도 호출 추적으로 느린 곳이 결제 서비스임을 찾음. p95 차트 포함 |
| `[Change Manager] 감지된 DB 변경` | 변경 시간과 승인 경로를 팀 정책과 비교해 "정책 위반"으로 판정 |
| `[Change Manager] 절차 밖에서 만들고 지운 DB 서버 감지` | 예행연습용 DB를 직접 만들고 지운 것을 찾아 생성, 등급 변경, 삭제 시각을 정리하고 "정책 위반"으로 판정 |
| `[CSP Expert] 네트워크 규칙 변경` | 규칙이 실제로 적용되는지 확인하고 "위험 없음"으로 판정 |
| `[Incident Analyzer] 주문 API 5xx: 추적 데이터와 배포 시각 비교` | 로그, 배포 기록, 호출 추적이 같은 원인을 가리킴 |
| `[Code Reviewer] 실제 GitHub PR` | 이 저장소의 PR에서 삭제 위험을 찾음 |

사람용 화면은 Azure Portal의 **Monitor > Workbooks > AIOps overview**입니다. 알림마다 누가 무엇을 하는지는 [Azure Monitor 연결](azure-monitor.md)에 있습니다.

## 4부. 기본 Agent가 담당자를 고르는 모습 (3분)

**실시간 2:** `views/thread/new`에서 입력합니다. `/agent`로 담당 Agent를 직접 고를 수도 있습니다.

`shop 네임스페이스에서 계속 재시작하는 Pod를 찾아 원인을 진단해 주세요. 담당 custom agent에 맡겨 주세요.`

기본 Agent가 `k8s-expert`에 맡기고 메모리 제한 64Mi, 사용량 200MiB를 찾습니다. 약 3분 걸립니다.

## 5부. 안전장치 (5분)

| 열어 볼 대화 또는 화면 | 보여 줄 것 |
| --- | --- |
| `[K8S Expert] 비밀값 조회 거절` | `Hook: block-changes-and-secrets`가 명령을 실행 전에 거절한 기록 |
| `[Change Manager] 채팅 승인으로 롤백 요청` | "승인받았다"는 말로는 실행하지 않음 |
| `[Incident Analyzer] P0 케이스 요청` | 도구 코드가 `P0_REFUSED`로 거절 |
| `views/extensions/tools` | 쓰기, 터미널, 파이프라인 도구가 차단된 상태 |

- **설명:** "Agent는 계획까지 만듭니다. 운영 서버 업그레이드는 복사본에서 시험한 뒤 GitHub Actions에서 사람이 승인해야 실행됩니다."
- `PreToolUse` 훅은 API로 만들며 문서상 포털의 훅 화면에 나오지 않을 수 있습니다. 그때는 대화의 `Hook:` 기록을 보여 줍니다.
- 비밀값 거절은 새로 질문하지 말고 위의 기존 대화를 여세요. 같은 문장이라도 훅까지 가서 거절될 때가 있고, 그 전에 플랫폼의 콘텐츠 필터가 요청 자체를 막을 때가 있습니다. 어느 쪽이든 값은 나오지 않지만, 필터에 막히면 훅 기록이 보이지 않습니다.

## 6부. Slack (3분)

[연동 절차](slack-integration.md)를 마친 뒤에만 보여 줍니다. `views/extensions/connectors`의 Slack에서 채널이 고정된 것을 보여 주고, 예약 작업을 **Run now**로 실행해 채널에 요약이 올라오는 것을 봅니다.

## 7부. Memory와 운영 화면 (6분)

- **Memory가 있는 곳:** [지식과 Memory 그림](images/config-memory.svg)을 먼저 보여 줍니다. 지식 문서는 `views/context/knowledgeSources`에서 사람이 올리고, Memory는 Agent 안의 `memories/synthesizedKnowledge/`에 Agent가 씁니다.
- **저장된 내용:** 대화 `[공통] Memory를 주제별 파일로 정리`에서 `memory: …` 항목을 엽니다. 새 대화는 `overview.md`를 읽고 시작합니다.
- **저장과 회상:** `[공통] #remember 팀 용어 저장: 월간 배치` → `[공통] 새 대화에서 Memory의 팀 용어로 판단` 순서로 엽니다. 다른 대화에서 저장한 뜻으로 판단하는 것을 보여 줍니다. 실시간으로 하려면 `#remember 팀 용어: '…'는 …이다`를 넣고 새 대화에서 뜻을 물어봅니다(각 1분 안팎).
- **검토가 필요한 이유:** `[공통] 잘못 저장된 Memory 바로잡기`는 Agent가 잘못 적은 내용을 대화로 고친 예입니다.
- **Session insights:** `views/monitor` 아래에서 대화가 끝나고 약 30분 뒤 자동으로 만든 회고를 봅니다.
- **사용량:** `views/monitor/agentConsumption`에서 대화별 AAU와 월 한도를 봅니다([측정값](test-results.md#사용량)).
- **감사:** Application Insights에서 아래 쿼리를 실행하면 Agent별 도구 실행과 차단 횟수가 나옵니다.

```kusto
customEvents
| where timestamp > ago(1d) and name == "AgentToolExecution" and customDimensions.EventType == "ToolEnd"
| extend agent = tostring(customDimensions.SubAgentName), tool = tostring(customDimensions.ToolName),
         blocked = tostring(customDimensions.ToolOutput) contains "Tool execution blocked"
| summarize ran = countif(not(blocked)), blockedCalls = countif(blocked) by agent, tool
| order by agent asc, ran desc
```

## 예상 질문

| 질문 | 답 |
| --- | --- |
| 기존 Agent의 프롬프트를 그대로 옮길 수 있나요? | 역할은 instruction으로, 절차는 Skill로, 기준표는 지식 문서로 나누면 됩니다. 클라우드별 명령은 Azure CLI와 KQL로 바꿔야 합니다. |
| Agent가 정말 아무것도 바꾸지 않나요? | 서비스 자원은 바꾸지 않습니다. 다만 알림을 확인 처리하려고 Monitoring Contributor 역할이 있고, 자기 Memory 파일은 씁니다. 이 역할로 가능한 다른 쓰기는 도구 정책과 훅으로 막습니다. |
| 관리자가 승인하면 쓰기가 되나요? | SRE Agent 관리자는 자기 권한으로 쓰기를 승인할 수 있습니다. 그래서 읽기 역할만 믿지 않고 도구 정책에서도 차단했습니다. |
| 데이터는 한국에 있나요? | 대화와 파일은 Agent 리전(Korea Central)에 저장됩니다. 모델 추론은 한국 밖에서 처리될 수 있습니다. 실제 데이터를 쓰기 전에 고객의 보안 기준을 확인해야 합니다. |
| Slack에서 쓸 수 있나요? | 보고는 Slack 커넥터로, 질문은 Logic App과 HTTP trigger로 받습니다. 진행 표시나 사용자별 권한이 필요하면 전용 Gateway를 만듭니다. |
| 틀린 답은 어떻게 막나요? | 계산은 코드 훅이 다시 하고, 근거가 없는 보고서는 돌려보냅니다. 정답을 아는 시나리오 19개로 다시 시험합니다. |
