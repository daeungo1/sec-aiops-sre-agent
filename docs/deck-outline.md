# 고객 소개 Deck 준비 자료

> **TL;DR**
> - 핵심 메시지: "Agent 6종의 역할을 Azure SRE Agent 1개로 옮길 수 있고, 변경 권한은 사람과 CI/CD에 남는다."
> - 46장입니다. 표지와 Agenda 2장, 개요 4장, 아키텍처 9장, 세부 구성 7장, 작동 원리 7장, 거버넌스와 실행 계획 7장, 부록 10장이며 이 가운데 5장이 Agenda 구분 페이지입니다. 화면 문구는 명사형이고, 발표자 노트에는 그대로 읽을 수 있는 구어체 스크립트가 있습니다. 본문과 앞쪽 부록(1~38번)을 읽으면 약 58분이고, SRE Agent 기능 소개 부록(39~46번)은 약 14분입니다. 기능 소개 부록은 필요한 장만 골라 쓰세요. 30분 발표라면 2, 5, 9, 10, 12, 13, 14, 15, 17, 20, 22, 24, 25, 31, 34, 35, 36번을 고르세요. 모든 시험 수치는 이 저장소의 [시험 결과](test-results.md)나 공식 문서에서 가져왔습니다.
> - 고객 이름, 내부 수치, 기존 PoC 결과는 이 공개 저장소에 적지 않습니다. 고객용 파일에서만 채우세요.

기준일: 2026-12-27

