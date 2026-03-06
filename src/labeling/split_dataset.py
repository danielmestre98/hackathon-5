from pathlib import Path
import random
import shutil
import yaml

CLASSES = [
  "user","client","api_gateway","service","database",
  "cache","queue","storage","auth","external_system"
]

def split(raw_images="data/raw_images", labels_all="data/labels_all", out_root="data", seed=42):
    random.seed(seed)
    imgs = [p for p in Path(raw_images).iterdir() if p.suffix.lower() in [".png",".jpg",".jpeg"]]
    imgs.sort()
    random.shuffle(imgs)

    n = len(imgs)
    n_train = int(n*0.7)
    n_val = int(n*0.2)
    train = imgs[:n_train]
    val = imgs[n_train:n_train+n_val]
    test = imgs[n_train+n_val:]

    def copy_split(items, split_name):
        img_out = Path(out_root)/"images"/split_name
        lab_out = Path(out_root)/"labels"/split_name
        img_out.mkdir(parents=True, exist_ok=True)
        lab_out.mkdir(parents=True, exist_ok=True)
        for im in items:
            shutil.copy2(im, img_out/im.name)
            lab = Path(labels_all)/f"{im.stem}.txt"
            if lab.exists():
                shutil.copy2(lab, lab_out/lab.name)
            else:
                # sem label vira arquivo vazio (YOLO aceita)
                (lab_out/f"{im.stem}.txt").write_text("", encoding="utf-8")

    copy_split(train,"train")
    copy_split(val,"val")
    copy_split(test,"test")

    yolo_yaml = {
        "path": str(Path(out_root).resolve()),
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "names": {i:n for i,n in enumerate(CLASSES)}
    }
    Path(out_root, "yolo.yaml").write_text(yaml.safe_dump(yolo_yaml, sort_keys=False), encoding="utf-8")
    print("OK. yolo.yaml criado em data/yolo.yaml")

if __name__ == "__main__":
    split()