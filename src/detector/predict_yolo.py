from ultralytics import YOLO
import cv2

CLASSES = [
  "user","client","api_gateway","service","database",
  "cache","queue","storage","auth","external_system"
]

def predict(image_path: str, weights_path: str):
    model = YOLO(weights_path)
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError("Não abriu imagem.")
    h,w = img.shape[:2]

    r = model.predict(source=image_path, conf=0.25, iou=0.5, verbose=False)[0]

    comps = []
    for b in r.boxes:
        cls_id = int(b.cls.item())
        conf = float(b.conf.item())
        x1,y1,x2,y2 = [int(v) for v in b.xyxy[0].tolist()]
        comps.append({
            "id": f"c{len(comps)+1}",
            "type": CLASSES[cls_id],
            "bbox": [x1,y1,x2,y2],
            "conf": conf
        })

    return {"image_width": w, "image_height": h, "components": comps}

if __name__ == "__main__":
    out = predict("data/raw_images/exemplo.png", "outputs/yolo_train/weights/best.pt")
    print(out)