"""Render a trace for the terminal and as Markdown."""

from __future__ import annotations

from freight_order_demo.flow import ORG, PO, QUOTE, Trace
from freight_order_demo.kit import COMMIT, EDITION


def _header(trace: Trace) -> list[str]:
    return [
        f"Freight Order Demo · scenario: {trace.scenario}",
        f"Control Before Scale {EDITION}, commit {COMMIT[:7]}: "
        f"{trace.kit.verified_files} module files verified against SHA256SUMS.txt",
        f"Order: {ORG} / {PO} · quote {QUOTE[0]}, edition {QUOTE[1]} · "
        f"M03 order {trace.m03_order_ref}",
    ]


def _footer(trace: Trace) -> list[str]:
    same = "yes" if trace.same_reference else "NO"
    lines = [f"Same order and quote in both modules: {same}"]
    if trace.handed_over:
        lines.append("Result: HANDED OVER. Every status change has its evidence on file.")
    else:
        lines.append(
            "Result: BLOCKED. The container stays at the terminal until the missing "
            "document is on file."
        )
    return lines


def render_text(trace: Trace) -> str:
    out = _header(trace) + [""]
    out.append(f"{'#':>2}  {'Stage':<8}{'Module':<7}{'Status':<17}Event")
    for step in trace.steps:
        lead = f"{step.number:>2}  {step.stage:<8}{step.module:<7}{step.status:<17}"
        out.append(lead + step.event)
        out.append(f"{'':>36}{step.evidence}")
        if step.owner:
            out.append(f"{'':>36}owner: {step.owner}")
        if step.next_step:
            out.append(f"{'':>36}next: {step.next_step}")
    return "\n".join(out + [""] + _footer(trace)) + "\n"


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def render_markdown(trace: Trace) -> str:
    out = ["# Freight Order Demo", ""] + [f"- {line}" for line in _header(trace)] + [""]
    out += ["| # | Stage | Module | Event | Status | Evidence, owner and next step |"]
    out += ["|---:|---|---|---|---|---|"]
    for step in trace.steps:
        detail = step.evidence
        if step.owner:
            detail += f"<br>owner: {step.owner}"
        if step.next_step:
            detail += f"<br>next: {step.next_step}"
        cells = (str(step.number), step.stage, step.module, step.event, step.status, detail)
        out.append("| " + " | ".join(_cell(cell) for cell in cells) + " |")
    return "\n".join(out + [""] + _footer(trace)) + "\n"
