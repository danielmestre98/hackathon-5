from pathlib import Path
import json

# mesma ordem para ids de classe
CLASSES = [
  "user","client","api_gateway","service","database",
  "cache","queue","storage","auth","external_system"
]
CLASS_TO_ID = {c:i for i,c in enumerate(CLASSES)}

def xyxy_to_yolo(x1,y1,x2,y2,w,h):
    # clamp
    x1 = max(0, min(x1, w-1))
    x2 = max(0, min(x2, w-1))
    y1 = max(0, min(y1, h-1))
    y2 = max(0, min(y2, h-1))
    bw = max(1, x2-x1)
    bh = max(1, y2-y1)
    xc = x1 + bw/2
    yc = y1 + bh/2
    return (xc/w, yc/h, bw/w, bh/h)

def convert_one(json_path: Path, out_txt: Path, conf_min: float = 0.35):
    data = json.loads(json_path.read_text(encoding="utf-8"))
    w = int(data["image_width"])
    h = int(data["image_height"])

    lines = []
    for c in data["components"]:
        if c.get("confidence", 1.0) < conf_min:
            continue
        cls = c["type"]
        if cls not in CLASS_TO_ID:
            continue
        x1,y1,x2,y2 = c["bbox"]
        xc,yc,bw,bh = xyxy_to_yolo(x1,y1,x2,y2,w,h)
        lines.append(f"{CLASS_TO_ID[cls]} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}")

    out_txt.parent.mkdir(parents=True, exist_ok=True)
    out_txt.write_text("\n".join(lines), encoding="utf-8")

def convert_all(json_dir="data/pseudo_labels_json", labels_dir="data/labels_all"):
    jd = Path(json_dir)
    ld = Path(labels_dir)
    ld.mkdir(parents=True, exist_ok=True)
    for p in jd.glob("*.json"):
        convert_one(p, ld / f"{p.stem}.txt")

if __name__ == "__main__":
    convert_all()