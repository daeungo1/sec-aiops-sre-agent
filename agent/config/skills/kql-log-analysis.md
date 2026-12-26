# KQL 로그 분석
- 항상 `TimeGenerated`로 기간을 제한합니다. 사용자가 정하지 않으면 최근 1시간입니다.
- 필요한 칼럼만 `project`하고, 원본 행 대신 `summarize` 결과를 봅니다. 원본은 최대 20행만 확인합니다.
- `ContainerLogV2`의 `LogMessage`는 `parse_json(tostring(LogMessage))`로 읽습니다.
- 오류율은 전체 건수와 함께 적습니다.
