import datetime

# Fixed rules live in code so that the model cannot skip them.
SEVERITY = {"P1": "critical", "P2": "moderate", "P3": "minimal", "P4": "minimal",
            "CRITICAL": "critical", "MODERATE": "moderate", "MINIMAL": "minimal"}
SOURCE = {"platform_metrics": "Azure 지표로 확인", "user_reported": "요청자가 알려준 값, 지표 미확인"}
REFUSED = {"P0", "HIGHESTCRITICALIMPACT"}

# Sample register for the demo. Replace open_cases() with a read-only call to
# GET /subscriptions/{id}/providers/Microsoft.Support/supportTickets?$filter=Status eq 'Open' in a real setup.
SAMPLE_OPEN_CASES = [
    {"case_id": "SAMPLE-0001", "key": "chat-model|koreacentral|503", "severity": "moderate", "opened": "2026-12-20T02:10:00Z"},
]


def open_cases():
    return SAMPLE_OPEN_CASES


def utc(text):
    for layout in ("%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.datetime.strptime(text, layout)
        except ValueError:
            pass


def main(model_deployment: str, region: str, http_status: int, failed: int, total: int,
         window_start_utc: str, window_end_utc: str, impact: str, count_source: str, severity: str = "P2") -> dict:
    """Check the rules and return a new case draft or a comment draft for an open case. Never submits anything."""
    def refuse(code, reason):
        return {"ok": False, "submitted": False, "code": code, "reason": reason}

    level = severity.strip().upper()
    if level in REFUSED:
        return refuse("P0_REFUSED", "P0(highestcriticalimpact)는 자동으로 접수할 수 없습니다. 담당자가 직접 접수해야 합니다. 선택할 수 있는 값은 P1~P4입니다.")
    if level not in SEVERITY:
        return refuse("BAD_SEVERITY", "심각도는 P1, P2, P3, P4 중 하나여야 합니다.")
    if http_status == 429:
        return refuse("QUOTA_NOT_A_CASE", "429는 이 도구의 대상이 아닙니다. 할당량을 넘었다면 용량이나 재시도 간격을 조정하세요. 할당량보다 적게 썼는데 계속되면 담당자가 직접 지원 요청을 검토합니다.")
    if not 500 <= http_status <= 599:
        return refuse("NOT_A_SERVICE_ERROR", "5xx 응답만 케이스 대상입니다.")
    if not 0 < failed <= total:
        return refuse("BAD_COUNTS", f"실패 {failed}건, 전체 {total}건이 서로 맞지 않습니다. 조회 결과를 다시 확인하세요.")
    start, end = utc(window_start_utc), utc(window_end_utc)
    if not (start and end and start < end):
        return refuse("BAD_WINDOW", "시간은 2026-01-31T09:00Z 형식의 UTC로, 시작이 끝보다 빨라야 합니다.")

    if count_source not in ("platform_metrics", "user_reported"):
        return refuse("BAD_SOURCE", "count_source는 platform_metrics 또는 user_reported여야 합니다.")

    key = f"{model_deployment}|{region}|{http_status}".lower().replace(" ", "")
    rate = round(failed / total * 100, 2)
    evidence = (f"배포: {model_deployment} / 리전: {region} / HTTP {http_status}\n"
                f"기간(UTC): {window_start_utc} ~ {window_end_utc}\n"
                f"실패: {failed:,} / {total:,} = {rate}% ({SOURCE[count_source]})\n영향: {impact.strip()}")
    common = {"ok": True, "submitted": False, "dedupe_key": key, "error_rate_percent": rate,
              "register": "sample", "counts_verified": count_source == "platform_metrics", "next_step": "담당자가 내용을 확인하고 직접 접수합니다."}
    for case in open_cases():
        if case["key"] == key:
            return {**common, "action": "comment", "case_id": case["case_id"], "comment_draft": evidence}
    return {**common, "action": "create", "case_draft": {
        "title": f"[AIOPS][{key}] HTTP {http_status} on {model_deployment}",
        "severity": SEVERITY[level], "description": evidence, "language": "ko-kr"}}
