# 과거 장애 (예시 데이터): inventory-sync OOMKilled
Keywords: past incident, OOMKilled, exit code 137, CrashLoopBackOff, pod restart, memory limit, AKS

Summary: The inventory-sync pod was OOMKilled (exit code 137) again and again because it loaded the whole month-end file into memory. The limit was 128Mi and it needed about 300MiB.

- 증상: `inventory-sync` Pod가 종료 코드 137로 반복 재시작
- 원인: 월말 파일을 한 번에 메모리에 올림. 메모리 limit 128Mi, 필요량 약 300MiB
- 임시 조치: limit을 512Mi로 상향
- 재발 방지: 파일을 나눠 읽도록 수정, 메모리 사용률 알림 추가
