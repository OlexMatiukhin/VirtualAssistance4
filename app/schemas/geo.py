from pydantic import BaseModel
from typing import Optional

class GeoResponseDTO(BaseModel):
    name: str
    lat: float
    lon: float
    country: str
    state: Optional[str] = None