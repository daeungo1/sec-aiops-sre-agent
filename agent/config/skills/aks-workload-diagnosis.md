# AKS 워크로드 진단
1. `kubectl get pods -n <ns> -o wide`로 상태와 재시작 횟수를 확인합니다.
2. `kubectl describe pod`에서 `Last State`, `Reason`, `Exit Code`, 이벤트를 확인합니다.
3. `kubectl logs --previous`로 종료 직전 로그를 봅니다.
4. OOMKilled(137)이면 메모리 limit과 실제 사용량을 비교합니다. limit을 올리기 전에 메모리 누수 가능성도 적습니다.
5. 노드의 여유 자원은 아래 KQL로 확인합니다. `kubectl top nodes`, `kubectl get nodes`, `kubectl describe node`는 쓰지 않습니다. 이 Agent의 권한 밖이라 관리자 승인을 기다리며 조사가 멈춥니다.
   ```kusto
   Perf
   | where TimeGenerated > ago(15m) and ObjectName == "K8SNode"
   | where CounterName in ("memoryAllocatableBytes", "memoryWorkingSetBytes", "cpuAllocatableNanoCores", "cpuUsageNanoCores")
   | summarize Average = avg(CounterValue) by Computer, CounterName
   ```
6. `SearchMemory`로 `past incident OOMKilled memory limit`처럼 짧은 증상만 넣어 과거 장애를 찾습니다. 자원 이름을 길게 넣으면 잘 찾지 못합니다. 찾으면 문서 이름, 당시 원인과 재발 방지책을 이번 경우와 비교합니다.
