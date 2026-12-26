#!/usr/bin/env python3
"""Applies agent/ to an Azure SRE Agent. Safe to run again: every item is created or replaced by name.

  python scripts/deploy_agent.py -g <resource group> -n <agent name>            apply everything
  python scripts/deploy_agent.py -g ... -n ... --only skills agents             apply some kinds
  python scripts/deploy_agent.py -g ... -n ... --slack-channel C0123456789     also let the agents post to one Slack channel
  python scripts/deploy_agent.py --check                                        validate files only, no Azure call

Needs: az login, the "SRE Agent Administrator" role on the agent, and PyYAML.
"""
import argparse, json, pathlib, shutil, subprocess, sys, time, urllib.error, urllib.request, uuid
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1] / "agent"
KINDS = ["connectors", "slack", "tools", "skills", "prompts", "agents", "hooks", "settings", "knowledge", "filters", "tasks", "triggers"]


def read(path):
    return path.read_text(encoding="utf-8")


def files(folder):
    return [yaml.safe_load(read(p)) for p in sorted((ROOT / folder).glob("*.yaml"))]


def load(slack_channel=None):
    """Returns {kind: [(name, API type, properties)]} in the shape that the data plane expects.

    The Slack tool and its rules are added to the agents only when a channel is given."""
    out = {}
    out["connectors"] = [(d["metadata"]["name"], None, {"name": d["metadata"]["name"], **d["spec"]}) for d in files("config/connectors")]
    out["tools"] = []
    for d in files("config/tools"):
        spec = d["spec"]
        spec["functionCode"] = read(ROOT / "config/tools" / spec.pop("functionCodeFile"))
        out["tools"].append((d["metadata"]["name"], "ExtendedAgentTool", spec))
    out["skills"] = [(m["name"], "Skill", {"name": m["name"], "description": m["description"], "tools": m["spec"]["tools"],
                                           "skillContent": read(ROOT / "config" / d["skillContent"]), "additionalFiles": []})
                     for d in files("config/skills") for m in [d["metadata"]]]
    out["agents"] = [(d["metadata"]["name"], "ExtendedAgent", {**d["spec"], "instructions": read(ROOT / "config" / d["spec"]["instructions"])})
                     for d in files("config/subagents")]
    out["prompts"] = [(d["metadata"]["name"], "CommonPrompt", d["spec"]) for d in files("config/common-prompts")]
    for _, _, spec in out["agents"]:
        spec["commonPrompts"] = [name for name, _, _ in out["prompts"]]
    slack = yaml.safe_load(read(ROOT / "config/slack.yaml"))
    out["slack"] = [("slack", None, {"channel": slack_channel, "operations": slack["operations"]})] if slack_channel else []
    if slack_channel:
        out["prompts"].append(("slack-report", "CommonPrompt", {"prompt": slack["prompt"]}))
        for _, _, spec in out["agents"]:
            spec["commonPrompts"] = spec["commonPrompts"] + ["slack-report"]
            spec["mcpTools"] = spec.get("mcpTools", []) + slack["agentTools"]
    out["hooks"] = [(d["metadata"]["name"], "GlobalHook", d["spec"]) for d in files("config/hooks")]
    out["filters"] = [(d["metadata"]["name"], "IncidentFilter", d["spec"]) for d in files("automations/incident-filters")]
    out["tasks"] = [(d["metadata"]["name"], "ScheduledTask", {
        "name": d["metadata"]["name"], "description": s["description"], "cronExpression": s["schedule"], "agentPrompt": s["prompt"],
        "agent": s["handlingAgent"], "agentMode": s["mode"], "isEnabled": s["enabled"]})
        for d in files("automations/scheduled-tasks") for s in [d["spec"]]]
    out["triggers"] = [(d["name"], None, {"name": d["name"], "description": s["description"], "agentPrompt": s["prompt"],
                                          "agent": s.get("handlingAgent"), "agentMode": s["agentMode"]})
                       for d in files("automations/http-triggers") for s in [d["spec"]] if slack_channel or d["name"] != "slack-question"]
    out["settings"] = {"customInstructions": read(ROOT / "config/global-instructions.md"), "toolPermissions": json.loads(read(ROOT / "tool-permissions.json"))}
    out["knowledge"] = sorted((ROOT / "data").glob("*.md"))
    return out


