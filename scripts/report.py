#!/usr/bin/env python3
"""Render a review workspace as one self-contained report.html for a person to read.

  python3 report.py <workspace>     writes <workspace>/report.html and prints its path

It reads what the personas and the orchestrator wrote (report.md, intent.md, units.md, simplifier.md,
verifier.md, checks.md) and judges nothing: every id, severity and ruling is shown as the files give it,
and each label follows from them as rules/labels.md says.
A file that is missing leaves its part of the page out. No dependencies, no network.
"""
import datetime
import hashlib
import html
import re
import sys
import textwrap
from pathlib import Path

ITEM_ID = r"(?:R\d+-)?[FQ]-[UID]\d+(?:-\d+)?"  # U: a unit, I: Intent, D: the fix check on a delta
CHALLENGE_ID = r"(?:R\d+-)?S\d+"
SEVERITIES = ["blocker", "major", "minor", "nit"]
# Personas drift from the template (bold or capitalised severity, id in backticks, indented bullet): read those too.
ITEM_PREFIX = rf"^\s*(?:[-*+]|\d+[.)])\s+[*`\[]*({ITEM_ID})[*`\]]*\s*:?\s+"
ITEM = re.compile(ITEM_PREFIX + rf"(?:[❌❓]\s+)?[*`]*({'|'.join(SEVERITIES)})[*`]*\s*:[*`]*\s*(.*)$", re.I)
LOOKS_LIKE_ITEM = re.compile(ITEM_PREFIX + rf"(?:[❌❓]|[*`]*(?:{'|'.join(SEVERITIES)})\b)", re.I)
VERDICTS = {"✅": "legit", "❓": "question", "❌": "change needed"}


def label(sev, is_finding):
    """The Conventional Comments label for an id, from where it landed and its final severity (rules/labels.md)."""
    blocking = sev in ("blocker", "major")
    name = ("issue" if blocking else "suggestion" if sev == "minor" else "nit") if is_finding else "question"
    return f"{name} ({'blocking' if blocking else 'non-blocking'})"


# ---------- a small markdown renderer: enough for what the personas write ----------

def inline(text):
    parts = html.escape(text, quote=False).split("`")
    for i, part in enumerate(parts):
        if i % 2:
            parts[i] = f"<code>{part}</code>"
        else:
            parts[i] = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", part)
    return "".join(parts)


def split_row(line):
    """Cells of a table row; a | inside backticks or after a backslash is not a separator."""
    cells, cell, in_code, prev = [], "", False, ""
    for ch in line.strip():
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code and prev != "\\":
            cells.append(cell.strip())
            cell = ""
        else:
            cell += ch
        prev = ch
    cells.append(cell.strip())
    return cells[1:-1] if line.strip().startswith("|") else cells


