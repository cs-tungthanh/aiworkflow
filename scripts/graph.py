#!/usr/bin/env python3
"""Compile skills, personas, rules and MCP servers into a dependency graph.

  make graph                  write dist/graph.html
  scripts/graph.py --json     print the graph as JSON only

Edges come from the same signals build.py uses to bundle files:
  skill   -> rule      `references/<rule>.md` in SKILL.md
  skill   -> persona   the persona's name in SKILL.md
  skill   -> skill     another skill's name in SKILL.md
  skill   -> mcp       `{{ai_workflow_root}}/mcp/<server>` in SKILL.md
  persona -> rule      `{{include rules/<rule>.md}}`
  persona -> mcp       `mcp__<server>__*` in the persona's tools
  rule    -> persona   the persona's name in the rule (build.py bundles it as a fallback)
"""
import json
import re
import sys
from pathlib import Path

from build import DIST, INCLUDE, ROOT, parse_frontmatter


def mentions(text, name):
    return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None


def first_line(body):
    for line in body.splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "```", "|", "<!--")):
            return line
    return ""


def compile_graph():
    nodes, edges = [], []

    skills = {}
    for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
        meta, body = parse_frontmatter(path.read_text())
        skills[meta["name"]] = body
        nodes.append({
            "id": f"skill:{meta['name']}", "kind": "skill", "label": meta["name"],
            "description": meta.get("description", ""),
            "manual": meta.get("disable-model-invocation") == "true",
            "path": str(path.relative_to(ROOT)),
        })

    personas = {}
    for path in sorted((ROOT / "personas").glob("*.md")):
        meta, body = parse_frontmatter(path.read_text())
        personas[meta["name"]] = (meta, body)
        nodes.append({
            "id": f"persona:{meta['name']}", "kind": "persona", "label": meta["name"],
            "description": meta.get("description", ""), "path": str(path.relative_to(ROOT)),
        })

    rules = {}
    for path in sorted((ROOT / "rules").glob("*.md")):
        text = path.read_text()
        rules[path.stem] = text
        title = next((l[2:] for l in text.splitlines() if l.startswith("# ")), path.stem)
        nodes.append({
            "id": f"rule:{path.stem}", "kind": "rule", "label": path.stem, "title": title,
            "description": first_line(text.split("\n", 1)[1] if "\n" in text else ""),
            "path": str(path.relative_to(ROOT)),
        })

    servers = sorted(p.name for p in (ROOT / "mcp").iterdir() if p.is_dir()) if (ROOT / "mcp").exists() else []
    for name in servers:
        readme = ROOT / "mcp" / name / "README.md"
        desc = first_line(readme.read_text().split("\n", 1)[1]) if readme.exists() else ""
        nodes.append({
            "id": f"mcp:{name}", "kind": "mcp", "label": name, "description": desc,
            "path": f"mcp/{name}",
        })

    def edge(src, dst, kind):
        e = {"source": src, "target": dst, "kind": kind}
        if e not in edges:
            edges.append(e)

    for name, body in skills.items():
        src = f"skill:{name}"
        for rule in sorted(set(re.findall(r"references/([\w-]+)\.md", body))):
            if rule in rules:
                edge(src, f"rule:{rule}", "reads")
        for persona in personas:
            if mentions(body, persona):
                edge(src, f"persona:{persona}", "delegates")
        for server in servers:
            if f"{{{{ai_workflow_root}}}}/mcp/{server}" in body:
                edge(src, f"mcp:{server}", "uses")
        for other in skills:
            if other != name and mentions(body, other):
                edge(src, f"skill:{other}", "points to")

    for name, (meta, body) in personas.items():
        src = f"persona:{name}"
        for path in INCLUDE.findall(body):
            edge(src, f"rule:{Path(path).stem}", "includes")
        for server in sorted(set(re.findall(r"mcp__([\w-]+?)__", meta.get("tools", "")))):
            if server in servers:
                edge(src, f"mcp:{server}", "calls")

    for name, text in rules.items():
        for persona in personas:
            if mentions(text, persona):
                edge(f"rule:{name}", f"persona:{persona}", "names")

    return {"nodes": nodes, "edges": edges}


def main():
    graph = compile_graph()
    if "--json" in sys.argv:
        print(json.dumps(graph, indent=2))
        return
    DIST.mkdir(exist_ok=True)
    (DIST / "graph.json").write_text(json.dumps(graph, indent=2) + "\n")
    template = (Path(__file__).resolve().parent / "graph.html").read_text()
    data = json.dumps(graph).replace("</", "<\\/")
    (DIST / "graph.html").write_text(template.replace("/*GRAPH_DATA*/null", data))
    print(f"graph: {len(graph['nodes'])} nodes, {len(graph['edges'])} edges -> {DIST / 'graph.html'}")


if __name__ == "__main__":
    main()