| # | 슬라이드 | 보여 줄 것 | 근거 |
| --- | --- | --- | --- |
| 1 | AIOps Agent 6종의 Azure 구성 방안 |  |  |
| 2 | **오늘의 Agenda** | Agenda 구분 페이지 |  |
| 3 | 운영팀의 공통 과제: 사후 대응과 반복 업무의 누적 | 네 가지 공통 과제와 반복 업무의 예 | 제품 소개 자료 |
| 4 | SRE Agent의 세 가지 활용과 6종 Agent의 위치 | 예방, 대응, 운영 자동화 | 제품 소개 자료 |
| 5 | 업무 접수에서 근거 기반 결과까지 | 입력, 추론, 결과 | 제품 소개 자료 |
| 6 | 고객의 업무 지식과 플랫폼 기능의 역할 분담 | 고객이 준비할 것과 제품이 제공하는 것 | 제품 소개 자료 |
| 7 | **아키텍처** | Agenda 구분 페이지 |  |
| 8 | Azure SRE Agent End-to-End 아키텍처 | 시작점, 엔진, 맥락, 통제 | 제품 소개 자료 |
| 9 | 기존 AIOps Agent 6종과 Azure 구성의 1:1 대응 | 역할, 설명, 시작 조건(예시) | [6종 구성 방법](six-agents-on-azure.md) |
| 10 | AIOps Agent 6종의 Azure 전체 아키텍처 | 시작 조건, SRE Agent, 조회 대상, 변경 경로의 개념 | 배포한 Bicep |
| 11 | 구성 요소 7개 영역의 연결 구조 | [architecture.svg](images/architecture.svg)와 같은 구조 | [아키텍처와 workflow](architecture-and-workflow.md) |
| 12 | 신호 접수부터 변경과 학습까지 7단계 | [workflow.svg](images/workflow.svg)와 같은 구조 | S1 |
| 13 | 7계층 공통 구조와 Azure 구성 | 계층별 역할, Azure 제품, 구성 상태 | [6종 구성 방법](six-agents-on-azure.md) |
| 14 | Slack 질문 1건의 5단계 처리 흐름 | 접수, 담당 선택, 병렬 조사, 종합 답변, 기억 저장 | [아키텍처와 workflow](architecture-and-workflow.md) |
| 15 | 기존 Agent 자산의 이관 대상과 작업 | 재사용, 설정, 신규 축적의 구분 | [6종 구성 방법](six-agents-on-azure.md) |
| 16 | **세부 구성** | Agenda 구분 페이지 |  |
| 17 | SRE Agent를 구성하는 8가지 요소 | 요소별 역할과 포털 위치 | [구성 그림](sre-agent-configuration.md) |
| 18 | Agent 판단에 쓰이는 6개 층의 맥락 | 6개 층과 읽는 시점 | [구성 그림](sre-agent-configuration.md) |
| 19 | Global instructions, 공통 지침, 역할 지침의 3단계 구분 | Global, 공통, 역할 지침 | [지침](sre-agent-configuration.md#3-지침-세-단계로-나누기) |
| 20 | Memory의 저장 위치와 작동 방식 | 네 가지 기억의 작성 주체와 위치 | [Memory](sre-agent-configuration.md#5-지식과-memory-어디에-저장되고-언제-읽나) |
| 21 | 6종 Agent의 Skill, 지식, 도구 배치 | Agent별 구성표 | `agent/config/` |
| 22 | 알림 이름과 심각도 기반의 담당 Agent 배정 | 알림 8종과 담당 | [Azure Monitor 연동](azure-monitor.md) |
| 23 | **작동 원리** | Agenda 구분 페이지 |  |
| 24 | 시작부터 보고까지 Agent가 맡는 6단계의 판단 로직 | 공통 작동 원리와 분기 | [실행 순서](sre-agent-configuration.md#6-한-번-실행될-때-일어나는-일) |
| 25 | 장애 원인 분석의 작동 흐름 | 시간 순서와 핵심 5단계 진단 | S1 |
| 26 | 자원 진단과 지연 분석의 작동 흐름 | K8S Expert, SRE Agent | S2, S17 |
| 27 | 변경 감지와 변경 계획의 작동 흐름 | 사후 판정과 사전 계획 | S7, S8, S18 |
| 28 | PR 리뷰의 작동 흐름 | 6단계와 판정 로직 | [실제 PR 리뷰](test-results.md#실제-pr-리뷰) |
| 29 | 자원 점검과 정기 업무의 작동 흐름 | 주간 점검, 변경 점검, 예약 3개 | S10, S14, S16, S19 |
| 30 | **거버넌스와 실행 계획** | Agenda 구분 페이지 |  |
| 31 | 모든 작업을 둘러싼 다층 통제 | 통제 5개 층 | S4, S13 |
| 32 | 기능별 제품 상태와 적용 기준 | 현재 적용, Preview, 출시 예정 | 제품 소개 자료 |
| 33 | 인프라와 동일한 방식의 Agent 구성 관리 | 저장소 구조와 추가 절차 | 이 저장소 |
| 34 | 실제 Azure 환경의 19개 시나리오 검증 | 결과, 보완책, 한계 | [시험 결과](test-results.md) |
| 35 | SRE Agent 1개의 월 상시 운영 비용 | 4 AAU × 730시간 × 공개 단가 | [사용량](test-results.md#사용량) |
| 36 | 가이드 repo 기반의 PoC와 Prod 진행 | 가이드 repo 전달, PoC, Prod의 3단계와 CSA 지원 | 이 저장소 |
| 37 | 부록: Agent 6종의 질문과 요청 예시 | Agent별 질문 1개, 요청 1개 | 포털 대화로 확인 |
| 38 | 부록: PR 병합 시 Agent 자동 반영 워크플로 | 동작 순서, 사전 설정, 워크플로 예시 | [`deploy-agent.yml`](../.github/workflows/deploy-agent.yml), [시험 결과](test-results.md#pr-병합-후-자동-반영-시험) |
| 39 | 부록: Microsoft Ignite 2026 신규 기능 10종 | 업무 현장 연결, 클라우드와 Agent 확장, 신원과 데이터 보호. Slack 연동은 Private Preview, 나머지는 Public Preview | [Ignite 2026 발표](https://techcommunity.microsoft.com/blog/appsonazureblog/what%E2%80%99s-new-in-azure-sre-agent-at-microsoft-ignite-2026/4573607) |
| 40 | 부록: Azure, AWS, GCP를 잇는 통합 장애 조사 | 클라우드별 인증, 도구, 범위, 상태 | [AWS 커넥터](https://sre.azure.com/docs/capabilities/aws-connector), [GCP 커넥터](https://sre.azure.com/docs/capabilities/gcp-connector) |
| 41 | 부록: A2A 기반의 Agent 간 협업 | 양방향 호출, 읽기 전용 접수, Preview 제약 | [Agent to Agent](https://sre.azure.com/docs/capabilities/agent-to-agent) |
| 42 | 부록: 온프레미스 자원과 로그의 연결 방법 | 사설 네트워크, 사내 MCP 서버, Azure Arc | [네트워크 연동](https://learn.microsoft.com/azure/sre-agent/network-integration), [하이브리드 구성](https://techcommunity.microsoft.com/blog/appsonazureblog/azure-sre-agent-works-for-hybrid-on-premises-environments/4580108) |
| 43 | 부록: Live Reports: 대화로 만드는 최신 운영 보고서 | 만드는 순서, 반복 업무 6종과 지표 예시 | [Live Reports](https://learn.microsoft.com/azure/sre-agent/live-reports) |
| 44 | 부록: 실행 환경 분리와 자격 증명 보호 | 도구 실행 순서, 아웃바운드 네트워크 3가지, 작업 기록 | [보안 개요](https://learn.microsoft.com/azure/sre-agent/security-overview), [작업 기록](https://learn.microsoft.com/azure/sre-agent/audit-agent-actions) |
| 45 | 부록: 기존 기업 보안 체계로의 통합 관리 | Entra Agent ID, Agent 365, Defender와 Purview, 고객 관리형 키 | [Agent ID](https://learn.microsoft.com/azure/sre-agent/agent-identity), [고객 관리형 키](https://sre.azure.com/docs/tutorials/agent-config/configure-customer-managed-keys) |
| 46 | 부록: 공개된 도입 효과와 체험 조건 | 공개 고객 사례 3건, Microsoft 내부 활용, 상시 요금 면제 조건 | [InEight](https://www.microsoft.com/en/customers/story/27531-ineight-technology-azure), [Provation](https://www.microsoft.com/en/customers/story/27674-provation-software-azure), [Zafin](https://techcommunity.microsoft.com/blog/appsonazureblog/a-paradigm-shift-in-cloud-operations-with-azure-sre-agent/4533244), [Microsoft 활용](https://techcommunity.microsoft.com/blog/azureinfrastructureblog/advancing-agentic-operations-on-azure-at-ignite-2026/4573831), [요금](https://learn.microsoft.com/azure/sre-agent/pricing-billing) |

## 기존 Agent와 Azure 구성 요소의 대응

| 역할 | Azure에서의 구성 | 이 저장소에서 확인한 것 |
| --- | --- | --- |
| Incident Analyzer | custom agent + Azure Monitor 응답 계획 + Investigation record | 알림에서 원인 보고서까지 자동 진행 |
| Change Manager | custom agent + 변경 정책 문서 + 월간 예약 작업 + GitHub Actions 승인 | 정책의 변경 시간을 지킨 계획서, 실행 거절 |
| Code Reviewer | custom agent + HTTP trigger | PR diff 리뷰, 숨은 지시문 대응 |
| CSP Expert | custom agent + 조회 전용 `az` + 주간 예약 작업 | 보안 노출과 유휴 자원 점검 |
| K8S Expert | custom agent + 조회 전용 `kubectl` + OOM 응답 계획 | 재시작 원인 진단 |
| SRE Agent | custom agent + KQL + 매일 예약 작업 | 자연어 로그 분석, 일일 보고 |

## PoC 중 정할 것

Deck에는 넣지 않은 참고 목록입니다. PoC를 진행하면서 필요할 때 확인하세요.

1. **데이터 처리 위치:** 대화와 파일은 Agent 리전에 저장되지만 모델 추론은 한국 밖에서 처리될 수 있습니다. 보안 부서 확인이 필요합니다.
2. **알림 담당 범위:** 한 구독에 SRE Agent를 여러 개 두면 알림을 나눠 가질 수 있습니다. Agent마다 담당 리소스 그룹을 나누고 권한도 그 범위로 제한해야 합니다.
3. **대화 채널:** Slack 커넥터와 Logic App으로 시작할지, 진행 표시와 사용자별 권한까지 있는 Gateway를 만들지 정합니다([연동 절차](slack-integration.md)).
4. **승인자:** GitHub `production` 환경의 승인자와 SRE Agent 관리자를 누구로 할지 정합니다.
5. **지원 케이스:** 실제 접수를 허용할지, 초안까지만 만들지 정합니다. 이 저장소는 초안까지입니다.
6. **방화벽 허용 목록:** Agent의 IP로 접근을 제한하는 시스템이 있으면 2027-01-01 전에 새 대역을 추가해야 합니다([확인 방법](azure-monitor.md#고객-환경에-넣을-때)).
7. **월 사용량 한도:** 이 예제는 5,000 AAU로 제한했습니다.

## 말할 때 주의할 표현

| 피할 표현 | 바꿀 표현 | 이유 |
| --- | --- | --- |
| 완전한 읽기 전용입니다 | 서비스 자원을 바꾸는 명령은 막혀 있습니다 | 알림 확인용 Monitoring Contributor 역할에 모니터링 설정 쓰기 권한이 들어 있습니다. 도구 정책과 훅으로 막습니다. |
| 자동으로 복구합니다 | 원인과 되돌리는 방법을 제안합니다 | 이 구성은 변경을 실행하지 않습니다. |
| MTTR을 ○분으로 줄입니다 | 시험에서 알림부터 원인 보고까지 2분 25초~5분 37초 걸렸습니다 | 가상 서비스 결과이고, 이전 조사 내용이 Memory에 있었습니다. 고객 환경에서 따로 재야 합니다. |
| 30일 무료입니다 | 조건을 충족하면 30일 동안 상시 요금이 면제됩니다 | 기존에 SRE Agent를 쓴 고객은 해당하지 않을 수 있고, 사용량 요금은 나옵니다. |