def md(text, plan_key=None):
    index = 0
    out, lines, i = [], text.strip("\n").splitlines(), 0
    bullet, numbered = re.compile(r"^\s*[-*]\s+(.*)$"), re.compile(r"^\s*\d+[.)]\s+(.*)$")
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            block, i = [], i + 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            out.append(f"<pre>{html.escape(chr(10).join(block), quote=False)}</pre>")
            i += 1
        elif line.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            body = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)] or [[]]
            head = "".join(f"<th>{inline(c)}</th>" for c in body[0])
            rest = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body[1:])
            out.append(f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{rest}</tbody></table></div>')
        elif re.match(r"^#{1,6} ", line):
            out.append(f"<h4>{inline(line.lstrip('#').strip())}</h4>")
            i += 1
        elif bullet.match(line) or numbered.match(line):
            kind = bullet if bullet.match(line) else numbered
            items = []
            while i < len(lines) and (kind.match(lines[i]) or (lines[i].startswith(" ") and lines[i].strip() and items)):
                m = kind.match(lines[i])
                if m:
                    items.append(m.group(1))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            tag = "ul" if kind is bullet else "ol"
            if plan_key and tag == "ol":
                out.append('<ol class="plan">')
                for step in items:
                    out.append(f'<li><label><input type="checkbox" data-plan="{plan_key}-{index}"><span>{inline(step)}</span></label></li>')
                    index += 1
                out.append("</ol>")
            else:
                out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
        elif not line.strip():
            i += 1
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(\s*[-*]\s|\s*\d+[.)]\s|#{1,6} |\s*\||\s*```)", lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


def section(text, *names):
    """Body of the first `## <name>` section whose heading starts with one of the names."""
    for name in names:
        m = re.search(rf"(?ms)^## {re.escape(name)}[^\n]*\n(.*?)(?=^## |\Z)", text)
        if m:
            return m.group(1).strip()
    return ""


# ---------- read the workspace ----------

def read_items(text, warnings):
    """Every `- <id> <severity>: ...` line, with its indented continuation lines."""
    items, current = {}, None
    for line in text.splitlines():
        m = ITEM.match(line)
        if not m and (candidate := LOOKS_LIKE_ITEM.match(line)):
            current = None
            warnings.append(f"could not read the line for {candidate.group(1)}: {line.strip()[:80]}")
        if m:
            current = m.group(1).upper()
            if current in items:
                warnings.append(f"duplicate id {current}, keeping the first entry")
                current = None
                continue
            items[current] = {"id": current, "raised": m.group(2).lower(), "text": m.group(3)}
        elif current and line.startswith(" ") and line.strip():
            items[current]["text"] += " " + line.strip()
        else:
            current = None
    for item in items.values():
        m = re.search(r"(?:^|\s)(Suggestion|Question):\s", item["text"])
        item["what"] = item["text"][: m.start()].strip() if m else item["text"]
        item["ask_label"], item["ask"] = (m.group(1), item["text"][m.end():].strip()) if m else ("", "")
        unit = re.search(r"-([UID]\d*)", item["id"]).group(1)
        item["unit"] = {"I": "Intent", "D": "Fix check"}.get(unit[0], unit)
    return items


def verdict(cell, item_id, allowed, warnings):
    match = re.search(r"[a-z]+", cell.lower())
    word = match[0] if match else ""
    if word == "duplicate":
        return "rejected"
    if word not in allowed:
        warnings.append(f"{item_id}: unknown ruling {cell!r}, treating as unruled")
        return ""
    return word


def read_rulings(verifier, warnings):
    """id -> (ruling, severity, evidence) for findings and questions; id -> (ruling, evidence) for challenges."""
    items, challenges = {}, {}
    for line in section(verifier, "Findings").splitlines():
        cells = split_row(line) if line.lstrip().startswith("|") else []
        if len(cells) >= 4 and re.fullmatch(ITEM_ID, cells[0].strip("*` "), re.I):
            # A severity cell may say "major → minor": the last severity word is the final one.
            sev = re.findall(rf"\b(?:{'|'.join(SEVERITIES)})\b", re.sub(r"\([^)]*\)", "", cells[2].lower().split(", was ")[0]))
            item_id = cells[0].strip("*` ").upper()
            result = verdict(cells[1], item_id, {"confirmed", "downgraded", "upgraded", "rejected", "unproven"}, warnings)
            items[item_id] = (result, sev[-1] if result and sev else "", " | ".join(cells[3:]))
    for line in section(verifier, "Challenges").splitlines():
        cells = split_row(line) if line.lstrip().startswith("|") else []
        if len(cells) >= 3 and re.fullmatch(CHALLENGE_ID, cells[0].strip("*` "), re.I):
            item_id = cells[0].strip("*` ").upper()
            challenges[item_id] = (verdict(cells[1], item_id, {"confirmed", "rejected"}, warnings), " | ".join(cells[2:]))
    return items, challenges


def read_challenges(simplifier):
    found = []
    for m in re.finditer(rf"(?ms)^Challenge ({CHALLENGE_ID}):\s*(.*?)\n(.*?)(?=^Challenge {CHALLENGE_ID}:|^```|^## |\Z)", simplifier):
        fields, key = [], None
        for line in m.group(3).splitlines():
            f = re.match(r"^([A-Z][A-Za-z ]{2,24}):\s*(.*)$", line)
            if f:
                key = f.group(1)
                fields.append([key, f.group(2)])
            elif key and line.strip():
                fields[-1][1] += "\n" + line
        found.append({"id": m.group(1), "title": m.group(2).strip(), "fields": fields})
    return found


def read_units(intent, units):
    rows = []
    for line in section(intent, "Change units").splitlines():
        cells = split_row(line) if "|" in line else []  # the row may come without its leading pipe
        if len(cells) >= 3 and re.fullmatch(r"U\d+", cells[0].strip("*` ")):
            rows.append({"id": cells[0].strip("*` "), "files": cells[1], "intent": cells[2], "area": cells[3] if len(cells) > 3 else ""})
    blocks = {m.group(1): m.group(2) for m in re.finditer(r"(?ms)^### (U\d+):[^\n]*\n(.*?)(?=^### U\d+:|\Z)", units)}
    for row in rows:
        block = blocks.get(row["id"], "")
        v = re.search(r"(?m)^Verdict:\s*(\S+)", block)
        row["verdict"] = VERDICTS.get(v.group(1), v.group(1)) if v else "not reviewed"
        row["detail"] = re.split(r"(?m)^Findings:", block)[0].strip()
    return rows


# ---------- build the page ----------

def badge(text, kind):
    return f'<span class="badge {kind}">{html.escape(text)}</span>'


def card(item, ruling):
    r, sev = (ruling[0], item["sev"]) if ruling else ("not ruled", item["sev"])
    ask = f'<div class="ask"><span class="label">{"Suggested fix" if item["ask_label"] == "Suggestion" else "Question"}</span>{inline(item["ask"])}</div>' if item["ask"] else ""
    evidence = f'<details><summary>Verifier: {html.escape(r)}</summary><p>{inline(ruling[2])}</p></details>' if ruling else ""
    return f"""<article class="card sev-{sev}" data-sev="{sev}" id="{item['id']}">
<header><a class="id" href="#{item['id']}">{item['id']}</a>{badge(item['label'], 'cc blocking' if '(blocking)' in item['label'] else 'cc')}{badge(sev, 'sev')}{badge(r, 'ruling')}<span class="unit">{item['unit']}</span></header>
<p>{inline(item['what'])}</p>{ask}{evidence}
<textarea data-id="{item['id']}" rows="1" placeholder="Your answer, for responses.md"></textarea>
</article>"""


def challenge_card(ch, ruling):
    rows = ""
    for key, value in ch["fields"]:
        first, _, more = value.partition("\n")  # the first line sits after the key, the rest is indented under it
        value = (first + "\n" + textwrap.dedent(more)).strip("\n")
        body = f"<pre>{html.escape(value, quote=False)}</pre>" if key == "Proposal" and more else f"<p>{inline(' '.join(value.split()))}</p>"
        rows += f"<dt>{html.escape(key)}</dt><dd>{body}</dd>"
    r = ruling[0] if ruling else "not ruled"
    evidence = f'<details><summary>Verifier: {html.escape(r)}</summary><p>{inline(ruling[1])}</p></details>' if ruling else ""
    return f"""<article class="card challenge" id="{ch['id']}">
<header><a class="id" href="#{ch['id']}">{ch['id']}</a>{badge('suggestion (non-blocking)', 'cc')}{badge(r, 'ruling')}<strong>{inline(ch['title'])}</strong></header>
<dl>{rows}</dl>{evidence}
<textarea data-id="{ch['id']}" rows="1" placeholder="Your answer, for responses.md"></textarea>
</article>"""


def render(ws):
    def read(name):
        path = ws / name
        return path.read_text() if path.exists() else ""

    report, intent, units, simplifier, verifier, checks = (read(n) for n in ("report.md", "intent.md", "units.md", "simplifier.md", "verifier.md", "checks.md"))
    warnings = []
    items = read_items(intent + "\n" + units + "\n" + section(verifier, "Delta findings"), warnings)
    rulings, ch_rulings = read_rulings(verifier, warnings)
    warnings += [f"verifier.md rules on {i}, but no line for it was read from intent.md or units.md" for i in rulings if i not in items]

    findings, questions, rejected = [], [], []
    for item in items.values():
        ruling = rulings.get(item["id"])
        item["sev"] = ruling[1] if ruling and ruling[1] in SEVERITIES else item["raised"]
        verdict = ruling[0] if ruling else ""
        is_finding = item["id"].lstrip("R0123456789-").startswith("F")
        if verdict == "rejected":
            rejected.append((item["id"], item["what"], ruling[2]))
        elif (is_finding and verdict != "unproven") or verdict == "upgraded":
            item["label"] = label(item["sev"], True)
            findings.append(item)
        else:
            item["label"] = label(item["sev"], False)
            questions.append(item)
    rank = lambda item: (SEVERITIES.index(item["sev"]), item["id"])
    findings.sort(key=rank)
    questions.sort(key=rank)

    challenges = []
    for ch in read_challenges(simplifier):
        ruling = ch_rulings.get(ch["id"])
        if ruling and ruling[0] == "rejected":
            rejected.append((ch["id"], ch["title"], ruling[1]))
        else:
            challenges.append((ch, ruling))

    title = (re.search(r"(?m)^# (.+)$", report) or [None, ws.name])[1]
    recs = re.findall(r"(?m)^\*\*(?:Recommendation|Result):\s*([^*]+?)\*\*:?\s*(.*)", report)
    meta = (re.search(r"(?m)^Requirement:.*$", report) or [""])[0]
    purpose = section(intent, "Purpose")
    plan = section(report, "Manual test plan")
    plan_key = hashlib.sha256("\n".join((title, meta, plan)).encode()).hexdigest()[:16]
    runtime = section(report, "Needs runtime check")
    unit_rows = read_units(intent, units)

    counts = {s: sum(1 for f in findings if f["sev"] == s) for s in SEVERITIES}
    tiles = "".join(f'<div class="tile sev-{s}"><b>{counts[s]}</b><span>{s}</span></div>' for s in SEVERITIES)
    tiles += f'<div class="tile"><b>{len(questions)}</b><span>questions</span></div><div class="tile"><b>{len(challenges)}</b><span>challenges</span></div><div class="tile"><b>{len(rejected)}</b><span>rejected</span></div>'
    chips = "".join(f'<button class="chip on" data-sev="{s}">{s} {counts[s]}</button>' for s in SEVERITIES if counts[s])

    kinds = {"merge": "ok", "done": "ok", "request changes": "bad", "not done": "bad", "discuss": "warn"}
    rec_html = "".join(f'<p class="rec {kinds.get(word.strip().lower(), "warn")}"><b>{html.escape(word.strip())}</b> {inline(why)}</p>' for word, why in recs)
    for word, _ in recs:
        decision = word.strip().lower()
        if decision in ("merge", "done") and (counts["blocker"] or counts["major"] or any(q["sev"] in ("blocker", "major") for q in questions)):
            warnings.append(f"{word} conflicts with blocking findings or questions")
        elif decision == "merge" and (questions or challenges):
            warnings.append("Merge conflicts with open questions or challenges")
    unread = f'<div class="rec bad"><b>Report warnings ({len(warnings)})</b> Please check the source files.<ul>' + "".join(f"<li>{inline(w)}</li>" for w in warnings) + "</ul></div>" if warnings else ""
    unverified = "" if verifier else '<p class="rec warn"><b>Unverified</b> No verifier.md in this workspace: every id is shown as it was raised.</p>'

    sections = []

    def add(anchor, name, body, count=None):
        if body:
            n = f' <span class="n">{count}</span>' if count is not None else ""
            sections.append((anchor, name, f'<section id="{anchor}"><h2>{name}{n}</h2>{body}</section>'))

    add("findings", "Findings", (f'<div class="chips">{chips}</div>' if chips else "") + "".join(card(f, rulings.get(f["id"])) for f in findings), len(findings))
    add("earlier", "Earlier round", md(section(verifier, "Earlier round")))
    add("newwork", "New work", md(section(report, "New work")))
    add("questions", "Questions", "".join(card(q, rulings.get(q["id"])) for q in questions), len(questions))
    add("challenges", "Simplification challenges", "".join(challenge_card(ch, r) for ch, r in challenges), len(challenges))
    changed = "".join(f"<h3>{name}</h3>{md(body)}" for name, body in (
        ("Behavior map", section(intent, "Behavior map")), ("New / Changed / Broken", section(intent, "New / Changed / Broken")),
        ("Blast radius", section(intent, "Blast radius")), ("Scope", section(intent, "Scope")), ("Needed?", section(intent, "Needed?"))) if body)
    add("changed", "What changed", changed)
    add("checks", "Checks", md(re.sub(r"(?m)\A# .*\n", "", checks)))
    add("runtime", "Needs runtime check", (badge("FYI", "cc") + md(runtime)) if runtime else "")
    add("plan", "Manual test plan", md(plan, plan_key), len(re.findall(r"(?m)^[ \t]*\d+[.)]\s", plan)) or None)
    if unit_rows:
        rows = "".join(
            f'<tr><td><code>{u["id"]}</code></td><td>{inline(u["intent"])}<details><summary>Evidence and files</summary><p class="files">{inline(u["files"])}</p>'
            + md(re.sub(r"(?m)^([A-Z][A-Za-z ]{2,14}):[ \t]*", r"\n**\1:** ", u["detail"])) + f'</details></td><td>{html.escape(u["area"])}</td><td>{badge(u["verdict"], "verdict")}</td></tr>'
            for u in unit_rows)
        add("units", "Change units", f'<div class="scroll"><table class="units"><thead><tr><th>ID</th><th>Intent</th><th>Area</th><th>Verdict</th></tr></thead><tbody>{rows}</tbody></table></div>', len(unit_rows))
    add("backlog", "Backlog", md(section(report, "Backlog")))
    add("rejected", "Rejected by the verifier", "<p>Shown so a wrong rejection can be caught. These do not count toward the result.</p>" + "".join(
        f'<details><summary><code>{i}</code> {inline(what[:160])}</summary><p>{inline(why)}</p></details>' for i, what, why in rejected), len(rejected))

    nav = "".join(f'<a href="#{a}">{n}</a>' for a, n, _ in sections)
    values = {
        "{{title}}": html.escape(title), "{{rec}}": unread + rec_html + unverified, "{{meta}}": inline(re.sub(r"\s{2,}", "  ·  ", meta.strip())), "{{purpose}}": md(purpose),
        "{{tiles}}": tiles, "{{nav}}": nav, "{{sections}}": "\n".join(s for _, _, s in sections),
        "{{generated}}": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "{{workspace}}": html.escape(str(ws)),
    }
    page = re.sub(r"\{\{\w+\}\}", lambda m: values[m[0]], PAGE)
    return page, warnings


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{title}}</title>
<style>
:root{--bg:#faf9f6;--panel:#fff;--ink:#1d1c1a;--muted:#6a6862;--line:#e3e0d8;--code:#f1efe9;--accent:#0f5c5c;
--blocker:#b42318;--major:#b54708;--minor:#1d5fa8;--nit:#7a7972;--ok:#1a7f4b}
@media (prefers-color-scheme:dark){:root{--bg:#171715;--panel:#1f1f1c;--ink:#ecebe6;--muted:#a09e96;--line:#34332f;--code:#2a2926;--accent:#6fc7c0;
--blocker:#f97066;--major:#f5a55b;--minor:#7ab3ee;--nit:#a09e96;--ok:#5fcf93}}
*{box-sizing:border-box}html{scroll-padding-top:3.5rem}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
main{max-width:60rem;margin:0 auto;padding:2rem 1.25rem 5rem}
h1{font-size:1.6rem;line-height:1.25;margin:0 0 .5rem}h2{font-size:1.15rem;margin:2.75rem 0 1rem;padding-bottom:.4rem;border-bottom:1px solid var(--line)}
h3,h4{font-size:.95rem;margin:1.5rem 0 .5rem}p{margin:.5rem 0}a{color:var(--accent)}
code,pre,.id{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.86em}
code{background:var(--code);padding:.08em .3em;border-radius:3px;overflow-wrap:anywhere}
pre{background:var(--code);padding:.75rem;border-radius:6px;overflow-x:auto;white-space:pre-wrap;margin:.5rem 0}
.meta{color:var(--muted);font-size:.9rem}.n{color:var(--muted);font-weight:400;font-size:.9rem;margin-left:.25rem}
.rec{padding:.7rem .9rem;border-radius:6px;border:1px solid var(--line);border-left-width:4px;background:var(--panel)}
.rec.ok{border-left-color:var(--ok)}.rec.bad{border-left-color:var(--blocker)}.rec.warn{border-left-color:var(--major)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(6.5rem,1fr));gap:.6rem;margin:1.25rem 0}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:.6rem .8rem}
.tile b{display:block;font-size:1.5rem;line-height:1.2;font-variant-numeric:tabular-nums}.tile span{color:var(--muted);font-size:.82rem}
.tile.sev-blocker b{color:var(--blocker)}.tile.sev-major b{color:var(--major)}.tile.sev-minor b{color:var(--minor)}.tile.sev-nit b{color:var(--nit)}
nav{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);display:flex;gap:1.1rem;overflow-x:auto;padding:.7rem 1.25rem;font-size:.88rem;white-space:nowrap}
nav a{color:var(--muted);text-decoration:none}nav a:hover{color:var(--ink)}
.chips{display:flex;gap:.4rem;flex-wrap:wrap;margin-bottom:.9rem}
.chip,.copy{font:inherit;font-size:.82rem;border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:999px;padding:.25rem .7rem;cursor:pointer}
.chip:not(.on){color:var(--muted);text-decoration:line-through;background:transparent}
.card{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--nit);border-radius:6px;padding:.8rem 1rem;margin:.7rem 0}
.card.sev-blocker{border-left-color:var(--blocker)}.card.sev-major{border-left-color:var(--major)}.card.sev-minor{border-left-color:var(--minor)}.card.challenge{border-left-color:var(--accent)}
.card header{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin-bottom:.3rem}.card .id{font-weight:600;text-decoration:none;color:var(--ink)}
.unit{color:var(--muted);font-size:.82rem;margin-left:auto}
.badge{white-space:nowrap;font-size:.72rem;border:1px solid var(--line);border-radius:4px;padding:.05rem .4rem;color:var(--muted)}
.badge.cc{color:var(--ink)}.badge.cc.blocking{color:var(--blocker);border-color:currentColor;font-weight:600}
.sev-blocker .badge.sev{color:var(--blocker);border-color:currentColor}.sev-major .badge.sev{color:var(--major);border-color:currentColor}.sev-minor .badge.sev{color:var(--minor);border-color:currentColor}
.ask{margin:.6rem 0;padding:.5rem .7rem;background:var(--code);border-radius:6px}.label{display:block;font-size:.72rem;color:var(--muted);margin-bottom:.15rem}
details{margin:.4rem 0}summary{cursor:pointer;color:var(--muted);font-size:.86rem}details[open]>summary{color:var(--ink)}
textarea{width:100%;margin-top:.5rem;font:inherit;font-size:.88rem;color:var(--ink);background:transparent;border:1px dashed var(--line);border-radius:6px;padding:.4rem .6rem;resize:vertical}
textarea:focus{outline:2px solid var(--accent);outline-offset:1px;border-style:solid}
dl{margin:.4rem 0;display:grid;grid-template-columns:8.5rem 1fr;gap:.3rem .9rem}dt{color:var(--muted);font-size:.84rem;padding-top:.1rem}dd{margin:0;min-width:0}dd p{margin:0}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.9rem}th,td{text-align:left;vertical-align:top;padding:.45rem .6rem;border-bottom:1px solid var(--line)}
.units td:first-child{white-space:nowrap}th{color:var(--muted);font-weight:500;font-size:.82rem}.files{color:var(--muted);font-size:.86rem}
.plan{padding-left:1.4rem}.plan li{margin:.45rem 0}.plan label{display:flex;gap:.6rem;align-items:flex-start;cursor:pointer}.plan input{margin-top:.3rem}.plan input:checked+span{color:var(--muted);text-decoration:line-through}
.bar{position:fixed;right:1rem;bottom:1rem;display:none}.bar.show{display:block}.copy{background:var(--accent);color:var(--bg);border-color:var(--accent);padding:.5rem 1rem;font-size:.88rem}
footer{color:var(--muted);font-size:.8rem;margin-top:3rem}
@media (max-width:640px){dl{grid-template-columns:1fr}.unit{margin-left:0}}
@media print{nav,.chips,textarea,.bar{display:none}details>*{display:block}.card{break-inside:avoid}}
</style></head><body>
<nav>{{nav}}</nav>
<main>
<h1>{{title}}</h1>
<p class="meta">{{meta}}</p>
{{rec}}
{{purpose}}
<div class="tiles">{{tiles}}</div>
{{sections}}
<footer>Generated {{generated}} from <code>{{workspace}}</code>. Answers and ticks are kept in this browser only.</footer>
</main>
<div class="bar"><button class="copy">Copy answers for responses.md</button></div>
<script>
// Some browsers refuse storage for a local file: the page then works without remembering.
const key = "review:" + location.pathname, bar = document.querySelector(".bar");
let saved = {};
try { saved = JSON.parse(localStorage.getItem(key) || "{}"); } catch (e) {}
const store = () => { try { localStorage.setItem(key, JSON.stringify(saved)); } catch (e) {} };
const answers = () => [...document.querySelectorAll("textarea")].filter(t => t.value.trim());
document.querySelectorAll("textarea").forEach(t => {
  t.value = (saved.answers || {})[t.dataset.id] || "";
  t.addEventListener("input", () => { (saved.answers ||= {})[t.dataset.id] = t.value; store(); bar.classList.toggle("show", answers().length > 0); });
});
bar.classList.toggle("show", answers().length > 0);
document.querySelectorAll("[data-plan]").forEach(c => {
  c.checked = !!(saved.plan || {})[c.dataset.plan];
  c.addEventListener("change", () => { (saved.plan ||= {})[c.dataset.plan] = c.checked; store(); });
});
document.querySelectorAll(".chip").forEach(chip => chip.addEventListener("click", () => {
  chip.classList.toggle("on");
  document.querySelectorAll('#findings .card[data-sev="' + chip.dataset.sev + '"]').forEach(c => c.hidden = !chip.classList.contains("on"));
}));
document.querySelector(".copy").addEventListener("click", e => {
  const day = new Date().toISOString().slice(0, 10);
  const text = answers().map(t => t.dataset.id + ": decided: " + t.value.trim().replace(/\\s+/g, " ") + " (" + day + ")").join("\\n");
  navigator.clipboard.writeText(text).then(() => { e.target.textContent = "Copied " + answers().length + " lines"; setTimeout(() => e.target.textContent = "Copy answers for responses.md", 1800); });
});
</script>
</body></html>
"""


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    workspace = Path(sys.argv[1]).resolve()
    page, problems = render(workspace)
    (workspace / "report.html").write_text(page)
    for problem in problems:
        print("warning: " + problem, file=sys.stderr)
    print(workspace / "report.html")
