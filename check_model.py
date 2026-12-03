
from ultralytics import YOLO

model_path = r"C:\Users\Administrator\Documents\CVMaXx\models\best_detect.pt"
model = YOLO(model_path)

print("Model task:", model.task)
print("Model classes:", model.names)
