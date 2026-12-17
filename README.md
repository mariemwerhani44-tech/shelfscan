# ShelfScan

Detect book spines on a shelf photo and build an inventory. FastAPI + React + YOLOv8 (ONNX Runtime) + DVC + MLflow + Docker + GitHub Actions.

## 1. Get the data
1. Download a "book spine" dataset from Roboflow Universe in **YOLOv8** format into `data/raw/` (folders `train/ valid/ test/`).
2. Adjust the class names in `src/data/data.yaml`.
3. Check for leakage: `python -m src.data.dataset`
4. Version it with DVC:
```bash
git init && dvc init
dvc add data/raw
git add data/raw.dvc .gitignore && git commit -m "Track dataset with DVC"
dvc remote add -d storage <gdrive-or-s3-or-local-path>
```

## 2. Train and export (use Colab/Kaggle GPU)
```bash
pip install ultralytics mlflow onnxruntime pyyaml
docker compose up -d mlflow                     # MLflow UI on http://localhost:5000
python -m src.models.train --model yolov8n.pt --run-name baseline
python -m src.models.train --model yolov8s.pt --run-name advanced --epochs 80
python -m src.models.evaluate --weights models/advanced.pt --out models   # writes models/best.onnx + metadata.json
```
In the MLflow UI, promote the best registered version to Staging/Production. Then `dvc add models/best.onnx`.

## 3. Run everything
```bash
docker compose up --build
```
- App: http://localhost:3000 
- API docs: http://localhost:8000/docs 
- MLflow: http://localhost:5000

Add 3 example photos to `frontend/public/samples/` (`shelf1.jpg` ...).

## 4. Develop
```bash
cd backend && pip install -r requirements.txt && pytest && black app tests && flake8 app tests
cd frontend && npm install && npm run dev      # http://localhost:5173 (proxies /api to :8000)
```
Run the backend locally with `MODEL_PATH=../models/best.onnx META_PATH=../models/metadata.json uvicorn app.main:app --reload` from `backend/`.

## How books are identified
1. YOLO finds each spine box.
2. Each crop is upscaled, contrast-enhanced and read by RapidOCR (ONNX, no PyTorch). Tall crops are tried in 3 orientations and the most confident text wins.
3. The text is searched on Open Library (`openlibrary.org/search.json`); the best candidate is accepted only if its fuzzy similarity score is at least `MATCH_MIN_SCORE` (default 0.55). It returns title, authors, year, ISBN and cover.
4. Unmatched spines keep their raw OCR text. The backend needs internet access for step 3.

Call `POST /predict?identify=true` (or tick "Identify books" in the UI). Use `ocr=true` for OCR only.

## Experiments to put in the report
Baseline YOLOv8n vs YOLOv8s/m: mAP@[.5:.95], precision/recall, count accuracy, latency (PyTorch vs ONNX FP32 vs FP16). Try `yolov8s-seg.pt` for tilted spines.

For the report, measure identification accuracy: hand-label ~30 spines (true title), then count how many are read correctly, matched correctly, matched wrongly and left unmatched.

## Tuning (environment variables on the backend)
- `MATCH_MIN_SCORE` (default 0.7): stricter = fewer wrong book matches, more unidentified spines.
- `OCR_MIN_CONF` (default 0.6): spines read with lower OCR confidence are not looked up.
- `OCR_WORKERS` (default 4): parallel OCR threads. `WARMUP_OCR=0` disables loading OCR at startup.
