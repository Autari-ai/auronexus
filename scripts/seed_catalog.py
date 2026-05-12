"""Parse the static autari_agents_v2.html catalog and POST seed data to a running backend."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import httpx
from bs4 import BeautifulSoup


def parse_html(path: Path) -> list[dict]:
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    out: list[dict] = []
    current_phase = ""
    for el in soup.body.find_all(["div"], recursive=True):
        if "phase-label" in el.get("class", []):
            current_phase = el.get_text(strip=True)
            continue
        if "card" not in el.get("class", []):
            continue
        header = el.find("div", class_="card-header")
        body = el.find("div", class_="body")
        if not header or not body:
            continue
        name = header.find("span", class_="agent-name").get_text(strip=True)
        oversight_pill = header.find("span", class_=re.compile(r"^ov "))
        oversight = oversight_pill.get_text(strip=True) if oversight_pill else "HOOTL"
        goal_pill = header.find("span", class_=re.compile(r"^goal-pill"))
        goal_id = goal_pill.get_text(strip=True) if goal_pill else ""

        props = body.find_all("div", class_="prop-val")
        model = body.find("span", class_="model-pill")
        trigger = props[0].get_text(strip=True) if len(props) > 0 else "Manual"
        checkpoint = props[1].get_text(strip=True) if len(props) > 1 else ""

        abilities = [tag.get_text(strip=True)
                     for tag in body.select(".section-lbl + .tags .tag.orig, .section-lbl + .tags .tag.added")]
        tools = [tag.get_text(strip=True) for tag in body.select(".tag.tool")]
        rationale_el = body.find("p", class_="rationale")
        rationale = rationale_el.get_text(strip=True) if rationale_el else ""

        out.append({
            "phase": current_phase, "goal_id": goal_id, "name": name,
            "oversight": oversight, "model": model.get_text(strip=True) if model else "",
            "trigger": trigger, "checkpoint": checkpoint,
            "abilities": abilities, "tools": tools, "rationale": rationale,
        })
    return out


_ABILITY_NAME_TO_KIND = {
    "writing": "writing", "thinking": "thinking",
    "watching (vision)": "vision", "vision": "vision",
    "listening (audio)": "listening", "speaking (tts)": "speaking",
    "memorising": "memorising", "access": "access",
}


def push(base_url: str, agents_data: list[dict]) -> None:
    with httpx.Client(base_url=base_url, timeout=60) as c:
        models = c.get("/api/models").json()
        if not models:
            m = c.post("/api/models", json={
                "name": "Placeholder", "provider": "openai", "model_id": "gpt-4o",
                "supports": {"text": True, "vision": True, "tools": True},
            }).json()
            default_model_id = m["id"]
        else:
            default_model_id = models[0]["id"]

        existing_abs = {a["name"].lower(): a for a in c.get("/api/abilities").json()}
        ability_id: dict[str, str] = {}
        for kind_name, kind in _ABILITY_NAME_TO_KIND.items():
            label = kind_name.split(" (")[0].title()
            if kind_name in existing_abs:
                ability_id[kind] = existing_abs[kind_name]["id"]; continue
            if kind in ability_id:
                continue  # already added under a different display name
            res = c.post("/api/abilities", json={
                "name": label, "kind": kind, "description": "", "default_model_id": default_model_id,
                "required_supports": {"vision": True} if kind == "vision" else
                                     {"audio_in": True} if kind == "listening" else
                                     {"audio_out": True} if kind == "speaking" else {},
            }).json()
            ability_id[kind] = res["id"]

        for a in agents_data:
            ab_refs = []
            for ability in a["abilities"]:
                key = ability.lower()
                kind = _ABILITY_NAME_TO_KIND.get(key) or key
                if kind in ability_id:
                    ab_refs.append({"ability_id": ability_id[kind], "model_override_id": None})
            c.post("/api/agents", json={
                "name": a["name"], "role": a["name"], "goal": a["rationale"] or a["name"],
                "backstory": f"{a['phase']} — {a['goal_id']}",
                "primary_model_id": default_model_id,
                "abilities": ab_refs, "tool_ids": [], "mcp_server_ids": [], "a2a_endpoint_ids": [],
                "memory_enabled": True, "allow_delegation": False,
            })


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
    html_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / "Downloads" / "autari_agents_v2.html"
    agents = parse_html(html_path)
    print(json.dumps(agents, indent=2))
    push(base, agents)
    print(f"Seeded {len(agents)} agents.")
