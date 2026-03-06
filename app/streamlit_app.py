from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.detector.predict_yolo import predict
from src.threat_model.analyze_stride import analyze
from src.report.render_md import render_md

st.set_page_config(page_title="Threat Modeling com IA", layout="wide")

DEFAULT_MODEL_CANDIDATES = [
    "outputs/yolo_train/weights/best.pt",
    "runs/detect/outputs/yolo_train/weights/best.pt",
    "runs/detect/train/weights/best.pt",
]


def find_default_model_path() -> str:
    for candidate in DEFAULT_MODEL_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return DEFAULT_MODEL_CANDIDATES[0]


def ensure_reports_dir() -> Path:
    reports_dir = Path("outputs/reports")
    reports_dir.mkdir(parents=True, exist_ok=True)
    return reports_dir


def load_class_names() -> dict[int, str]:
    yaml_path = ROOT_DIR / "data" / "yolo.yaml"
    if not yaml_path.exists():
        return {}

    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    names = data.get("names", {})
    if isinstance(names, list):
        return {i: name for i, name in enumerate(names)}
    if isinstance(names, dict):
        converted = {}
        for k, v in names.items():
            try:
                converted[int(k)] = v
            except Exception:
                pass
        return converted
    return {}


def extract_components_list(comps):
    if isinstance(comps, dict):
        for key in ["components", "detections", "items", "objects", "predictions"]:
            value = comps.get(key)
            if isinstance(value, list):
                return value
    if isinstance(comps, list):
        return comps
    return []


def draw_boxes(image: Image.Image, comps) -> Image.Image:
    annotated = image.copy()
    draw = ImageDraw.Draw(annotated)
    class_names = load_class_names()

    items = extract_components_list(comps)

    for item in items:
        if not isinstance(item, dict):
            continue

        bbox = (
            item.get("bbox_xyxy")
            or item.get("bbox")
            or item.get("xyxy")
            or item.get("box")
        )

        if not bbox or len(bbox) != 4:
            continue

        try:
            x1, y1, x2, y2 = [float(v) for v in bbox]
        except Exception:
            continue

        cls_id = item.get("class_id")
        label = item.get("label")

        if label is None and cls_id is not None:
            try:
                label = class_names.get(int(cls_id), str(cls_id))
            except Exception:
                label = str(cls_id)

        conf = item.get("confidence")
        if conf is not None:
            try:
                text = f"{label} ({float(conf):.2f})"
            except Exception:
                text = str(label)
        else:
            text = str(label) if label is not None else "obj"

        draw.rectangle([x1, y1, x2, y2], outline="red", width=3)
        draw.text((x1 + 4, max(4, y1 - 18)), text, fill="red")

    return annotated


st.title("Threat Modeling com IA")
st.caption("Upload do diagrama -> deteccao de componentes -> analise STRIDE -> relatorio")

with st.sidebar:
    st.header("Configuracoes")

    weights_path = st.text_input(
        "Caminho do best.pt",
        value=find_default_model_path(),
    )

uploaded_file = st.file_uploader(
    "Envie a imagem do diagrama",
    type=["png", "jpg", "jpeg"],
)

if uploaded_file is None:
    st.info("Faca upload de uma imagem para iniciar a analise.")
    st.stop()

image = Image.open(uploaded_file).convert("RGB")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Imagem original")
    st.image(image, width="stretch")

with col2:
    st.subheader("Pre-validacao")
    if Path(weights_path).exists():
        st.success("Modelo encontrado.")
    else:
        st.warning("Modelo nao encontrado nesse caminho.")

if st.button("Analisar", type="primary", width="stretch"):
    if not Path(weights_path).exists():
        st.error("O arquivo best.pt nao foi encontrado. Ajuste o caminho na barra lateral.")
        st.stop()

    with tempfile.TemporaryDirectory() as tmpdir:
        temp_image_path = Path(tmpdir) / uploaded_file.name
        image.save(temp_image_path)

        try:
            comps = predict(str(temp_image_path), weights_path)
        except Exception as exc:
            st.error(f"Erro ao executar predict(): {exc}")
            st.stop()

        st.subheader("Saida bruta do predict()")
        st.json(comps)

        try:
            annotated_image = draw_boxes(image, comps)
            st.subheader("Imagem com componentes detectados")
            st.image(annotated_image, width="stretch")
        except Exception as exc:
            st.warning(f"Nao foi possivel desenhar os boxes automaticamente: {exc}")

        try:
            analysis = analyze(comps)
        except Exception as exc:
            st.error(f"Erro ao executar analyze(comps): {exc}")
            st.stop()

        st.subheader("Analise STRIDE")
        st.json(analysis)

        reports_dir = ensure_reports_dir()
        report_path = reports_dir / "report.md"

        try:
            render_md(comps, analysis, str(report_path))
        except Exception as exc:
            st.error(f"Erro ao executar render_md(comps, analysis, path): {exc}")
            st.stop()

        if not report_path.exists():
            st.error("O render_md() foi executado, mas o report.md nao foi gerado.")
            st.stop()

        report_content = report_path.read_text(encoding="utf-8")

        st.subheader("Previa do relatorio")
        st.markdown(report_content)

        st.download_button(
            label="Baixar report.md",
            data=report_content.encode("utf-8"),
            file_name="report.md",
            mime="text/markdown",
            width="stretch",
        )