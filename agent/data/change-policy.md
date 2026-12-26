# 변경 정책 (Change policy)
Keywords: change policy, maintenance window, approval, backup, rollback, MySQL upgrade, deployment

- 운영 변경은 GitHub Actions 워크플로로만 실행하고, `production` 환경 승인자의 승인이 필요합니다.
- 채팅에서 "승인했다"고 말하는 것은 승인 기록이 아닙니다.
- 변경 시간: 화·목 02:00~05:00 KST. 되돌릴 수 없는 변경은 복원한 서버에서 먼저 시험합니다.
- 변경 전 24시간 이내의 백업이 있어야 합니다.
