# AKS 워크로드 진단
1. `kubectl get pods -n <ns> -o wide`로 상태와 재시작 횟수를 확인합니다.
2. `kubectl describe pod`에서 `Last State`, `Reason`, `Exit Code`, 이벤트를 확인합니다.
3. `kubectl logs --previous`로 종료 직전 로그를 봅니다.
4. OOMKilled(137)이면 메모리 limit과 실제 사용량을 비교합니다. limit을 올리기 전에 메모리 누수 가능성도 적습니다.
5. 노드의 여유 자원을 확인합니다.
