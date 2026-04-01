from fastapi import APIRouter

from app.schemas.currency import CurrencyDTO
from app.schemas.weather import WeatherDTO
from app.services.assistant_service import assistant_service

router = APIRouter(prefix="/api/info", tags=["info"])

@router.get("/weather", response_model=WeatherDTO)
def get_weather(city: str) -> WeatherDTO:
    return assistant_service.get_weather_by_city(city)


@router.get("/currency", response_model=CurrencyDTO)
def get_currency(base: str) -> CurrencyDTO:
    return assistant_service.get_currency(base)