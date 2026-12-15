"""Parse the Obsidian past-paper notes into data/questions.json and data/categories.json.

Stdlib only. Run from anywhere:
    python tools/parse.py [--vault C:/seif/Library/Informatics]

Each `### ` heading inside a `## Subiectul ...` section is one item. The pseudocode
block (the item whose body has a) / b) / c) / d) sub-parts) is split into one item per
sub-part, which is how the vault counts its 1,120 items.
"""
import json
import os
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
VAULT = Path(sys.argv[sys.argv.index("--vault") + 1]) if "--vault" in sys.argv else Path("C:/seif/Library/Informatics")
PAPERS = VAULT / "Past papers"
CATS = VAULT / "Bac categories"
GUIDE = VAULT / "Perfect 10 guide - Bac informatics.md"

# canonical category id -> (display name, note file, colour)
CATEGORIES = [
    ("expr", "Expressions & operators", "Bac category - Expressions & operators.md", "#f59e0b"),
    ("pseudo", "Pseudocode tracing", "Bac category - Pseudocode tracing.md", "#8b5cf6"),
    ("rec", "Recursion & subprograms", "Bac category - Recursion & subprograms.md", "#ec4899"),
    ("back", "Backtracking & combinatorics", "Bac category - Backtracking & combinatorics.md", "#f97316"),
    ("struct", "Structs", "Bac category - Structs.md", "#14b8a6"),
    ("str", "Strings", "Bac category - Strings.md", "#3b82f6"),
    ("mat", "2D arrays", "Bac category - 2D arrays.md", "#22c55e"),
    ("arr", "Arrays & frequency vectors", "Bac category - Arrays 1D & frequency vectors.md", "#84cc16"),
    ("num", "Number algorithms", "Bac category - Number algorithms.md", "#eab308"),
    ("file", "Text files & efficiency", "Bac category - Text files & efficiency.md", "#ef4444"),
    ("gu", "Graphs (undirected)", "Bac category - Graphs undirected.md", "#06b6d4"),
    ("gd", "Graphs (directed)", "Bac category - Graphs directed.md", "#6366f1"),
    ("tree", "Trees", "Bac category - Trees.md", "#10b981"),
]


def cat_id(raw):
    s = (raw or "").lower()
    rules = [
        ("pseudo", ["pseudocode"]),
        ("gd", ["directed"]),  # check before undirected
        ("gu", ["undirected", "graphs (undirected)"]),
        ("tree", ["tree"]),
        ("expr", ["expression", "operator"]),
        ("rec", ["recursion", "subprogram"]),
        ("back", ["backtracking", "combinator"]),
        ("struct", ["struct"]),
        ("str", ["string"]),
        ("mat", ["2d", "matri"]),
        ("arr", ["arrays (1d)", "1d", "frequency"]),
        ("num", ["number"]),
        ("file", ["text file", "efficien"]),
    ]
    if "undirected" in s:
        return "gu"
    for cid, keys in rules:
        if any(k in s for k in keys):
            return cid
    return None


def read(p):
    return p.read_text(encoding="utf-8")


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    fm = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip()
        text = text[m.end():]
    return fm, text


def wikilinks_to_text(s):
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", s)
    return re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)


# ---------------------------------------------------------------- category tables
def load_category_tables():
    """(paper, item) -> {cat, pts, skill, trap} from the 'Every past item' tables."""
    table = {}
    cats_out = []
    for cid, name, fname, colour in CATEGORIES:
        text = read(CATS / fname)
        _, body = frontmatter(text)
        master = []
        m = re.search(r"## What you must master\n(.*?)\n## ", body, re.S)
        if m:
            for line in m.group(1).splitlines():
                if line.startswith("- "):
                    master.append(wikilinks_to_text(line[2:].strip()))
        intro = ""
        m2 = re.search(r"^\*\*(\d+) items\*\*.*?worth about \*\*(\d+) points\*\*", body, re.M)
        count, points = (int(m2.group(1)), int(m2.group(2))) if m2 else (0, 0)
        for line in body.splitlines():
            if line.startswith("| 20") or line.startswith("| 19"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) >= 5:
                    paper = wikilinks_to_text(cells[1])
                    item = cells[2]
                    try:
                        pts = int(re.sub(r"[^\d]", "", cells[3]) or 0)
                    except ValueError:
                        pts = 0
                    table[(paper, item)] = {"cat": cid, "pts": pts, "skill": cells[4],
                                            "trap": cells[5] if len(cells) > 5 else ""}
        cats_out.append({"id": cid, "name": name, "color": colour, "note": fname[:-3],
                         "master": master, "vaultItems": count, "vaultPoints": points})
    return table, cats_out


