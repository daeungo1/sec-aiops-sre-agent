# Slack 연동 절차

> **TL;DR**
> - **보고(Agent → Slack)**: SRE Agent의 관리형 Slack 커넥터를 씁니다. Slack 앱을 따로 등록하지 않고 포털에서 한 번 로그인합니다. 채널은 서버 쪽에서 고정합니다.
> - **질문(Slack → Agent)**: Logic App이 1분마다 채널을 읽어 `!aiops`로 시작하는 메시지를 HTTP trigger로 보냅니다. 답은 같은 스레드에 달립니다.
> - **현재 상태(2026-12-27):** Slack 로그인 2곳을 마치고 채널 보고와, 채널에 쓴 `!aiops` 질문이 스레드 답변으로 돌아오는 것까지 확인했습니다([시험 결과](test-results.md#slack-연동-시험)).

기준일: 2026-12-27

![구성도](images/architecture.svg)

## 1. 보고: Agent가 채널에 요약 올리기

1. Slack에서 채널 ID를 확인합니다(채널 정보 맨 아래, `C`로 시작).
2. 커넥터와 채널 고정 도구를 만듭니다.
   ```bash
   python scripts/deploy_agent.py -g "$RESOURCE_GROUP" -n sre-aiops-demo --only slack --slack-channel <채널 ID>
   ```
3. **사람이 할 일:** 포털의 **Connectors > Slack**(`views/extensions/connectors`)에서 로그인하고 권한을 승인합니다. 목록에 `Connected`로 보여도 로그인 전일 수 있습니다. 시험에서도 목록은 `Connected`인데 연결 API는 `Unauthenticated`였습니다. Slack을 눌러 설정 화면에서 확인하세요. **Sign in**을 눌러 상태가 `Connected`로 바뀌고 로그인한 이름이 보여야 끝난 것입니다. 이 화면에서 채널이 고정된 것(User-defined)도 보여 줄 수 있습니다.
4. 로그인한 뒤 6개 Agent에 Slack 도구와 보고 규칙을 넣습니다.
   ```bash
   python scripts/deploy_agent.py -g "$RESOURCE_GROUP" -n sre-aiops-demo --slack-channel <채널 ID>
   ```

알림, 예약 작업, HTTP trigger로 시작한 실행만 자동으로 올립니다. 대화에서는 요청할 때만 올립니다. 규칙은 [`agent/config/slack.yaml`](../agent/config/slack.yaml)에 있습니다. 이후 다시 배포할 때도 `--slack-channel`을 붙이세요. 빼면 Agent에서 Slack 도구가 빠집니다.

## 2. 질문: Slack에서 Agent에게 묻기

1. HTTP trigger `slack-question`의 URL을 포털 **Automation**에서 복사합니다. 위 4번을 실행하면 만들어집니다.
2. Logic App을 배포합니다. 처음에는 꺼진 상태입니다.
   ```bash
   az deployment group create -g "$RESOURCE_GROUP" -n aiops-slack -f infra/slack-inbound.bicep \
     -p slackChannel=<채널 ID> triggerUrl=<trigger URL> allowedUsers='["<Slack 사용자 ID>"]'
   ```
3. **사람이 할 일:** Azure Portal에서 API 연결 `slack-aiops-inbound`를 열어 Slack 로그인을 승인합니다.
4. Logic App `logic-aiops-slack-inbound`를 켭니다.
5. 채널에 `!aiops 최근 1시간 주문 오류율 알려줘`를 올립니다. 1분 안에 읽고, 분석이 끝나면 스레드에 답합니다.

## 알아 둘 점

| 항목 | 내용 |
| --- | --- |
| 글쓴이 | 커넥터는 로그인한 사람의 연결을 모든 Agent 사용자가 함께 씁니다. 운영에서는 전용 Slack 계정을 권장합니다. |
| 권한 | Logic App의 관리 ID는 이 Agent의 SRE Agent Standard User 역할만 갖습니다. Slack 사용자별 권한은 `allowedUsers`로만 구분합니다. |
| 지연 | 1분 간격으로 읽으므로 즉시 답하지 않습니다. 진행 상황도 표시하지 않습니다. |
| 승인 설정 | 커넥터 도구를 Ask로 두어도 Autonomous 실행에서는 자동 승인됩니다. 채널 고정이 더 확실한 제한입니다([문서](https://learn.microsoft.com/azure/sre-agent/managed-connectors)). |
| 채널 변경 | `--only slack --slack-channel <새 채널 ID>`로 다시 배포하고, Logic App의 `read_channel`에서 채널 ID를 바꿉니다. 같은 워크스페이스라면 다시 로그인하지 않아도 됩니다. |
| 상태 | 관리형 커넥터는 Preview입니다. |

운영에서 3초 안의 수신 응답, 진행 표시, 사용자별 권한 확인이 필요하면 Slack 앱과 Gateway(Container Apps)를 만들고 같은 HTTP trigger를 부릅니다. SRE Agent 자체의 Slack 연동은 제품팀에 제공 조건을 확인해야 합니다.
