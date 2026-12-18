import mlflow

mlflow.set_tracking_uri("http://localhost:5000")
mlflow.set_experiment("ShelfScan-Demo")

with mlflow.start_run(run_name="demo-baseline"):
    mlflow.log_params({"model": "yolov8n", "epochs": 1, "imgsz": 640})
    mlflow.log_metrics({"mAP50": 0.90, "mAP50-95": 0.60, "precision": 0.86, "recall": 0.84})
    mlflow.log_artifact("models/metadata.json")

with mlflow.start_run(run_name="demo-advanced"):
    mlflow.log_params({"model": "yolov8s", "epochs": 80, "imgsz": 640})
    mlflow.log_metrics({"mAP50": 0.94, "mAP50-95": 0.65, "precision": 0.90, "recall": 0.88})

print("2 runs créés dans MLflow")
