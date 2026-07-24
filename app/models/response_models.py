from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class BoundingBox(BaseModel):
    x: int = Field(..., description="X coordinate of top-left corner")
    y: int = Field(..., description="Y coordinate of top-left corner")
    width: int = Field(..., description="Width of bounding box")
    height: int = Field(..., description="Height of bounding box")


class FieldResult(BaseModel):
    name: str = Field(..., description="Name of the document field (e.g., VIN)")
    value: str = Field(..., description="Extracted value after parsing and normalization")
    confidence: float = Field(..., description="Field-specific confidence score (0.0 to 1.0)")
    boundingBox: Dict[str, Any] = Field(default={}, description="Visual bounding box metadata")
    warnings: List[str] = Field(default=[], description="Warnings about field formatting or confidence")


class OcrResponse(BaseModel):
    success: bool = Field(..., description="Indicates whether OCR succeeded overall")
    documentType: str = Field(..., description="The document template class used")
    overallConfidence: float = Field(..., description="Aggregated confidence across all fields")
    processingTimeMs: int = Field(..., description="Total processing time in milliseconds")
    fields: List[FieldResult] = Field(..., description="Extracted structured fields")
    rawText: str = Field(..., description="Raw aggregated text across all ROIs")
    warnings: List[str] = Field(default=[], description="Global warnings about document quality")