# ---------------------------------------------------------------- items
HEAD_RE = re.compile(r"^###\s+(I{1,3})\.(\d+)\b\.?\s*(.*)$")
FIELD_RE = re.compile(r"^\*\*(Asked|Answer|Key idea / trap|Key idea|Trap|Study)([^*:]*):?\*\*:?\s*(.*)$")
SUB_RE = re.compile(r"^(?:[-*]\s+)?\*\*([a-d])\)\s*(?:\((\d+)\s*p[^)]*\))?\s*\*\*\s*(.*)$")
SUB_RE2 = re.compile(r"^(?:[-*]\s+)?\*\*([a-d])\)\*\*\s*(?:\((\d+)\s*p[^)]*\))?\s*(.*)$")


def split_title(rest):
    cat = None
    m = re.search(r"\s*·\s*category:\s*(.+)$", rest)
    if m:
        cat = m.group(1).strip()
        rest = rest[: m.start()]
    rest = re.sub(r"^[—–-]\s*", "", rest.strip())
    pts = None
    m = re.search(r"\s*\((\d+)\s*p\)\s*$", rest)
    if m:
        pts = int(m.group(1))
        rest = rest[: m.start()]
    return rest.strip(), cat, pts


def extract_fields(lines):
    """Return dict of field -> text and list of 'free' lines (before first field)."""
    split = []
    for ln in lines:
        split += re.split(r"\s+(?=\*\*(?:Answer|Key idea / trap|Key idea|Study)[^*]*:?\*\*)", ln)
    lines = split
    fields = {}
    cur = None
    free = []
    for ln in lines:
        m = FIELD_RE.match(ln)
        if m:
            key = m.group(1)
            key = {"Key idea / trap": "trap", "Key idea": "trap", "Trap": "trap"}.get(key, key.lower())
            cur = key
            val = ((m.group(2).strip() + " ") if m.group(2).strip() else "") + m.group(3)
            fields[cur] = (fields[cur] + "\n" + val) if cur in fields else val
            continue
        if cur is None:
            free.append(ln)
        else:
            fields[cur] += "\n" + ln
    return {k: v.strip() for k, v in fields.items()}, free


def find_subparts(text):
    """Split text into (stem, [(letter, pts, body)]) on a)/b)/c)/d) bold markers."""
    lines = text.split("\n")
    idx = []
    in_code = False
    for i, ln in enumerate(lines):
        if ln.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = SUB_RE.match(ln.strip()) or SUB_RE2.match(ln.strip())
        if m:
            idx.append((i, m.group(1), int(m.group(2)) if m.group(2) else None, m.group(3)))
    letters = [x[1] for x in idx]
    if len(idx) < 3 or letters[:2] != ["a", "b"]:
        return text, []
    stem = "\n".join(lines[: idx[0][0]]).strip()
    parts = []
    for n, (i, letter, pts, first) in enumerate(idx):
        end = idx[n + 1][0] if n + 1 < len(idx) else len(lines)
        body = "\n".join([first] + lines[i + 1: end]).strip()
        parts.append((letter, pts, body))
    return stem, parts


MCQ_RE = re.compile(r"^\*\*\s*([a-dA-D])(?:\.|\*\*|\s)")


def correct_letter(answer):
    a = answer.strip()
    m = MCQ_RE.match(a)
    if m:
        return m.group(1)
    m = re.match(r"^\*\*\s*([a-dA-D])\.?\s", a)
    if m:
        return m.group(1)
    return None


OPT_RE = re.compile(r"(?:^|\s|\()([a-dA-D])[\)\.]\s+(.+?)(?=(?:\s|;|,)\s*[a-dA-D][\)\.]\s|$)")


def extract_options(asked):
    """Options only when the statement lists at least three labelled choices."""
    opts = {}
    for m in re.finditer(r"(?:(?<=\s)|^|(?<=\())([a-dA-D])\)\s+([^;]+?)(?=\s*(?:;|,)?\s+[a-dA-D]\)\s|\s*$|\?)", asked):
        opts[m.group(1).lower()] = m.group(2).strip().rstrip(";,")
    if len(opts) >= 3 and list(opts)[:3] == ["a", "b", "c"]:
        return [{"letter": k, "text": v} for k, v in opts.items()]
    return None


