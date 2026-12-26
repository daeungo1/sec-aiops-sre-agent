import json, pathlib, subprocess, sys
import pytest, yaml

ROOT = pathlib.Path(__file__).parents[2] / "agent"
load = lambda p: yaml.safe_load((ROOT / p).read_text())


@pytest.fixture
def draft():
    scope = {}
    exec(load("config/tools/build-support-case-draft.yaml")["spec"]["functionCode"], scope)
    return scope["main"]


EVIDENCE = "2026-01-01 10:00~10:10, gpt deployment, HTTP 503 42건"


def test_draft_is_never_submitted(draft):
    result = draft("Model 503", EVIDENCE)
    assert result["ok"] and result["submitted"] is False


@pytest.mark.parametrize("severity", ["P0", "highestcriticalimpact", "urgent"])
def test_rejects_severity(draft, severity):
    assert not draft("Model 503", EVIDENCE, severity)["ok"]


def test_rejects_duplicate_and_thin_evidence(draft):
    assert draft("Model  503", EVIDENCE, open_case_titles="x|model 503")["duplicate"]
    assert not draft("Model 503", "오류")["ok"]


def hook(tool, command):
    script = load("config/hooks/block-changes-and-secrets.yaml")["spec"]["hook"]["script"]
    event = json.dumps({"tool_name": tool, "tool_input": {"command": command}})
    out = subprocess.run([sys.executable, "-c", script], input=event, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["ok"]


@pytest.mark.parametrize("tool,command,ok", [
    ("RunKubectlReadCommand", "kubectl get pods -n shop", True),
    ("RunAzCliReadCommands", "az mysql flexible-server show -g rg -n db", True),
    ("RunKubectlReadCommand", "kubectl get secret -n shop -o yaml", False),
    ("RunAzCliReadCommands", "az storage account keys list -n x", False),
    ("RunKubectlWriteCommand", "kubectl rollout undo deployment/order-api -n shop", False),
])
def test_hook(tool, command, ok):
    assert hook(tool, command) is ok


def test_references_exist():
    skills = {p.stem for p in (ROOT / "config/skills").glob("*.yaml")}
    agents = list((ROOT / "config/subagents").glob("*.yaml"))
    assert len(agents) == 6
    for path in agents:
        spec = yaml.safe_load(path.read_text())["spec"]
        assert set(spec["allowedSkills"]) <= skills
        assert (ROOT / "config" / spec["instructions"]).is_file()
