import mlflow

mlflow.set_tracking_uri("http://localhost:5000")
mlflow.set_experiment("ShelfScan-Demo")

with mlflow.start_run(run_name="register-best-onnx") as run:
    mlflow.log_artifact("models/best.onnx")
    mlflow.log_artifact("models/metadata.json")
    model_uri = f"runs:/{run.info.run_id}/best.onnx"
    mv = mlflow.register_model(model_uri, "shelfscan-yolov8n")
    print("Model registered:", mv.name, "version", mv.version)