def code_blocks(s):
    return re.findall(r"```(\w*)\n(.*?)```", s, re.S)


def first_para(text):
    out = []
    for ln in text.split("\n"):
        if ln.strip().startswith("```") or (out and not ln.strip()):
            break
        if ln.strip():
            out.append(ln)
    return "\n".join(out).strip()


def subpart_prompt(letter, body, layout_old):
    """A question for a pseudocode sub-part without giving away the answer."""
    plain = body.split("\n")[0]
    has_cpp = "```cpp" in body
    if has_cpp and not re.search(r"→|->", plain[:60]):
        return "Write the **C++ program** that matches the pseudocode."
    low = plain.lower()
    if re.search(r"(repet|cât timp|cat timp|pentru|while|loop|structur|guard|rewrite|replace)", low) and "```" in body and not has_cpp:
        return "Rewrite the pseudocode with the **other kind of loop** requested (keep it equivalent). " + \
            re.split(r"[:—]", plain, maxsplit=1)[0].strip().rstrip(".") + "."
    head = re.split(r"→|⇒|\*\*|=>", plain, maxsplit=1)[0].strip().rstrip(",:;. ")
    # keep only the given data, not the start of the worked solution
    if ": " in head:
        pre, post = head.split(": ", 1)
        keep = letter == "b" and re.search(r"output|print", post) and not re.search(r"output|print", pre)
        if len(pre) >= 3 and not keep:
            head = pre.strip()
    head = re.split(r"\.\s|,? so\b|;\s| the maximum\b| skip\b", head, maxsplit=1)[0].strip().rstrip(",:; ")
    if re.search(r"\biff\b|⇔|\bexactly when\b", head):
        head = ""
    if letter in "ab" and 4 <= len(head) <= 160 and not has_cpp:
        if letter == "a":
            return f"Trace it: what is printed for **{head}**?"
        return f"Find the input values: **{head}** → ?"
    if "→" in plain:
        q = plain.split("→")[0].strip().rstrip(",:")
        if letter == "a":
            return f"Trace it: what is printed for **{q}**?"
        return f"Find the input values: **{q}** → ?"
    if letter == "a":
        return "Trace the algorithm: what does it print for the given input?"
    if letter == "b":
        return "Find input values that produce the required output."
    if letter in "cd":
        return "Rewrite / implement as required by this sub-item (C++ program or the equivalent loop)."
    return plain


