import os
import random
import shutil
import zipfile
from pathlib import Path
import requests

ZENODO_ZIP_URL = "https://zenodo.org/records/13831664/files/UML_Diagram_Dataset.zip?download=1"

OUT_DIR = Path("uml_arch_dataset_200")
RAW_DIR = OUT_DIR / "raw"
SAMPLED_DIR = OUT_DIR / "sampled_200"

def download_file(url: str, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)

def unzip(zip_path: Path, dest_dir: Path):
    dest_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(dest_dir)

def list_images(root: Path):
    exts = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff", ".webp"}
    return [p for p in root.rglob("*") if p.suffix.lower() in exts]

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    zip_path = OUT_DIR / "UML_Diagram_Dataset.zip"
    if not zip_path.exists():
        print("Baixando zip do Zenodo...")
        download_file(ZENODO_ZIP_URL, zip_path)

    if not RAW_DIR.exists() or not any(RAW_DIR.iterdir()):
        print("Descompactando...")
        unzip(zip_path, RAW_DIR)

    imgs = list_images(RAW_DIR)
    if len(imgs) < 200:
        raise RuntimeError(f"Só encontrei {len(imgs)} imagens. Esperava >= 200.")

    random.seed(42)
    chosen = random.sample(imgs, 200)

    if SAMPLED_DIR.exists():
        shutil.rmtree(SAMPLED_DIR)
    SAMPLED_DIR.mkdir(parents=True, exist_ok=True)

    # copia preservando “rótulo” por pasta (quando existir)
    # ex: .../component/... -> label=component
    for p in chosen:
        parts = [x.lower() for x in p.parts]
        label = "unknown"
        for candidate in ["component", "deployment", "sequence", "activity", "class", "usecase", "use_case", "use-case"]:
            if candidate in parts:
                label = candidate.replace("_", "").replace("-", "")
                break

        dest_label_dir = SAMPLED_DIR / label
        dest_label_dir.mkdir(parents=True, exist_ok=True)

        dest = dest_label_dir / p.name
        # evita colisão de nomes
        if dest.exists():
            dest = dest_label_dir / f"{p.stem}_{random.randint(1000,9999)}{p.suffix}"
        shutil.copy2(p, dest)

    print("Pronto!")
    print(f"Dataset amostrado em: {SAMPLED_DIR.resolve()}")

if __name__ == "__main__":
    main()