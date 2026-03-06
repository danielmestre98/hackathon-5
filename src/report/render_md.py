from pathlib import Path
from datetime import datetime

def render_md(components: dict, analysis: dict, out_path: str):
    lines = []
    lines.append(f"# Threat Modeling Report")
    lines.append(f"_Gerado em {datetime.now().isoformat(timespec='seconds')}_\n")

    lines.append("## Componentes detectados")
    lines.append("| id | tipo | conf | bbox |")
    lines.append("|---|---|---:|---|")
    for c in components["components"]:
        lines.append(f"| {c['id']} | {c['type']} | {c['conf']:.2f} | {c['bbox']} |")
    lines.append("")

    lines.append("## STRIDE")
    lines.append("| componente | ameaça | risco | por quê | mitigations |")
    lines.append("|---|---|---|---|---|")
    for s in analysis["stride"]:
        mitig = "; ".join(s.get("mitigations", []))
        lines.append(f"| {s['component_id']} ({s['component_type']}) | {s['threat']} | {s['risk']} | {s['why']} | {mitig} |")
    lines.append("")

    lines.append("## Vulnerabilidades e contramedidas")
    for vb in analysis["vulnerabilities"]:
        lines.append(f"### {vb['component_id']} ({vb['component_type']})")
        if not vb["items"]:
            lines.append("- (nenhuma listada)")
        for it in vb["items"]:
            lines.append(f"- **{it['name']}** — impacto: {it['impact']}. Correção: {it['fix']}")
        lines.append("")

    lines.append("## Top riscos")
    for r in analysis.get("top_risks", []):
        lines.append(f"- {r}")
    lines.append("")

    lines.append("## Notas")
    for n in analysis.get("notes", []):
        lines.append(f"- {n}")
    lines.append("")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")

if __name__ == "__main__":
    render_md({"components":[]}, {"stride":[], "vulnerabilities":[], "top_risks":[]}, "outputs/reports/report.md")