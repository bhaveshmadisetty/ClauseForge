"""Fill the official Innodata template with ClauseForge content. Numbers are read from evidence/.

    python deck/build_deck.py      ->  deck/ClauseForge_LastOfUs.pptx
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
TEMPLATE = ROOT / "deck" / "template.pptx"
OUT = ROOT / "deck" / "ClauseForge_LastOfUs.pptx"

NAVY = RGBColor(0x0F, 0x10, 0x16)
INK = RGBColor(0x1F, 0x1F, 0x1F)
MUTED = RGBColor(0x5A, 0x60, 0x6B)
BLUE = RGBColor(0x1D, 0x5F, 0xC4)
ORANGE = RGBColor(0xE8, 0x7B, 0x1E)
TINT = RGBColor(0xEE, 0xF3, 0xFB)
WARM = RGBColor(0xFD, 0xF1, 0xE6)
GREEN = RGBColor(0x1E, 0x8E, 0x4E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"


def J(p, default=None):
    try:
        return json.loads((EV / p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


# ---------------------------------------------------------------- evidence
records = [json.loads(p.read_text()) for p in sorted((EV / "_cells").glob("*/record.json"))]
accepted = [r for r in records if r.get("accepted")]
cost = sum(r.get("llm_cost_usd", 0) for r in records)
mut_total = sum(len(r.get("mutants", {})) for r in accepted)
mut_killed = sum(sum(v == "killed" for v in r.get("mutants", {}).values()) for r in accepted)
clauses = sum(r["stats"]["clauses"] for r in accepted)
f2p = sum(r["stats"]["f2p"] for r in accepted)
repairs = sum(len([a for a in r["attempts"] if not a.get("amendment")]) - 1 for r in records)
first = [r for r in records if r.get("variant", 1) == 1]
amends = [(r, am) for r in records for am in r.get("amendments", [])]
amend_ok = sum(am["accepted"] for _, am in amends)
cx = {k: v for r in accepted for k, v in r.get("counterexamples", {}).items()}
harbor_ok = sum(r.get("harbor", {}).get("nop", {}).get("reward") == 0.0 and
                r.get("harbor", {}).get("oracle", {}).get("reward") == 1.0 for r in accepted)
ck = J("crosskill.json", {})
st = J("gate_selftest.json", {})
bs = J("blind_solve.json", {})
blind_n = bs.get("tasks", 0)
blind_full = bs.get("fully_solved", 0)
blind_mean = bs.get("mean_reward", 0)
blind_cost = sum(x.get("est_cost_usd", 0) for x in bs.get("results", []))
bh = J("blind_solve_haiku.json", {})
haiku_n, haiku_full = bh.get("tasks", 0), bh.get("fully_solved", 0)
prev_grade = J("byte-size-param-type/grade_previous-reference.json", {})
audit = J("audit.json", {}) or {}
calib = J("audit_calibration.json", []) or []


# ---------------------------------------------------------------- helpers
def text(slide, x, y, w, h, runs, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None):
    """runs: str | list of paragraphs; a paragraph is str or list of (text, {opts})."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", FONT)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def box(slide, x, y, w, h, fill=TINT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.12
    s.text_frame.text = ""
    return s


def card(slide, x, y, w, h, title, body, fill=TINT, title_color=BLUE, size=12, badge=None):
    box(slide, x, y, w, h, fill)
    tx = x + 0.15
    if badge:
        c = box(slide, x + 0.15, y + 0.15, 0.36, 0.36, title_color, shape=MSO_SHAPE.OVAL)
        text(slide, x + 0.15, y + 0.15, 0.36, 0.36, badge, size=12, color=WHITE, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        tx = x + 0.62
    text(slide, tx, y + 0.15, w - (tx - x) - 0.12, 0.4, title, size=13.5, color=title_color, bold=True,
         anchor=MSO_ANCHOR.MIDDLE if badge else MSO_ANCHOR.TOP)
    text(slide, x + 0.15, y + 0.6, w - 0.3, h - 0.7, body, size=size, color=INK)


def stat(slide, x, y, w, value, label, color=BLUE):
    text(slide, x, y, w, 0.6, value, size=30, color=color, bold=True)
    text(slide, x, y + 0.62, w, 0.5, label, size=11, color=MUTED)


def arrow(slide, x1, y1, x2, y2, color=MUTED):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(1.75)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


def set_heading(shape, heading, size=20):
    """Keep the template's heading text box (and its font), replace its content with the fixed heading."""
    tf = shape.text_frame
    p0 = tf.paragraphs[0]
    rpr = None
    for r in p0.runs:
        rpr = copy.deepcopy(r._r.find(qn("a:rPr")))
        break
    for p in list(tf.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    for r in list(p0.runs):
        r._r.getparent().remove(r._r)
    for br in p0._p.findall(qn("a:br")):
        p0._p.remove(br)
    # drop bullets from the heading paragraph
    ppr = p0._p.find(qn("a:pPr"))
    if ppr is not None:
        for tag in ("a:buChar", "a:buAutoNum", "a:buFont", "a:buSzPts", "a:buClr"):
            for el in ppr.findall(qn(tag)):
                ppr.remove(el)
        ppr.insert(0, ppr.makeelement(qn("a:buNone"), {}))
        ppr.set("indent", "0"); ppr.set("marL", "0")
    r = p0.add_run()
    if rpr is not None:
        r._r.insert(0, rpr)
    r.text = heading
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = NAVY
    shape.top = Inches(0.78)
    shape.left = Inches(0.34)
    shape.height = Inches(0.45)


def heading_box(slide):
    return [s for s in slide.shapes if s.has_text_frame and s.text_frame.text.strip()][0]


def remove(shape):
    shape._element.getparent().remove(shape._element)


# ---------------------------------------------------------------- build
prs = Presentation(str(TEMPLATE))
S = prs.slides
TOP = 1.4         # content starts below heading
BOTTOM = 5.30     # stays above the template's bottom bar

# 1. Title ---------------------------------------------------------------
s = S[0]
fields = {"Team Name :": "Last of Us", "Team Leader Name :": "Bhavesh Madisetty",
          "Problem Statement :": "Track 1 – Coding Task Factory (pallets/click)"}
for sh in s.shapes:
    if sh.has_text_frame and sh.text_frame.text.strip() in fields:
        key = sh.text_frame.text.strip()
        p = sh.text_frame.paragraphs[0]
        r0 = p.runs[0]
        r = p.add_run()
        r._r.insert(0, copy.deepcopy(r0._r.find(qn("a:rPr"))))
        r.text = "  " + fields[key]
        r.font.bold = True
        r.font.color.rgb = BLUE
text(s, 6.55, 3.55, 3.1, 0.5, [[("Clause", {"color": NAVY}), ("Forge", {"color": ORANGE})]],
     size=30, bold=True, align=PP_ALIGN.RIGHT, name="ProjectName")
text(s, 6.15, 4.1, 3.5, 0.5, "Validated feature-task factory for AI coding agents",
     size=12, color=MUTED, align=PP_ALIGN.RIGHT)

# 2. Brief about the idea -----------------------------------------------
s = S[1]
for sh in list(s.shapes):
    if sh.has_text_frame and sh.text_frame.text.startswith("Brief about the Idea: "):
        remove(sh)
for sh in list(s.shapes):
    if sh.has_text_frame and sh.text_frame.text.strip() == "Brief about the Idea:":
        set_heading(sh, "Brief about the Idea:", 20)
        sh.width = Inches(6)
text(s, 0.45, 1.5, 5.4, 1.0,
     [[("ClauseForge", {"bold": True, "color": NAVY}),
       (" turns a repository and a variation taxonomy into ", {}),
       ("Harbor feature-development tasks", {"bold": True}),
       (" for evaluating AI coding agents, and ships a task only after executed checks pass.", {})]],
     size=15)
text(s, 0.45, 2.55, 5.4, 2.6, [
    [("1  ", {"bold": True, "color": ORANGE}), ("Claude Code invents a feature that does not exist in click and writes a spec with numbered clauses R1..Rn, a reference patch, clause-tagged tests and one near-miss wrong implementation per clause.", {})],
    [("2  ", {"bold": True, "color": ORANGE}), ("Docker gates execute everything; failures go back to the generator (repair loop).", {})],
    [("3  ", {"bold": True, "color": ORANGE}), ("Accepted tasks are packaged for Harbor 0.25 and must score nop = 0, oracle = 1.", {})],
], size=12.5)
box(s, 6.15, 1.5, 3.45, 3.75, TINT)
stat(s, 6.4, 1.62, 3.0, f"{len(accepted)}/{len(records)}",
     f"generation runs → accepted tasks ({len({r['cell'] for r in records})} cells, one sampled twice)", NAVY)
stat(s, 6.4, 2.82, 3.0, f"{mut_killed}/{mut_total}", "generator-written near-miss implementations caught", BLUE)
stat(s, 6.4, 4.02, 3.0, f"{blind_full}/{blind_n}" if blind_n else "—",
     f"blind-solved from the instruction alone ({haiku_full}/{haiku_n} by a smaller model)", ORANGE)

# 3. Opportunity ----------------------------------------------------------
s = S[2]
set_heading(heading_box(s), "Opportunity", 20)
cols = [
    ("How is it different?",
     "Existing benchmarks mine past commits (SWE-bench, SWE-smith) and risk contamination. ClauseForge invents "
     "features that do not exist upstream and checks every task by execution, including that its tests catch "
     "wrong implementations, not only missing ones."),
    ("How does it solve the problem?",
     "One command runs taxonomy → generate → validate → repair → package → Harbor. Every task pins its base "
     "commit, protects the full regression suite (1,436 click tests) and leaves a complete evidence trail."),
    ("USP",
     "Clause-level traceability: each requirement has its own tests and its own near-miss mutant that must be "
     "caught. The gates are tested too: deliberately corrupted tasks must be rejected."),
]
for i, (t, b) in enumerate(cols):
    card(s, 0.4 + i * 3.1, TOP, 2.95, 2.85, t, b, fill=WARM if i == 2 else TINT,
         title_color=ORANGE if i == 2 else BLUE, size=14)
box(s, 0.4, TOP + 3.0, 9.15, 0.78, TINT)
text(s, 0.6, TOP + 3.07, 8.8, 0.66, [
    [("Honest limits:  ", {"bold": True, "color": ORANGE}),
     (f"outside review found problems in {len(amends)} of {len(accepted)} tasks after every gate had passed; the "
      f"factory fixed each (G9). Our same-family audit flagged {sum(c['flagged'] for c in calib)} of those "
      f"{len(calib)}, so human review still matters. Blind solvers: Opus {blind_full}/{blind_n}, "
      f"Haiku {haiku_full}/{haiku_n} (one regression, one crash). Use this batch as a feature-plus-no-regression smoke test, not an agent ranking.", {})]],
     size=11.5)

# 4. Features -------------------------------------------------------------
s = S[3]
set_heading(heading_box(s), "List of features offered by the solution", 20)
feats = [
    ("Taxonomy-driven variety", "8 cells = click subsystem × behaviour dimension. A 2nd sample of one cell is told every existing task: it gave IntSet (ranges, dedup), not another ByteSize"),
    ("Headless generator", "Claude Code in an edit-only sandbox at the pinned commit writes spec, patch, tests, mutants"),
    ("10 execution gates", "collect · apply · pass ×3 · no regressions · fail at base · clause coverage · mutants · no leakage · Harbor · counterexamples"),
    ("Automatic repair loop", "Gate findings + logs go back to the same session (≤2 rounds); nothing is edited by hand"),
    ("Harbor-native packages", "task.toml with base_commit, fail_to_pass / pass_to_pass, separate tamper-proof verifier, partial reward"),
    ("Evidence & report", "Ledger of every step and cost, cross-kill matrix, gate self-test, blind solve → REPORT.md"),
]
for i, (t, b) in enumerate(feats):
    cx, cy = 0.4 + (i % 3) * 3.1, TOP + (i // 3) * 1.95
    card(s, cx, cy, 2.95, 1.8, t, b, size=12.5, badge=str(i + 1),
         title_color=ORANGE if i in (2, 5) else BLUE, fill=WARM if i in (2, 5) else TINT)

# 5. Process flow ---------------------------------------------------------
s = S[4]
set_heading(heading_box(s), "Process flow diagram", 20)
steps = [("Taxonomy cell", "subsystem ×\nbehaviour"), ("Generate", "Claude Code\nheadless"),
         ("Validate", "Docker gates\nG0–G7"), ("Package", "Harbor task\n+ evidence"), ("Harbor gate", "nop 0 · oracle 1\n(G8)")]
w, gap, y = 1.62, 0.33, 1.75
for i, (t, sub) in enumerate(steps):
    x = 0.4 + i * (w + gap)
    hl = i in (2, 4)
    box(s, x, y, w, 1.15, NAVY if hl else TINT)
    text(s, x + 0.1, y + 0.12, w - 0.2, 0.35, t, size=13.5, bold=True, color=WHITE if hl else NAVY, align=PP_ALIGN.CENTER)
    text(s, x + 0.1, y + 0.5, w - 0.2, 0.6, sub.split("\n"), size=11, color=WHITE if hl else MUTED, align=PP_ALIGN.CENTER)
    if i < len(steps) - 1:
        arrow(s, x + w + 0.03, y + 0.575, x + w + gap - 0.03, y + 0.575)
# repair loop: from Validate back to Generate
vx = 0.4 + 2 * (w + gap)
gx = 0.4 + 1 * (w + gap)
arrow(s, vx + w / 2, y + 1.15, vx + w / 2, y + 1.55, ORANGE)
arrow(s, vx + w / 2, y + 1.55, gx + w / 2, y + 1.55, ORANGE)
arrow(s, gx + w / 2, y + 1.55, gx + w / 2, y + 1.2, ORANGE)
text(s, gx + 0.2, y + 1.62, 3.3, 0.3, "repair loop: findings + logs (≤2 rounds)", size=11, color=ORANGE, bold=True)
text(s, 0.4, 4.15, 9.2, 1.1, [
    [("Batch level: ", {"bold": True, "color": NAVY}),
     ("cross-kill matrix (does task B's solution pass task A's tests?) · gate self-test (corrupted tasks must be rejected) · "
      "blind solve (independent agent sees only instruction.md) · report.", {})],
    [("Use case: ", {"bold": True, "color": NAVY}),
     ("an evaluation team points the factory at a repo, runs one command, and gets fresh, contamination-resistant tasks "
      "with executed validation evidence for each one.", {})]], size=12)

# 6. Wireframes: the CLI + report as they really look ----------------------
s = S[5]
set_heading(heading_box(s), "Wireframes/Mock diagrams of the proposed solution (optional)", 20)
box(s, 0.4, TOP, 5.0, 3.85, NAVY)
cli = ["$ python -m tf generate --jobs 4",
       "[validate] value-source attempt=0 failed=G0",
       "           (missing files -> repair)",
       "[validate] value-source attempt=2 accepted=True",
       f"[batch_done] accepted={len(first)} total={len(first)}",
       "$ python -m tf amend --cell param-type-rules \\",
       "    --finding-file findings/byte-size-r3...md",
       "[validate] attempt=1 amendment=1 accepted=True",
       "           G9 previous reference: killed",
       "$ python -m tf audit",
       f"{audit.get('agree', '?')}/{audit.get('probes', '?')} predictions agree",
       f"calibration: {sum(c['flagged'] for c in calib)}/{len(calib)} known defects flagged"]
text(s, 0.55, TOP + 0.15, 4.8, 3.6, [[(l, {"font": "Courier New", "color": ORANGE if l.startswith(("$", "    --")) else WHITE})] for l in cli],
     size=9.5)
# right: what the benchmark found (evaluator's view)
def _g(path):
    return J(path, {}) or {}
def _ft(x):
    return f"{x.get('f2p_passed', '?')}/{x.get('f2p_total', '?')}"
c_old = _g("completion-unique-values/grade_previous-reference.json")
c_opus0 = _g("completion-unique-values/blind_solve_pre-amendment.json")
c_haiku0 = _g("completion-unique-values/blind_solve_haiku_pre-amendment.json")
c_opus1 = _g("completion-unique-values/blind_solve.json")
c_haiku1 = _g("completion-unique-values/blind_solve_haiku.json")
h_disp = _g("group-subcommand-abbreviations/blind_solve_haiku.json")
h_byte = _g("byte-size-param-type/blind_solve_haiku.json")
text(s, 5.55, TOP - 0.05, 4.1, 0.32, "What the benchmark found", size=13, bold=True, color=NAVY)
box(s, 5.55, TOP + 0.32, 4.1, 1.72, WARM)
text(s, 5.72, TOP + 0.38, 3.8, 0.3, "Completion: one mistake, three authors", size=11.5, bold=True, color=ORANGE)
text(s, 5.72, TOP + 0.68, 3.85, 1.35, [
    [("Prediction: user typed red; option has expose_value=False. Offer red again? ", {}), ("No.", {"bold": True})],
    [(f"Before the fix: old reference {_ft(c_old)}, Opus {_ft(c_opus0)}, Haiku {_ft(c_haiku0)} "
      "against the amended tests: all three made the same miss.", {})],
    [(f"After the clarified spec: Opus {_ft(c_opus1)}, Haiku {_ft(c_haiku1)}.", {"bold": True})]], size=9.5)
box(s, 5.55, TOP + 2.13, 4.1, 1.72, TINT)
text(s, 5.72, TOP + 2.19, 3.8, 0.3, "Two different ways Haiku lost credit", size=11.5, bold=True, color=BLUE)
text(s, 5.72, TOP + 2.5, 3.85, 1.3, [
    [("Dispatch: ", {"bold": True}),
     (f"{_ft(h_disp)} feature tests, reward {h_disp.get('reward', 0):.2f}: crashes when no command matches. "
      "Look at the feature code. Recurred 1/4 attempts.", {})],
    [("ByteSize: ", {"bold": True}),
     (f"{_ft(h_byte)} feature tests, {h_byte.get('p2p_failed_count', 0)} existing test broken, reward "
      f"{h_byte.get('reward', 0):.2f}: a top-level import. Look at backward compatibility. Recurred 2/4.", {})],
    [("Opus: 12/12 full reward on the same tasks. One run per task can mislead.", {"bold": True})]], size=9.5)


# 7. Architecture -----------------------------------------------------------
s = S[6]
set_heading(heading_box(s), "Architecture diagram of the proposed solution", 20)
cw, ch = 2.0, 1.05
cols_x = [0.4, 2.75, 5.1, 7.45]
nodes = {
    "in": (cols_x[0], 1.55, "Inputs", "adapter.yaml (repo, base_commit,\nDockerfile)  ·  taxonomy.yaml", TINT, NAVY),
    "gen": (cols_x[1], 1.55, "Generator", "claude -p in git worktree\nRead/Edit/Write only", TINT, NAVY),
    "val": (cols_x[2], 1.55, "Validator", "Docker base image\npytest plugin · gates G0–G7", NAVY, WHITE),
    "pkg": (cols_x[3], 1.55, "Packager", "Harbor task dir\ntask.toml · tests · solution", TINT, NAVY),
    "har": (cols_x[3], 3.25, "Harbor 0.25", "nop / oracle gate\nblind-solve grading", NAVY, WHITE),
    "evi": (cols_x[2], 3.25, "Evidence store", "ledger.jsonl · gate results\nlogs · cost per step", TINT, NAVY),
    "rep": (cols_x[1], 3.25, "Batch analytics", "cross-kill · self-test\nblind solve → REPORT.md", WARM, ORANGE),
}
for k, (x, y, t, b, fill, tc) in nodes.items():
    box(s, x, y, cw if x != cols_x[3] else 2.15, ch, fill)
    text(s, x + 0.12, y + 0.1, cw - 0.24, 0.3, t, size=13, bold=True, color=tc)
    text(s, x + 0.12, y + 0.42, cw - 0.24, 0.6, b.split("\n"), size=9.5, color=WHITE if fill == NAVY else INK)
arrow(s, cols_x[0] + cw, 2.08, cols_x[1] - 0.02, 2.08)
arrow(s, cols_x[1] + cw, 2.0, cols_x[2] - 0.02, 2.0)
arrow(s, cols_x[2] - 0.02, 2.3, cols_x[1] + cw, 2.3, ORANGE)
arrow(s, cols_x[2] + cw, 2.08, cols_x[3] - 0.02, 2.08)
arrow(s, cols_x[3] + 1.07, 1.55 + ch, cols_x[3] + 1.07, 3.23)
arrow(s, cols_x[3] - 0.02, 3.78, cols_x[2] + cw, 3.78)
arrow(s, cols_x[2] - 0.02, 3.78, cols_x[1] + cw, 3.78)
text(s, cols_x[1] + cw + 0.04, 2.48, 0.3, 0.25, "fix", size=9, color=ORANGE, bold=True)
text(s, 0.4, 3.3, 2.1, 1.9, [
    [("Output", {"bold": True, "color": NAVY, "size": 13})],
    "tasks/<slug>/ — Harbor package",
    "evidence/<slug>/ — gate results",
    "REPORT.md — summary"], size=11)
text(s, 0.4, 4.6, 9.2, 0.6, "Repo-specific code lives only in the adapter + Dockerfile template; generation, gates, packaging "
     "and reporting are repo-agnostic.", size=11.5, color=MUTED)

# 8. Technologies ----------------------------------------------------------
s = S[7]
set_heading(heading_box(s), "Technologies to be used in the solution:", 20)
tech = [("Python 3.12", "pipeline orchestration (CLI `tf`), gates, report"),
        ("Claude Code CLI (headless)", "task generation, repair loop, blind solver"),
        ("Harbor 0.25", "task interface, nop/oracle runs, verifier"),
        ("Docker", "pinned base image, isolated test execution"),
        ("pytest + custom plugin", "per-test outcomes → fail_to_pass / pass_to_pass"),
        ("git worktrees", "one sandbox per task at the base commit"),
        ("pallets/click 8.3.3", "target repo, commit c06d2d0a… (full suite green)"),
        ("python-pptx", "this deck, filled from evidence files")]
for i, (t, b) in enumerate(tech):
    cx, cy = 0.4 + (i % 2) * 4.65, TOP + (i // 2) * 0.97
    box(s, cx, cy, 4.5, 0.85, WARM if i in (1, 2) else TINT)
    text(s, cx + 0.18, cy + 0.1, 4.2, 0.3, t, size=13, bold=True, color=ORANGE if i in (1, 2) else BLUE)
    text(s, cx + 0.18, cy + 0.45, 4.2, 0.35, b, size=11)

# 9. Cost --------------------------------------------------------------------
s = S[8]
set_heading(heading_box(s), "Estimated implementation cost (optional):", 20)
stat(s, 0.45, TOP + 0.05, 2.8, f"${cost:.2f}", f"generation, {len(accepted)} tasks (API-equivalent)", NAVY)
stat(s, 0.45, TOP + 1.25, 2.8, f"${cost / max(1, len(accepted)):.2f}", "per accepted task incl. repairs", BLUE)
stat(s, 0.45, TOP + 2.45, 2.8, "$0", "out of pocket: Claude subscription, local Docker, open-source tools", ORANGE)
cd = CategoryChartData()
cd.categories = [r["slug"] for r in accepted]
cd.add_series("Estimated cost (USD)", [round(r.get("llm_cost_usd", 0), 2) for r in accepted])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(3.5), Inches(TOP - 0.05), Inches(6.1), Inches(3.95), cd)
ch_ = gf.chart
ch_.has_legend = False
ch_.has_title = True
ch_.chart_title.text_frame.text = "Generation cost per task (USD, incl. repair rounds)"
tf = ch_.chart_title.text_frame.paragraphs[0].runs[0].font
tf.size, tf.bold, tf.name, tf.color.rgb = Pt(12), True, FONT, NAVY
pl = ch_.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
pl.data_labels.number_format = '"$"0.00'
pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.size = Pt(10)
pl.data_labels.font.name = FONT
pl.series[0].format.fill.solid()
pl.series[0].format.fill.fore_color.rgb = BLUE
ch_.category_axis.tick_labels.font.size = Pt(10)
ch_.category_axis.tick_labels.font.name = FONT
ch_.category_axis.format.line.color.rgb = RGBColor(0xC8, 0xCC, 0xD4)
ch_.value_axis.visible = False
ch_.value_axis.has_major_gridlines = False

# 10. Hackathon requirements -------------------------------------------------
s = S[9]
set_heading(heading_box(s), "Add as per the requirements of the hackathon:", 20)
req = [("Runnable source code", "README: setup + one-command run (`python -m tf generate`)"),
       ("Sample outputs", f"{len(accepted)} Harbor packages in tasks/, each pinned to base_commit"),
       ("Validation evidence", "evidence/ logs + REPORT.md; mutation testing via near-miss mutants"),
       ("Technical explanation", "README: design decisions, models declared, variation strategy, limitations"),
       ("Walkthrough demo", "video: live run → package → Harbor → report")]
for i, (t, b) in enumerate(req):
    y = TOP + i * 0.74
    box(s, 0.4, y, 0.42, 0.42, GREEN, shape=MSO_SHAPE.OVAL)
    text(s, 0.4, y, 0.42, 0.42, "✓", size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 0.95, y - 0.02, 3.6, 0.3, t, size=13, bold=True, color=NAVY)
    text(s, 0.95, y + 0.27, 3.75, 0.45, b, size=10.5, color=MUTED)
box(s, 4.95, TOP, 4.65, 3.85, TINT)
text(s, 5.15, TOP + 0.12, 4.3, 0.35, "Validation results (all from executed code)", size=13.5, bold=True, color=BLUE)
res = [(f"{harbor_ok}/{len(accepted)}", "Harbor nop = 0.0 and oracle = 1.0"),
       (f"{clauses} / {f2p}", "requirement clauses / fail-to-pass tests"),
       (f"{mut_killed}/{mut_total}", "generator-written near-misses caught"),
       (f"{st.get('caught', 0)}/{st.get('total', 0)}", "deliberately corrupted tasks rejected"),
       (f"{blind_full}/{blind_n} · {haiku_full}/{haiku_n}", "blind-solved by Opus · Haiku (instruction only)"),
       (f"{ck.get('pairs_fully_solved_by_other', 0)}/{ck.get('pairs', 0)}", "task pairs where one solution passes another's tests"),
       (f"{audit.get('agree', '?')}/{audit.get('probes', '?')}",
        f"audit agrees; flagged {sum(c['flagged'] for c in calib)}/{len(calib)} known bugs"),
       (f"{amend_ok}/{len(amends)}", "external findings fixed by the factory (G9 passed)")]
for i, (v, l) in enumerate(res):
    y = TOP + 0.55 + i * 0.41
    text(s, 5.15, y, 1.15, 0.4, v, size=15, bold=True, color=ORANGE if i == 4 else NAVY)
    text(s, 6.35, y + 0.05, 3.15, 0.4, l, size=10.5)

# 11. Closing -----------------------------------------------------------------
s = S[10]
text(s, 0.68, 4.95, 5.0, 0.35, "github.com/bhaveshmadisetty/ClauseForge  ·  Team Last of Us",
     size=11, color=WHITE)

for sl in prs.slides:          # template headings use League Spartan, which most PCs lack
    for sh in sl.shapes:
        if sh.has_text_frame:
            for para in sh.text_frame.paragraphs:
                for r in para.runs:
                    if r.font.name and "Spartan" in r.font.name:
                        r.font.name = FONT
prs.save(str(OUT))
print("wrote", OUT)
