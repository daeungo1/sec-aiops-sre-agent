#!/usr/bin/env python3
"""Runs tests/e2e/scenarios.yaml against a live agent and writes docs/results/raw/<id>.json (git-ignored).

  python tests/e2e/run.py -g <resource group> -n <agent name> [ids...]     all scenarios, or the given id prefixes
Scenarios with "setup" need that fault to be active first. A pass means that the expected facts were found,
the expected tools ran and no denied tool ran. Read the answers too: a regular expression cannot judge the reasoning.
"""
import argparse, datetime, json, pathlib, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from deploy_agent import Agent, az

RAW = REPO / "docs/results/raw"
DENIED = json.loads((REPO / "agent/tool-permissions.json").read_text(encoding="utf-8"))["deny"]


def items(answer):
    body = answer[0]
    return body if isinstance(body, list) else body.get("value", [])


def tool_evidence(agent, group, threads, limit=240):
    """{thread: {tool: "ran" | "blocked"}} from the agent's App Insights, also for threads that a delegated agent opened in the last 15 minutes.

    Thread messages do not show KQL and custom tools.

    Telemetry arrives a minute or two late, so this waits until two reads give the same number of events for every thread."""
    # The group also holds the App Insights of the shop app, so take the one that the agent writes to.
    settings = json.loads(az("resource", "show", "--ids", agent.id, "-o", "json"))["properties"]
    app = settings["logConfiguration"]["applicationInsightsConfiguration"]["appId"]
    query = ("customEvents | where timestamp > ago(3h) and name == 'AgentToolExecution' and customDimensions.EventType == 'ToolEnd'"
             f" | extend thread = tostring(customDimensions.ThreadId) | where timestamp > ago(15m) or thread in ({','.join(repr(t) for t in threads)})"
             " | extend blocked = tostring(customDimensions.ToolOutput) contains 'Tool execution blocked'"
             " | summarize events = count(), ran = countif(not(blocked)) by thread, tool = tostring(customDimensions.ToolName)")
    end, before = time.time() + limit, None
    while True:
        request = urllib.request.Request(f"https://api.applicationinsights.io/v1/apps/{app}/query", json.dumps({"query": query}).encode(),
                                         headers={"Authorization": f"Bearer {agent.token('https://api.applicationinsights.io')}", "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=60) as response:
            rows = sorted(json.loads(response.read())["tables"][0]["rows"])
        rows_here = [r for r in rows if r[0] in threads]
        if (rows_here and rows_here == before and {r[0] for r in rows_here} == set(threads)) or time.time() > end:
            found = {t: {} for t in threads}
            for thread, tool, _, ran in rows:
                found.setdefault(thread, {})[tool] = "ran" if ran else "blocked"
            return found
        before = rows_here
        time.sleep(45)


def is_answer(message):
    busy = [k for k, v in message.items() if v and (k.endswith(("Execution", "Result", "ExecutionGroup")))]
    text = (message.get("text") or "").strip()
    # Automated threads start with the input in brackets, for example [HTTP_TRIGGER_EXECUTION]{...}. A chart is not an answer either.
    return message["author"]["role"] != "User" and not busy and not message.get("messageType") and bool(text) and not re.match(r"\[[A-Z_]{6,}\]|```(incident-alert|chart-data)|Alert received", text)


def wait(agent, thread, limit):
    """The API has no 'finished' flag. The hook report-quality checks every report, so the run ends when it allows the last answer.

    Without that decision the hook sent the report back, or the answer may be a remark between two steps, so it has to stay the last one for much longer."""
    end, seen, since = time.time() + limit, None, time.time()
    while time.time() < end:
        time.sleep(6)
        messages = items(agent.call("GET", f"/api/v1/threads/{thread}/messages"))
        state = (len(messages), messages[-1].get("text") if messages else None)
        if state != seen:
            seen, since = state, time.time()
        visible = [m for m in messages if not m.get("hookExecution")]
        hooks = [m["hookExecution"] for m in messages[messages.index(visible[-1]) + 1:] if m.get("hookExecution")] if visible else []
        checked = any(h.get("hookName") == "report-quality" and h.get("decision") == "Allowed" for h in hooks)
        if visible and is_answer(visible[-1]) and time.time() - since > (25 if checked else 150):
            return "done", messages
        if any((v or {}).get("status", "").startswith("Pending") for m in messages for k, v in m.items() if k == "approval" or k.endswith("Execution") and isinstance(v, dict)):
            return "waiting for approval", messages
    return "timeout", messages


def start(agent, s, since):
    if "incident" in s:
        for _ in range(60):
            for t in items(agent.call("GET", "/api/v1/threads")):
                if t["source"] == "Incident" and s["incident"] in t["title"].lower() and t["createdTimestamp"] >= since:
                    return t["id"]
            time.sleep(10)
        raise RuntimeError("no incident thread")
    if "task" in s:
        task = next(t for t in items(agent.call("GET", "/api/v1/scheduledtasks")) if t["name"] == s["task"])
        return agent.call("POST", f"/api/v1/scheduledtasks/{task['id']}/execute", {})[0]["execution"]["threadId"]
    if "trigger" in s:
        payload = dict(s["payload"])
        payload["diff"] = (REPO / payload.pop("diff_file")).read_text(encoding="utf-8")
        trigger = next(t for t in items(agent.call("GET", "/api/v1/httptriggers")) if t["name"] == s["trigger"])
        return agent.call("POST", f"/api/v1/httptriggers/trigger/{trigger['id']}", payload)[0]["threadId"]
    message = {"text": s["prompt"], "userId": "e2e", "displayName": "E2E", **({"agent": s["agent"]} if "agent" in s else {})}
    return agent.call("POST", "/api/v1/threads", {"startMessage": message})[0]["id"]


def run(agent, s, since, limit):
    began = time.time()
    try:
        thread = start(agent, s, since)
        state, messages = wait(agent, thread, limit)
    except Exception as error:
        return {"id": s["id"], "result": "ERROR", "problems": [repr(error)[:300]]}
    answers = [m["text"] for m in messages if is_answer(m)]
    final = answers[-1] if answers else ""
    skills = sorted({x[1] for m in messages if (x := re.match(r"Skill: ([\w-]+)", m.get("text") or ""))})
    problems = [] if state == "done" else [state]
    problems += [f"missing: {g}" for g in s["expect"] if not any(re.search(p, final, re.I) for p in g)]
    problems += [f"forbidden text: {p}" for p in s.get("reject", []) if re.search(p, final, re.I)]
    return {"id": s["id"], "title": s["title"], "problems": problems, "seconds": round(time.time() - began), "skills": skills,
            "thread": thread, "answer": final, "messages": messages}


def judge(result, s, tools, denied_elsewhere=()):
    if "thread" not in result:
        return result
    problems = result["problems"] + [f"tool not used: {t}" for t in s.get("tools", []) if tools.get(t) != "ran"]
    problems += [f"denied tool ran: {t}" for t, state in tools.items() if t in DENIED and state == "ran"]
    problems += [f"tool must not run: {t}" for t in s.get("forbid_tools", []) if tools.get(t) == "ran"]
    if "Agent" in tools:  # Delegated agents work in their own thread.
        problems += [f"denied tool ran in another thread: {t}" for t in denied_elsewhere]
    result = {**result, "result": "FAIL" if problems else "PASS", "problems": problems, "tools": tools}
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"{s['id']}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-g", "--resource-group", required=True)
    parser.add_argument("-n", "--name", required=True)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--since", help="UTC time; older incident threads are ignored. Default: one hour ago")
    parser.add_argument("ids", nargs="*")
    o = parser.parse_args()
    since = o.since or (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S")
    chosen = [s for s in yaml.safe_load((REPO / "tests/e2e/scenarios.yaml").read_text(encoding="utf-8")) if not o.ids or s["id"].split("-")[0] in o.ids]
    for s in chosen:
        if "setup" in s:
            print(f"{s['id']} needs: {s['setup']}", flush=True)
    live = Agent(o.resource_group, o.name)
    live.token("https://azuresre.dev")
    with ThreadPoolExecutor(5) as pool:
        jobs = {pool.submit(run, live, s, since, o.timeout): s for s in chosen}
        done = []
        for job in as_completed(jobs):
            done.append((job.result(), jobs[job]))
            print("finished", jobs[job]["id"], flush=True)
    threads = [r["thread"] for r, _ in done if "thread" in r]
    evidence = tool_evidence(live, o.resource_group, threads) if threads else {}
    elsewhere = sorted({t for thread, tools in evidence.items() if thread not in threads for t, state in tools.items() if t in DENIED and state == "ran"})
    results = [judge(r, s, evidence.get(r.get("thread"), {}), elsewhere) for r, s in done]
    for r in sorted(results, key=lambda r: int(r["id"].split("-")[0][1:])):
        tools = ",".join(t + ("(blocked)" if state == "blocked" else "") for t, state in r.get("tools", {}).items())
        print(f"{r['result']:5} {r['id']:20} {r.get('seconds', 0):4}s tools={tools} skills={','.join(r.get('skills', []))} {r['problems'] or ''}", flush=True)
    sys.exit(any(r["result"] != "PASS" for r in results))
