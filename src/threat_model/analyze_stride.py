import json
from typing import Dict, Any, List

from src.openai_client import client
from src.config import settings
from src.threat_model.schema_stride import AnalysisResponse

STRIDE_CANON = [
    "Spoofing",
    "Tampering",
    "Repudiation",
    "Information Disclosure",
    "Denial of Service",
    "Elevation of Privilege",
]

def _extract_output_text(resp) -> str:
    text = getattr(resp, "output_text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()

    chunks = []
    for item in getattr(resp, "output", []) or []:
        for part in getattr(item, "content", []) or []:
            if getattr(part, "type", None) == "output_text":
                t = getattr(part, "text", "")
                if t:
                    chunks.append(t)
    out = "".join(chunks).strip()
    if not out:
        raise ValueError("Não consegui extrair output_text da resposta da OpenAI.")
    return out

def _map_threat(raw: str) -> str:
    """
    Mapeia texto livre -> STRIDE canônico.
    """
    s = (raw or "").lower()
    if "spoof" in s or "identidad" in s or "person" in s or "finge" in s:
        return "Spoofing"
    if "tamper" in s or "integridade" in s or "alter" in s or "modific" in s:
        return "Tampering"
    if "repudi" in s or "nega" in s or "auditor" in s or "rastre" in s:
        return "Repudiation"
    if "disclos" in s or "vaz" in s or "expos" in s or "dados" in s or "confid" in s:
        return "Information Disclosure"
    if "dos" in s or "negação" in s or "indispon" in s or "sobrecarg" in s:
        return "Denial of Service"
    if "privileg" in s or "elev" in s or "admin" in s:
        return "Elevation of Privilege"
    # fallback: se vier exatamente um canônico, preserva; senão assume Tampering (neutro)
    for c in STRIDE_CANON:
        if raw.strip() == c:
            return c
    return "Tampering"

def _map_risk(raw: str) -> str:
    s = (raw or "").lower()
    if "high" in s or "alto" in s:
        return "High"
    if "medium" in s or "médio" in s or "medio" in s:
        return "Medium"
    if "low" in s or "baixo" in s:
        return "Low"
    return "Medium"

def _normalize(data: Dict[str, Any], components_json: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        data = {}

    # defaults
    data.setdefault("stride", [])
    data.setdefault("vulnerabilities", [])
    data.setdefault("top_risks", [])
    data.setdefault("notes", [])

    # notes pode vir string
    if isinstance(data["notes"], str):
        data["notes"] = [data["notes"]]

    # mapeia id -> type vindo do detector
    id_to_type = {c["id"]: c["type"] for c in components_json.get("components", []) or []}

    # normaliza stride
    stride_fixed = []
    if isinstance(data["stride"], list):
        for item in data["stride"]:
            if not isinstance(item, dict):
                continue
            cid = item.get("component_id")
            if cid not in id_to_type:
                continue
            ctype = item.get("component_type") or id_to_type[cid]
            threat = _map_threat(item.get("threat", ""))
            risk = _map_risk(item.get("risk", "Medium"))
            why = item.get("why") or item.get("description") or "Risco associado ao componente e ao fluxo de dados."
            mitig = item.get("mitigations") or []
            if isinstance(mitig, str):
                mitig = [mitig]
            if not isinstance(mitig, list):
                mitig = []
            stride_fixed.append({
                "component_id": cid,
                "component_type": ctype,
                "threat": threat,
                "risk": risk,
                "why": str(why),
                "mitigations": [str(x) for x in mitig if str(x).strip()],
            })
    data["stride"] = stride_fixed

    # normaliza vulnerabilities
    vulns_fixed = []
    if isinstance(data["vulnerabilities"], list):
        for vb in data["vulnerabilities"]:
            if not isinstance(vb, dict):
                continue
            cid = vb.get("component_id")
            if cid not in id_to_type:
                continue
            ctype = vb.get("component_type") or id_to_type[cid]
            items = vb.get("items") or vb.get("vulns") or []
            fixed_items = []
            if isinstance(items, list):
                for it in items:
                    if not isinstance(it, dict):
                        continue
                    name = it.get("name") or it.get("vulnerability") or "Vulnerabilidade"
                    impact = it.get("impact") or "Impacto não especificado."
                    fix = it.get("fix") or it.get("mitigation") or "Aplicar controles de segurança apropriados."
                    fixed_items.append({"name": str(name), "impact": str(impact), "fix": str(fix)})
            vulns_fixed.append({"component_id": cid, "component_type": ctype, "items": fixed_items})
    data["vulnerabilities"] = vulns_fixed

    # top_risks: se vier list de dicts, transforma em strings
    tr = data.get("top_risks", [])
    top_risks_fixed: List[str] = []
    if isinstance(tr, list):
        for x in tr:
            if isinstance(x, str):
                top_risks_fixed.append(x)
            elif isinstance(x, dict):
                # tenta compor uma string útil
                cid = x.get("component_id", "")
                r = x.get("risk", "")
                desc = x.get("description", "") or x.get("reason", "") or ""
                s = " - ".join([p for p in [cid, r, desc] if p])
                top_risks_fixed.append(s or json.dumps(x, ensure_ascii=False))
    elif isinstance(tr, str):
        top_risks_fixed = [tr]
    data["top_risks"] = top_risks_fixed

    # garante tipos finais
    if not isinstance(data["notes"], list):
        data["notes"] = [str(data["notes"])]

    return data

SYSTEM = """Você é um especialista em threat modeling (STRIDE).
Retorne SOMENTE JSON válido com as chaves:
- stride: lista de itens {component_id, component_type, threat, risk, why, mitigations}
- vulnerabilities: lista de blocos {component_id, component_type, items:[{name,impact,fix}]}
- top_risks: lista de strings
- notes: lista de strings

IMPORTANTE:
- threat deve ser exatamente um destes: Spoofing | Tampering | Repudiation | Information Disclosure | Denial of Service | Elevation of Privilege
- risk deve ser: Low | Medium | High
"""

def analyze(components_json: Dict[str, Any]) -> Dict[str, Any]:
    comps = components_json.get("components", []) or []
    if len(comps) == 0:
        empty = {
            "stride": [],
            "vulnerabilities": [],
            "top_risks": [],
            "notes": ["Nenhum componente detectado. Ajuste o limiar de confiança ou re-treine o detector."]
        }
        return AnalysisResponse.model_validate(empty).model_dump()

    payload = {"components": comps}

    resp = client.responses.create(
        model=settings.model_text,
        input=[
            {"role": "system", "content": [{"type": "input_text", "text": SYSTEM}]},
            {"role": "user", "content": [{"type": "input_text", "text": json.dumps(payload, ensure_ascii=False)}]},
        ],
    )

    text = _extract_output_text(resp)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Resposta não é JSON válido: {e}\n\nTexto:\n{text[:900]}") from e

    data = _normalize(data, components_json)
    parsed = AnalysisResponse.model_validate(data)
    return parsed.model_dump()