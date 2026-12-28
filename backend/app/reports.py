"""HTML and CSV report generation. Deterministic for identical inputs (timestamp is an input)."""
from __future__ import annotations

import csv
import io
from importlib.metadata import PackageNotFoundError, version

from jinja2 import Environment, select_autoescape

from . import DISCLAIMER, __version__
from .screening import compliance_label, ScreenResult


def software_versions() -> dict:
    out = {"retrosynth": __version__}
    for pkg in ("rdkit", "fastapi", "sqlalchemy", "aizynthfinder"):
        try:
            out[pkg] = version(pkg)
        except PackageNotFoundError:
            out[pkg] = "not installed"
    return out


_ENV = Environment(autoescape=select_autoescape(["html"]))
_TEMPLATE = _ENV.from_string("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Retrosynth screening report</title>
<style>body{font:14px/1.45 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;padding:.3rem .5rem;text-align:left;vertical-align:top}
.banner{background:#fff3cd;border:1px solid #d6b656;padding:.6rem 1rem;margin:1rem 0}</style></head><body>
<h1>Screening report</h1>
<div class="banner"><strong>{{ disclaimer }}</strong></div>
<p>Generated: {{ generated_at }}</p>
<h2>Overall</h2><p><strong>{{ overall }}</strong></p>
<h2>Compounds</h2>
{% for c in compounds %}
<h3>{{ c.name or c.smiles }}</h3>
<table>
<tr><th>Input SMILES</th><td>{{ c.smiles }}</td></tr>
<tr><th>Canonical SMILES</th><td>{{ c.canonical_smiles }}</td></tr>
<tr><th>Formula / MW</th><td>{{ c.formula }} / {{ c.mol_weight }}</td></tr>
<tr><th>InChIKey</th><td>{{ c.inchikey }}</td></tr>
<tr><th>Screening status</th><td><strong>{{ c.screen.status }}</strong> - {{ c.screen.label }}</td></tr>
<tr><th>Reviewed</th><td>{{ 'yes' if c.reviewed else 'no' }}</td></tr>
</table>
{% if c.screen.matches %}<table><tr><th>Match type</th><th>Category</th><th>Classification</th><th>Source</th><th>Jurisdiction</th><th>Published</th><th>Retrieved</th><th>Evidence</th><th>Sample data</th></tr>
{% for m in c.screen.matches %}<tr><td>{{ m.kind }}</td><td>{{ m.category }}</td><td>{{ m.classification }}</td>
<td><a href="{{ m.source_url }}" rel="noopener">{{ m.source }}</a></td><td>{{ m.jurisdiction }}</td>
<td>{{ m.publication_date or '' }}</td><td>{{ m.retrieval_date }}</td><td>{{ m.evidence_quality }}</td><td>{{ 'YES - not regulatory' if m.is_sample else 'no' }}</td></tr>{% endfor %}</table>{% endif %}
{% endfor %}
{% if evidence %}<h2>Live evidence (leads only, confirm on source)</h2>
<table><tr><th>Title</th><th>Domain</th><th>Official allowlist</th><th>Provider</th><th>Query</th><th>Retrieved</th></tr>
{% for e in evidence %}<tr><td><a href="{{ e.url }}" rel="noopener">{{ e.title }}</a><br><small>{{ e.snippet }}</small></td>
<td>{{ e.domain }}</td><td>{{ 'yes' if e.official else 'no' }}</td><td>{{ e.provider }}</td><td>{{ e.query }}</td><td>{{ e.retrieved_at }}</td></tr>{% endfor %}</table>{% endif %}
{% if route %}<h2>Route engine output</h2>
<p>Engine: aizynthfinder {{ versions.aizynthfinder }}. Config/limits: {{ route.config }}. Target: {{ route.target }}.</p>
<p>{{ route_note }}</p>{% else %}<p>No route data included (no retrosynthesis job supplied).</p>{% endif %}
<h2>Software versions</h2><ul>{% for k, v in versions.items() %}<li>{{ k }} {{ v }}</li>{% endfor %}</ul>
<h2>Omissions</h2><ul>{% for o in omissions %}<li>{{ o }}</li>{% endfor %}</ul>
<p><em>{{ disclaimer }}</em></p></body></html>""")


def build_html(*, compounds: list[dict], overall: str, generated_at: str, evidence: list[dict] | None = None,
               route: dict | None = None, route_note: str = "", omissions: list[str] | None = None,
               versions: dict | None = None) -> str:
    return _TEMPLATE.render(compounds=compounds, overall=overall, generated_at=generated_at,
                            evidence=evidence or [], route=route, route_note=route_note,
                            omissions=omissions or ["Reagents/solvents not listed by the engine output were not screened."],
                            versions=versions or software_versions(), disclaimer=DISCLAIMER)


def build_csv(compounds: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["smiles", "canonical_smiles", "inchikey", "status", "label", "reviewed",
                "match_kind", "category", "classification", "source", "source_url",
                "jurisdiction", "publication_date", "retrieval_date", "evidence_quality", "is_sample"])
    for c in compounds:
        base = [c["smiles"], c.get("canonical_smiles", ""), c.get("inchikey", ""), c["screen"]["status"],
                c["screen"]["label"], "yes" if c.get("reviewed") else "no"]
        ms = c["screen"]["matches"] or [None]
        for m in ms:
            if m is None:
                w.writerow(base + [""] * 10)
            else:
                w.writerow(base + [m["kind"], m["category"], m["classification"], m["source"],
                                   m["source_url"], m["jurisdiction"], m["publication_date"] or "",
                                   m["retrieval_date"], m["evidence_quality"], m["is_sample"]])
    return buf.getvalue()


def overall_label(compounds: list[dict]) -> str:
    results = [ScreenResult(c["screen"]["status"]) for c in compounds]
    return compliance_label(results, reviewed_all=bool(compounds) and all(c.get("reviewed") for c in compounds))
