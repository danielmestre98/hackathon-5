# src/labeling/pseudo_label.py

import base64
import json
from pathlib import Path
from typing import Any, Dict, Optional

import cv2

from src.openai_client import client
from src.config import settings
from src.labeling.schema_components import ComponentsResponse

SYSTEM_PROMPT = """Você é um anotador de dataset para object detection.
Tarefa: identificar componentes de um diagrama de arquitetura e retornar bounding boxes.

Regras:
- Retorne SOMENTE JSON válido. Sem texto antes/depois, sem markdown.
- O JSON raiz deve ser um OBJETO com as chaves: image_width, image_height, components.
- components é uma lista (pode ser vazia).
- Cada componente deve conter: type, label, bbox, confidence.
- bbox em pixels no formato [x1,y1,x2,y2], inteiros, com x1<x2, y1<y2.
- Caixas devem ser “justas” no ícone/forma que representa o componente.
- Use APENAS os tipos permitidos.
- Se não tiver certeza do tipo, escolha o mais próximo e reduza confidence.
- Não invente componentes.
"""

ALLOWED_TYPES = [
    "user",
    "client",
    "api_gateway",
    "service",
    "database",
    "cache",
    "queue",
    "storage",
    "auth",
    "external_system",
]


def to_data_url(image_path: Path) -> str:
    data = image_path.read_bytes()
    b64 = base64.b64encode(data).decode("utf-8")
    ext = image_path.suffix.lower()
    mime = "image/png" if ext == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def _extract_output_text(resp) -> str:
    """
    Tenta pegar o texto final da Responses API.
    O SDK costuma expor `resp.output_text`, mas este fallback cobre casos em que isso não vem.
    """
    text = getattr(resp, "output_text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()

    # fallback: varre resp.output buscando partes com type == "output_text"
    chunks = []
    try:
        for item in getattr(resp, "output", []) or []:
            for part in getattr(item, "content", []) or []:
                if getattr(part, "type", None) == "output_text":
                    t = getattr(part, "text", "")
                    if t:
                        chunks.append(t)
    except Exception:
        pass

    out = "".join(chunks).strip()
    if not out:
        raise ValueError("Não consegui extrair output_text da resposta da API.")
    return out


def _coerce_to_object(data: Any, w: int, h: int) -> Dict[str, Any]:
    """
    - Se vier LISTA, assume que é a lista de components e embrulha no objeto esperado.
    - Se vier DICT, garante chaves base.
    """
    if isinstance(data, list):
        data = {"image_width": w, "image_height": h, "components": data}

    if not isinstance(data, dict):
        raise ValueError(f"Formato inesperado do JSON raiz: {type(data)}")

    data.setdefault("image_width", w)
    data.setdefault("image_height", h)
    data.setdefault("components", [])
    return data


def _filter_components(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove entradas quebradas para reduzir falhas de validação.
    """
    comps = raw.get("components", [])
    if not isinstance(comps, list):
        raw["components"] = []
        return raw

    fixed = []
    for c in comps:
        if not isinstance(c, dict):
            continue
        if "type" not in c or "bbox" not in c:
            continue
        if c["type"] not in ALLOWED_TYPES:
            continue
        bbox = c["bbox"]
        if not isinstance(bbox, list) or len(bbox) != 4:
            continue
        try:
            x1, y1, x2, y2 = [int(v) for v in bbox]
        except Exception:
            continue
        # bbox válida
        if x2 <= x1 or y2 <= y1:
            continue

        label = c.get("label", "")
        conf = c.get("confidence", 0.5)
        try:
            conf = float(conf)
        except Exception:
            conf = 0.5
        conf = max(0.0, min(conf, 1.0))

        fixed.append(
            {
                "type": c["type"],
                "label": str(label) if label is not None else "",
                "bbox": [x1, y1, x2, y2],
                "confidence": conf,
            }
        )

    raw["components"] = fixed
    return raw


def label_one(image_path: Path, debug_dir: Optional[Path] = None) -> Dict[str, Any]:
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Não consegui abrir: {image_path}")
    h, w = img.shape[:2]

    data_url = to_data_url(image_path)

    user_prompt = f"""
Retorne SOMENTE um JSON válido neste formato EXATO:

{{
  "image_width": {w},
  "image_height": {h},
  "components": [
    {{"type":"user","label":"","bbox":[0,0,10,10],"confidence":0.5}}
  ]
}}

Tipos permitidos: {ALLOWED_TYPES}

Observações:
- bbox em pixels [x1,y1,x2,y2] (inteiros).
- label é opcional (se houver texto perto do componente).
- confidence entre 0 e 1.
"""

    resp = client.responses.create(
        model=settings.model_vision,
        input=[
            {
                "role": "system",
                "content": [{"type": "input_text", "text": SYSTEM_PROMPT}],
            },
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": user_prompt},
                    {"type": "input_image", "image_url": data_url},
                ],
            },
        ],
    )

    text = _extract_output_text(resp)

    # debug bruto
    if debug_dir:
        debug_dir.mkdir(parents=True, exist_ok=True)
        (debug_dir / f"{image_path.stem}.raw.txt").write_text(
            text, encoding="utf-8"
        )

    # Parse JSON (com tratamento)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        # salva o texto problemático
        if debug_dir:
            (debug_dir / f"{image_path.stem}.bad_json.txt").write_text(
                text, encoding="utf-8"
            )
        raise ValueError(
            f"Resposta não é JSON válido para {image_path.name}: {e}"
        ) from e

    data = _coerce_to_object(data, w=w, h=h)
    data = _filter_components(data)

    # valida contra o schema Pydantic
    parsed = ComponentsResponse.model_validate(data)
    return parsed.model_dump()


def label_folder(raw_dir: str, out_dir: str, debug_dir: str = "outputs/debug_labels"):
    raw = Path(raw_dir)
    out = Path(out_dir)
    dbg = Path(debug_dir)
    out.mkdir(parents=True, exist_ok=True)
    dbg.mkdir(parents=True, exist_ok=True)

    images = [p for p in raw.iterdir() if p.suffix.lower() in [".png", ".jpg", ".jpeg"]]
    if not images:
        raise ValueError(f"Nenhuma imagem encontrada em: {raw.resolve()}")

    for p in images:
        out_path = out / f"{p.stem}.json"
        if out_path.exists():
            continue

        ann = label_one(p, debug_dir=dbg)

        out_path.write_text(
            json.dumps(ann, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print("ok:", p.name)


if __name__ == "__main__":
    label_folder("data/raw_images", "data/pseudo_labels_json")