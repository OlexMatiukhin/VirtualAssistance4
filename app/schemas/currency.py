from pydantic import BaseModel
from typing import Dict, Optional

class CurrencyDTO(BaseModel):
    base_code: str
    conversion_rates: Dict[str, float]

class ExchangeRateResponse(BaseModel):
    result: str
    base_code: str
    conversion_rates: Dict[str, float]
    error_type: Optional[str] = None