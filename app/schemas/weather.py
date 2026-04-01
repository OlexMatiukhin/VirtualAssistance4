from pydantic import BaseModel, Field
from typing import Optional, List

class WeatherDTO(BaseModel):
    temp: Optional[int]
    feels_like: Optional[int]
    humidity: Optional[int]
    speed: Optional[float]
    main: Optional[str]
    description: Optional[str]
    country: Optional[str]

class MainDTO(BaseModel):
    temp: float
    feels_like: float
    humidity: int

class WindDTO(BaseModel):
    speed: float

class WeatherItemDTO(BaseModel):
    main: str
    description: str

class SysDTO(BaseModel):
    country: str

class WeatherOpenAPIResponse(BaseModel):
    main: Optional[MainDTO]
    wind: Optional[WindDTO]
    weather: Optional[List[WeatherItemDTO]]
    visibility: Optional[int]
    name: Optional[str]
    sys: Optional[SysDTO]