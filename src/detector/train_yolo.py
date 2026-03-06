from ultralytics import YOLO
from pathlib import Path

def train():
    data_yaml = "data/yolo.yaml"
    model = YOLO("yolov8n.pt")  # rápido pro MVP

    results = model.train(
        data=data_yaml,
        imgsz=640,
        epochs=80,
        batch=16,
        project="outputs",
        name="yolo_train",
        exist_ok=True
    )

    # melhor peso em outputs/yolo_train/weights/best.pt
    best = Path("outputs/yolo_train/weights/best.pt")
    print("Best:", best)

if __name__ == "__main__":
    train()