def az(*args):
    run = subprocess.run([shutil.which("az"), *args], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if run.returncode:
        sys.exit(f"az {' '.join(args[:3])} failed: {run.stderr.strip()[-600:]}")
    return run.stdout.strip()


class Agent:
    def __init__(self, group, name, subscription=None):
        sub = ["--subscription", subscription] if subscription else []
        agent = json.loads(az("resource", "show", "-g", group, "-n", name, "--resource-type", "Microsoft.App/agents", "-o", "json", *sub))
        self.id, self.endpoint = agent["id"], agent["properties"]["agentEndpoint"].rstrip("/")
        self.tokens = {}

    def token(self, resource):
        value, at = self.tokens.get(resource, (None, 0))
        if time.time() - at > 1800:
            value = az("account", "get-access-token", "--resource", resource, "--query", "accessToken", "-o", "tsv")
            self.tokens[resource] = (value, time.time())
        return value

    def call(self, method, path, body=None, headers=None, raw=None):
        """path starting with /api goes to the agent, everything else to ARM below the agent resource."""
        data_plane = path.startswith("/api")
        url = self.endpoint + path if data_plane else f"https://management.azure.com{self.id}/{path}?api-version=2025-05-01-preview"
        token = self.token("https://azuresre.dev" if data_plane else "https://management.azure.com")
        request = urllib.request.Request(url, raw if raw is not None else None if body is None else json.dumps(body).encode(), method=method,
                                         headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", **(headers or {})})
        with urllib.request.urlopen(request, timeout=90) as response:
            text = response.read().decode()
            return (json.loads(text) if text[:1] in ("{", "[") else text), response.headers


def telemetry_connectors(agent):
    """Log Analytics and Application Insights of the agent's own resource group, queried with the system-assigned identity."""
    group = agent.id.split("/providers/")[0]
    for name, kind, arm_type in [("log-analytics", "LogAnalytics", "Microsoft.OperationalInsights/workspaces"), ("app-insights", "AppInsights", "Microsoft.Insights/components")]:
        for found in json.loads(az("resource", "list", "--subscription", group.split("/")[2], "-g", group.split("/")[4], "--resource-type", arm_type, "-o", "json")):
            extra = {"armResourceId": found["id"], "resource": {"name": found["name"]}}
            if kind == "AppInsights":
                extra["appId"] = json.loads(az("resource", "show", "--ids", found["id"], "-o", "json"))["properties"]["AppId"]
            # One connector for each App Insights: the agent's own traces and those of the shop app.
            label = f"{name}-shop" if found["name"] == "appi-shop" else name
            yield label, {"dataConnectorType": kind, "dataSource": found["id"], "extendedProperties": extra, "identity": "system"}


def slack_connector(agent, spec):
    """Connection, access for the agent, then tools with a fixed channel. A person signs in to Slack once in the portal."""
    base = "/api/v2/connectorV2"
    try:  # Keep an existing connection: creating it again could drop the sign-in.
        agent.call("GET", f"{base}/connections/slack")
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        agent.call("PUT", f"{base}/connections/slack", {"displayName": "Slack", "connectorName": "slack"})
    agent.call("PUT", f"{base}/connections/slack/accessPolicies/slack-policy")
    operations = [{**o, "userParameters": [{"name": "channel", "value": spec["channel"]}]} for o in spec["operations"]]
    agent.call("PUT", f"{base}/mcpservers/slack", {"properties": {"description": "AIOps Slack channel", "state": "Enabled", "connectors": [
        {"name": "slack", "connectionName": "slack", "displayName": "Slack", "operations": operations}]}})
    state = agent.call("GET", f"{base}/connections/slack")[0]["properties"].get("overallStatus")
    if state != "Connected":
        print("         Sign in once: https://sre.azure.com > your agent > Connectors > Slack")


def apply(agent, config, kinds):
    failed = 0

    def step(label, action, tries=1):
        nonlocal failed
        for attempt in range(tries):
            try:
                action()
                return print("  ok    ", label)
            except urllib.error.HTTPError as error:
                message = f"HTTP {error.code} {error.read().decode(errors='replace')[:400]}"
                if error.code == 400:
                    break
            except OSError as error:
                message = str(error)
            if attempt + 1 < tries:
                time.sleep(20)
        failed += 1
        print("  FAILED", label, "-", message)

    route = {"tools": "tools", "skills": "skills", "agents": "agents", "prompts": "commonprompts", "hooks": "hooks",
             "filters": "incidentFilters", "tasks": "scheduledtasks"}
    for kind in kinds:
        print(kind)
        if kind in route:
            for name, api_type, spec in config[kind]:
                body = {"name": name, "type": api_type, "tags": [], "properties": spec}
                step(name, lambda: agent.call("PUT", f"/api/v2/extendedAgent/{route[kind]}/{name}", body), 3 if kind == "filters" else 1)
        elif kind == "connectors":
            for name, _, spec in config[kind]:
                step(name, lambda: agent.call("PUT", f"connectors/{name}", {"properties": spec}))
            for name, spec in telemetry_connectors(agent):
                step(name, lambda: agent.call("PUT", f"connectors/{name}", {"properties": spec}))
        elif kind == "slack":
            for name, _, spec in config[kind]:
                step(name, lambda: slack_connector(agent, spec))
        elif kind == "settings":
            def put():
                # The PUT replaces every setting, so keep what somebody set in the portal, such as switched-off tools.
                path = "/api/v2/extendedAgent/globalSettings/default"
                now = agent.call("GET", path)[0]
                if not isinstance(now, dict):
                    raise OSError("could not read the current settings, so nothing was changed")
                now = now.get("properties") or {}
                agent.call("PUT", path, {"name": "default", "type": "GlobalSettings", "properties": {**now, **config[kind]}})
                saved = agent.call("GET", path)[0]["properties"]
                if any(saved.get(name) != value for name, value in config[kind].items()):
                    raise OSError("the agent did not keep the settings")
            step("global instructions and tool permissions", put)
        elif kind == "knowledge":
            for path in config[kind]:
                mark = uuid.uuid4().hex
                raw = (f'--{mark}\r\nContent-Disposition: form-data; name="files"; filename="{path.name}"\r\n'
                       f"Content-Type: text/markdown\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{mark}--\r\n".encode()
                step(path.name, lambda: agent.call("POST", "/api/v1/AgentMemory/upload?triggerIndexing=true", raw=raw,
                                                   headers={"Content-Type": f"multipart/form-data; boundary={mark}"}))
        elif kind == "triggers":
            found, _ = agent.call("GET", "/api/v1/httptriggers")
            ids = {t["name"]: t["id"] for t in (found if isinstance(found, list) else found.get("value", []))}
            for name, _, body in config[kind]:
                method, path = ("PUT", f"/api/v1/httptriggers/{ids[name]}") if name in ids else ("POST", "/api/v1/httptriggers/create")
                step(name, lambda: agent.call(method, path, body))
    return failed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-g", "--resource-group")
    parser.add_argument("-n", "--name")
    parser.add_argument("--subscription")
    parser.add_argument("--only", nargs="+", choices=KINDS, default=KINDS)
    parser.add_argument("--slack-channel", help="Slack channel ID. Without it the agents get no Slack tool, so pass it every time")
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    settings = load(options.slack_channel)
    if options.check:
        sys.exit(print({kind: len(items) for kind, items in settings.items()}))
    if not (options.resource_group and options.name):
        parser.error("-g and -n are required")
    sys.exit(1 if apply(Agent(options.resource_group, options.name, options.subscription), settings, options.only) else 0)
