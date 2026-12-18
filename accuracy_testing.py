
from ultralytics import YOLO

# Load your best trained model
model = YOLO(
    r"C:\Users\Administrator\Documents\CVMaXx\models\best_detect.pt"
)

# Evaluate using the independent test dataset
metrics = model.val(
    data=r"C:\Users\Administrator\Documents\CVMaXx\models\CVMaXX.yaml",
    split="test",
    imgsz=640,
    batch=16,
    plots=True
)

# Display results
print("\nYOLOv8 Test Performance")
print("-----------------------")
print(f"Precision:  {metrics.box.mp:.4f}")
print(f"Recall:     {metrics.box.mr:.4f}")
print(f"mAP50:      {metrics.box.map50:.4f}")
print(f"mAP50-95:   {metrics.box.map:.4f}")
