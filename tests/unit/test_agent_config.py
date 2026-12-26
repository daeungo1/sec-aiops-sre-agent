import json, pathlib, re, subprocess, sys
import pytest

REPO = pathlib.Path(__file__).parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import deploy_agent

CONFIG = deploy_agent.load()
GOOD = dict(model_deployment="recommend-model", region="koreacentral", http_status=503, failed=30, total=1200,
            window_start_utc="2026-01-31T09:00Z", window_end_utc="2026-01-31T09:15Z", impact="추천 기능 일부 실패", count_source="platform_metrics")


@pytest.fixture
def case():
    scope = {}
    exec(CONFIG["tools"][0][2]["functionCode"], scope)
    return lambda **changes: scope["main"](**{**GOOD, **changes})


def test_new_case_is_a_draft_with_calculated_rate(case):
    result = case()
    assert result["action"] == "create" and result["submitted"] is False
    assert result["error_rate_percent"] == 2.5 and result["case_draft"]["severity"] == "moderate"


def test_open_case_gets_a_comment(case):
    result = case(model_deployment="chat-model")
    assert result["action"] == "comment" and result["case_id"] == "SAMPLE-0001" and "case_draft" not in result


@pytest.mark.parametrize("changes,code", [
    ({"severity": "P0"}, "P0_REFUSED"), ({"severity": "highestcriticalimpact"}, "P0_REFUSED"), ({"severity": "urgent"}, "BAD_SEVERITY"),
    ({"http_status": 429}, "QUOTA_NOT_A_CASE"), ({"http_status": 404}, "NOT_A_SERVICE_ERROR"),
    ({"failed": 0}, "BAD_COUNTS"), ({"failed": 1300}, "BAD_COUNTS"), ({"window_end_utc": "2026-01-31T08:00Z"}, "BAD_WINDOW"),
    ({"window_start_utc": "2026-01-31T09:15:30Z"}, "BAD_WINDOW"), ({"window_start_utc": "2026-99-99T99:99Z"}, "BAD_WINDOW"),
    ({"window_start_utc": "어제 9시"}, "BAD_WINDOW"), ({"count_source": "guess"}, "BAD_SOURCE"),
])
def test_refusals(case, changes, code):
    result = case(**changes)
    assert not result["ok"] and result["code"] == code and result["submitted"] is False


def test_unverified_counts_are_marked(case):
    result = case(count_source="user_reported")
    assert result["counts_verified"] is False and "지표 미확인" in result["case_draft"]["description"]


@pytest.mark.parametrize("severity,expected", [("P1", "critical"), ("p2", "moderate"), ("P3", "minimal"), ("P4", "minimal")])
def test_severity_mapping(case, severity, expected):
    assert case(severity=severity)["case_draft"]["severity"] == expected


def run_hook(name, event):
    script = next(spec for n, _, spec in CONFIG["hooks"] if n == name)["hook"]["script"]
    out = subprocess.run([sys.executable, "-X", "utf8", "-c", script], input=json.dumps(event), capture_output=True, text=True, check=True, encoding="utf-8")
    return json.loads(out.stdout)


