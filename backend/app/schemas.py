from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class BBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class Detection(BaseModel):
    id: int
    label: str
    class_id: int
    confidence: float = Field(ge=0, le=1)
    box: BBox
    text: Optional[str] = Field(None, description="Raw OCR text read from the spine")
    ocr_confidence: Optional[float] = None
    title: Optional[str] = Field(None, description="Matched book title (Open Library)")
    authors: List[str] = []
    year: Optional[int] = None
    isbn: Optional[str] = None
    cover_url: Optional[str] = None
<<<<<<< HEAD
    match_score: Optional[float] = Field(None, description="0-1 similarity between OCR text and the matched book")
=======
    match_score: Optional[float] = Field(
        None, description="0-1 similarity between OCR text and the matched book"
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5


class PredictResponse(BaseModel):
    count: int
    identified: int = Field(0, description="Number of spines matched to a known book")
    detections: List[Detection]
    image_width: int
    image_height: int
    inference_ms: float = Field(description="Detection model time only")
<<<<<<< HEAD
    server_ms: float = Field(description="Total server time incl. decoding, OCR and lookup")
=======
    server_ms: float = Field(
        description="Total server time incl. decoding, OCR and lookup"
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: Optional[str] = None
    gpu_available: bool


class ModelMetadata(BaseModel):
    name: str
    architecture: str
    input_size: int
    classes: List[str]
    metrics: Dict[str, float]
    latency: Dict[str, float] = {}