def parse_paper(path, cat_table):
    text = read(path)
    fm, body = frontmatter(text)
    paper = path.stem
    year = int(fm.get("year", paper[:4]))
    session = fm.get("session", "")
    layout_old = "(30 p)" in body.split("## Subiectul I", 1)[-1][:20]
    items, unparsed = [], []
    subject = None
    cur = None
    sections = re.split(r"^(##\s.*)$", body, flags=re.M)
    for chunk in sections:
        if chunk.startswith("## "):
            m = re.match(r"## Subiectul (?:al )?(I{1,3})(?:-lea)?", chunk)
            subject = m.group(1) if m else None
            continue
        if not subject:
            continue
        for block in re.split(r"^(?=### )", chunk, flags=re.M):
            if not block.startswith("### "):
                continue
            head, _, rest = block.partition("\n")
            m = HEAD_RE.match(head)
            if not m:
                unparsed.append(f"{paper}: {head}")
                continue
            subj, num, tail = m.group(1), m.group(2), m.group(3)
            title, cat_raw, pts = split_title(tail)
            rest = rest.strip()
            fields, free = extract_fields(rest.split("\n"))
            # "Category: X." line inside the body (older pseudocode items)
            for ln in rest.split("\n"):
                mm = re.match(r"^Category:\s*(.+?)\.?$", ln.strip())
                if mm and not cat_raw:
                    cat_raw = mm.group(1)
            item_code = f"{subj}.{num}"
            raw_body = rest
            stem_src = fields.get("answer", "") if fields else ""
            # sub-parts can be in the Answer field or the free text (new layout)
            search_text = raw_body
            stem, parts = find_subparts(search_text)
            base = {
                "year": year, "session": session, "paper": paper, "subject": subj,
                "title": wikilinks_to_text(title), "layoutOld": layout_old,
            }
            if parts:
                # shared statement: Asked field, else the free text before the parts
                asked = fields.get("asked") or ""
                stem_clean = re.sub(r"^\*\*Asked:\*\*\s*", "", stem, flags=re.M)
                stem_clean = re.sub(r"^Category:.*$", "", stem_clean, flags=re.M).strip()
                if not asked:
                    asked = stem_clean
                elif stem_clean and stem_clean not in asked:
                    asked = stem_clean
                asked = re.sub(r"^Category:.*$", "", asked, flags=re.M).strip() or base["title"]
                trap = fields.get("trap", "")
                study = fields.get("study", "")
                for letter, ppts, pbody in parts:
                    # strip trailing shared fields from the last part
                    pbody = re.split(r"\n\*\*(?:Key idea / trap|Key idea|Study|Trap):?\*\*", pbody)[0].strip()
                    key = f"{item_code}{letter}"
                    tinfo = cat_table.get((paper, key)) or cat_table.get((paper, item_code)) or {}
                    cid = tinfo.get("cat") or cat_id(cat_raw) or "pseudo"
                    mt = re.search(r"\*\*Trap[^*]*\*\*:?\s*(.*)", pbody)
                    items.append({
                        **base,
                        "title": f"{base['title']} · part {letter})",
                        "id": f"{paper}|{key}".replace(" ", "_"),
                        "item": key,
                        "category": cid,
                        "points": ppts or tinfo.get("pts") or 6,
                        "asked": asked,
                        "prompt": subpart_prompt(letter, pbody, layout_old),
                        "options": None, "correct": None,
                        "answer": wikilinks_to_text(pbody),
                        "trap": wikilinks_to_text(trap or (mt.group(1) if mt else "") or tinfo.get("trap", "")),
                        "skill": tinfo.get("skill", ""),
                        "code": [c for _, c in code_blocks(pbody)],
                        "study": wikilinks_to_text(study),
                        "kind": "open",
                    })
                continue
            tinfo = cat_table.get((paper, item_code), {})
            cid = cat_id(cat_raw) or tinfo.get("cat")
            if not cid:
                unparsed.append(f"{paper}: {head}  [no category]")
                cid = "expr"
            asked = fields.get("asked", "")
            answer = fields.get("answer", "")
            trap = fields.get("trap", "")
            study = fields.get("study", "")
            if not answer and "\n" in asked:
                # answer written straight after the statement (code block, no **Answer:**)
                first, _, more = asked.partition("\n")
                asked, answer = first.strip(), more.strip()
            if not answer:
                # new layout: free prose + code + Barem/Trap lines
                free_text = "\n".join(free).strip()
                answer = free_text
                mt = re.search(r"^\**Trap[^:\n]*:?\**:?\s*(.+)$", free_text, re.M)
                if mt and not trap:
                    trap = mt.group(1).strip("* ")
                if not asked:
                    asked = title
            if not pts:
                mp = re.search(r"\((\d+)\s*p\)", asked)
                pts = int(mp.group(1)) if mp else None
            pts = pts or tinfo.get("pts") or (4 if subj == "I" else 6 if subj == "II" else 10)
            letter = correct_letter(answer)
            if not letter and pts == 4:
                ml = re.search(r"(?:\*\*Answer:?\s*|→\s*\*\*|\*\*\s*)([a-dA-D])(?:\*\*|\s*\(|\.\*\*|\)\*\*)", answer)
                letter = ml.group(1) if ml else None
            asked = re.sub(r"^Category:.*$", "", asked, flags=re.M).strip()
            if not asked:
                asked = title
            partial = False
            if asked.strip() == title.strip():
                partial = True
                para = first_para(answer)
                setup = re.split(r"→|⇒|\*\*|\s=\s", para, maxsplit=1)[0].strip().rstrip(",;:(")
                if subj != "III" and len(setup) >= 20 and not setup.startswith("```") and len(setup) < 400:
                    asked = setup + " …"
            opts = extract_options(asked) if letter else None
            kind = "mcq" if (letter and opts) else ("mcq-open" if letter else "open")
            if kind == "mcq":
                mm = re.search(r"(?:^|\s|\()a\)\s", asked)
                if mm:
                    asked = asked[: mm.start()].rstrip(" ?:(.") + "?"
            items.append({
                **base,
                "id": f"{paper}|{item_code}".replace(" ", "_"),
                "item": item_code,
                "category": cid,
                "points": pts,
                "asked": wikilinks_to_text(asked),
                "prompt": "",
                "options": opts,
                "correct": letter.upper() if letter else None,
                "answer": wikilinks_to_text(answer),
                "trap": wikilinks_to_text(trap or tinfo.get("trap", "")),
                "skill": tinfo.get("skill", ""),
                "code": [c for _, c in code_blocks(answer)],
                "study": wikilinks_to_text(study),
                "kind": kind,
                "partial": partial,
                "thin": asked.strip() == title.strip(),
            })
    return items, unparsed


