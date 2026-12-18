# Training / orchestration environment (CPU). For GPU training use the Colab notebook,
# or switch the torch line to a CUDA wheel index.
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgl1 git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu
COPY training/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY orchestration ./orchestration
COPY monitoring ./monitoring
COPY backend/app ./backend/app
COPY params.yaml dvc.yaml ./
ENV PYTHONPATH=/app
CMD ["python", "-m", "orchestration.serve"]