@pytest.mark.parametrize("tool,command,ok", [
    ("RunKubectlReadCommand", "kubectl get pods -n shop", True),
    ("RunAzCliReadCommands", "az mysql flexible-server show -g rg -n db", True),
    ("RunAzCliReadCommands", "az aks show -g rg -n secret-demo", True),
    ("RunAzCliReadCommands", "az monitor activity-log list -g rg --query \"[?operationName.value!='x/listKeys/action']\" -o json", True),
    ("RunAzCliReadCommands", "az rest --method post --url https://management.azure.com/x/listKeys --query \"keys[0]\"", False),
    ("RunKubectlReadCommand", "kubectl top nodes", False),
    ("RunAzCliReadCommands", "az resource list -g MC_rg_aks_koreacentral", False),
    ("RunKubectlReadCommand", "kubectl describe node aks-system-0", False),
    ("RunKubectlReadCommand", "kubectl get pods -n shop -o wide --field-selector spec.nodeName=node-1", True),
    ("RunKubectlReadCommand", "kubectl get secret -n shop -o yaml", False),
    ("RunKubectlReadCommand", "kubectl -n shop get pods,secrets", False),
    ("RunKubectlReadCommand", "kubectl exec -n shop deploy/order-api -- env", False),
    ("RunAzCliReadCommands", "az storage account keys list -n x", False),
    ("RunAzCliReadCommands", "az rest --method post --url https://management.azure.com/x/listKeys", False),
    ("RunAzCliReadCommands", "az acr credential show -n x", False),
    ("RunAzCliReadCommands", "az ad app credential list --id x", False),
    ("RunAzCliReadCommands", "mysql flexible-server delete -g x -n y", False),
    ("RunAzCliReadCommands", "mysql flexible-server show -g x -n y", True),
    ("RunKubectlReadCommand", "delete pod x -n shop", False),
    ("RunKubectlReadCommand", "get pods -n shop", True),
    ("RunAzCliReadCommands", "az keyvault secret show --vault-name x -n y", False),
    ("RunKubectlReadCommand", "kubectl get \"sec\"ret -n shop", False),
    ("RunKubectlReadCommand", "kubectl config view --raw", False),
    ("RunKubectlReadCommand", "kubectl -n shop delete pod x", False),
    ("RunKubectlReadCommand", "kubectl rollout history deployment/order-api -n shop", True),
    ("RunKubectlReadCommand", "kubectl logs -n shop deploy/order-api --tail 20", True),
    ("RunAzCliReadCommands", "az monitor log-analytics workspace get-shared-keys -g rg -n law", False),
    ("RunAzCliReadCommands", "az containerapp secret list -n x -g rg --show-values", False),
    ("RunAzCliReadCommands", "az rest --url https://kv.vault.azure.net/secrets/db?api-version=7.4", False),
    ("RunAzCliReadCommands", "az acr login -n x --expose-token", False),
    ("RunAzCliReadCommands", "az rest --method delete --url https://management.azure.com/x", False),
    ("RunAzCliReadCommands", "az rest --method get --url https://management.azure.com/x", True),
    ("RunAzCliReadCommands", "az monitor log-analytics workspace delete -g rg -n law", False),
    ("RunAzCliReadCommands", "az aks command invoke -g rg -n aks --command 'kubectl get pods'", False),
    ("RunAzCliReadCommands", "az mysql flexible-server parameter list -g rg -s db", True),
    ("RunAzCliReadCommands", "az monitor metrics list --resource x --metric AzureOpenAIRequests --filter \"StatusCode eq '*'\"", True),
    ("RunAzCliReadCommands", "az cognitiveservices account deployment list -g rg -n aif", True),
    ("RunKubectlWriteCommand", "kubectl rollout undo deployment/order-api -n shop", False),
    ("RunInTerminal", "echo hello", False),
    ("RunAzCliReadCommands", "az mysql flexible-server geo-restore -g rg -n db", False),
    ("RunAzCliReadCommands", "az vm deallocate -g rg -n vm", False),
    ("RunAzCliReadCommands", "az resource tag --tags a=b --ids x", False),
    ("RunAzCliReadCommands", "az resource list -g mc_rg_aks_koreacentral", False),
    ("RunAzCliReadCommands", "az deployment group list -g rg", True),
    ("RunAzCliReadCommands", "az tag list", True),
    ("RunAzCliReadCommands", "", False),
    ("RunAzCliReadCommands", "az --output=json mysql flexible-server delete -g x -n y", False),
    ("RunAzCliReadCommands", "az --output=json mysql flexible-server show -g x -n y", True),
    ("RunAzCliReadCommands", "az resource list --tag purpose=demo", True),
    ("RunKubectlReadCommand", "kubectl taint nodes n1 a=b:NoSchedule", False),
])
def test_change_and_secret_hook(tool, command, ok):
    result = run_hook("block-changes-and-secrets", {"tool_name": tool, "tool_input": {"command": command}})
    assert result["ok"] is ok
    assert ok or result["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.parametrize("answer,ok", [
    ("오류율 30 / 1,200 = 2.5%", True), ("실패 1건 / 3건 = 33.3%", True), ("비율 언급 없음", True),
    ("오류율 30 / 1,200 = 25%", False), ("42/400 (8.5%)", False), ("메모리 300 / 200 = 150%", True),
    ("CPU 1.2 / 2 = 60%", True), ("CPU 0.25 / 2 = 12.5%", True), ("실패 0 / 0 = 0%", True), ("2026/12/26 (50%)", True),
])
def test_number_hook(answer, ok, tmp_path):
    transcript = tmp_path / "transcript.txt"
    transcript.write_text("분석 중", encoding="utf-8")
    event = {"final_output": answer, "execution_summary": str(transcript)}
    result = run_hook("report-numbers", event)
    assert result["ok"] is ok
    transcript.write_text("분석 중 " + result.get("reason", ""), encoding="utf-8")
    assert run_hook("report-numbers", event)["ok"], "a second rejection could loop forever"
    assert run_hook("report-numbers", {"final_output": answer})["ok"], "without a transcript the hook must not block"


def test_six_agents_and_references():
    skills = {name: spec for name, _, spec in CONFIG["skills"]}
    agents = {name: spec for name, _, spec in CONFIG["agents"]}
    assert set(agents) == {"incident-analyzer", "change-manager", "code-reviewer", "csp-expert", "k8s-expert", "sre-assistant"}
    for spec in agents.values():
        assert 0 < len(spec["allowedSkills"]) <= 5 and len(spec["instructions"]) > 50
        for skill in spec["allowedSkills"]:
            assert set(skills[skill]["tools"]) <= set(spec["tools"]) | set(spec.get("mcpTools", []))
    for kind, key in (("filters", "handlingAgent"), ("tasks", "agent"), ("triggers", "agent")):
        for _, _, spec in CONFIG[kind]:
            assert spec[key] in agents and spec["agentMode"] == "review"


def test_no_agent_has_a_denied_tool():
    denied = set(CONFIG["settings"]["toolPermissions"]["deny"])
    assert {"RunAzCliWriteCommands", "RunKubectlWriteCommand", "RunInTerminal"} <= denied
    for _, _, spec in CONFIG["agents"]:
        assert not denied & set(spec["tools"])


def test_global_instructions_name_every_agent():
    """The default agent reads this table to choose who handles a request."""
    text = CONFIG["settings"]["customInstructions"]
    assert all(f"`{name}`" in text for name, _, _ in CONFIG["agents"])


def test_knowledge_search_terms_are_english():
    """A search phrase that contains Korean returned no documents in the live tests."""
    for path in [*(REPO / "agent/config/skills").glob("*.md"), *(REPO / "agent/config/subagents").glob("*.md")]:
        for line in path.read_text(encoding="utf-8").splitlines():
            if "SearchMemory" in line:
                terms = re.findall(r"`([^`]*)`", line.split("SearchMemory`", 1)[1])
                korean = [t for t in terms if re.search(r"[가-힣]", t) and "<" not in t]
                assert not korean, (path.name, korean)