def paper_order_key(p):
    s = p["session"].lower() + " " + p["paper"].lower()
    rank = 0
    if "model" in s:
        rank = 0
    elif "simulation" in s:
        rank = 1
    elif "june" in s or "var" in s:
        rank = 2
    elif "august" in s:
        rank = 3
    return (-p["year"], rank, p["paper"])


def merge_official(all_items):
    """Overlay the official statements / options transcribed in data/official/*.json."""
    byid = {i["id"]: i for i in all_items}
    stats = {"statement": 0, "mcq": 0, "typed": 0, "files": 0, "unknown": 0}
    for f in sorted((HERE / "data" / "official").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        stats["files"] += 1
        pid = d["paper"].replace(" ", "_")
        for label, o in d.get("items", {}).items():
            it = byid.get(f"{pid}|{label}")
            if not it:
                stats["unknown"] += 1
                print("  official item not in notes:", f.name, label)
                continue
            if o.get("statement"):
                it["statement"] = o["statement"].strip()
                it["thin"] = False
                it["partial"] = False
                stats["statement"] += 1
            opts = o.get("options") or []
            if len(opts) >= 2 and o.get("correct"):
                it["options"] = [{"letter": x["letter"].lower(), "text": x["text"]} for x in opts]
                it["correct"] = o["correct"].strip().upper()[:1]
                it["kind"] = "mcq"
                stats["mcq"] += 1
            elif it["kind"] == "open":
                acc = [a for a in ([o.get("typed_answer")] + list(o.get("accepted") or [])) if a]
                if acc:
                    it["typed"] = [str(a) for a in acc]
                    it["kind"] = "typed"
                    stats["typed"] += 1
    print("official merge:", stats)


def main():
    cat_table, cats = load_category_tables()
    all_items, all_unparsed = [], []
    papers = []
    files = sorted(f for f in PAPERS.glob("*.md") if f.name != "Past papers index.md")
    for f in files:
        items, unp = parse_paper(f, cat_table)
        all_items += items
        all_unparsed += unp
        if items:
            papers.append({"paper": f.stem, "year": items[0]["year"], "session": items[0]["session"],
                           "layoutOld": items[0]["layoutOld"], "items": [i["id"] for i in items],
                           "points": sum(i["points"] for i in items)})
    papers.sort(key=paper_order_key)
    merge_official(all_items)
    # category point weights from the current format (2019+)
    weights = {c["id"]: 0 for c in cats}
    for it in all_items:
        if it["year"] >= 2019:
            weights[it["category"]] += it["points"]
    for c in cats:
        c["weight"] = weights[c["id"]]
        c["count"] = sum(1 for i in all_items if i["category"] == c["id"])
    guide = read(GUIDE)
    _, guide_body = frontmatter(guide)
    out = HERE / "data"
    out.mkdir(exist_ok=True)
    (out / "questions.json").write_text(json.dumps({"version": 1, "items": all_items, "papers": papers},
                                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "categories.json").write_text(json.dumps({"categories": cats,
                                                     "guide": wikilinks_to_text(guide_body)},
                                                    ensure_ascii=False, indent=1), encoding="utf-8")
    target = 1120
    print(f"papers: {len(papers)}  items parsed: {len(all_items)} / {target} ({100*len(all_items)/target:.1f}%)")
    kinds = {}
    for it in all_items:
        kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    print("kinds:", kinds)
    print("categories:", {c["id"]: c["count"] for c in cats})
    empty = [i["id"] for i in all_items if not i["answer"].strip()]
    print("items with empty answer:", len(empty), empty[:20])
    print("unparsed headings:", len(all_unparsed))
    for u in all_unparsed:
        print("  ", u)
    if "--sample" in sys.argv:
        random.seed(int(sys.argv[sys.argv.index("--sample") + 1]))
        for it in random.sample(all_items, 10):
            print("-" * 70)
            print(it["id"], it["category"], it["points"], it["kind"], it["correct"])
            print("ASKED:", it["asked"][:200].replace("\n", " "))
            print("PROMPT:", it["prompt"][:150])
            print("ANSWER:", it["answer"][:200].replace("\n", " "))
            print("TRAP:", it["trap"][:150].replace("\n", " "))


if __name__ == "__main__":
    main()
