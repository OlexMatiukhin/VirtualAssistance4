import logging
from typing import Optional

import httpx
from cachetools import TTLCache, cached

from app.config import settings
from app.schemas.currency import CurrencyDTO, ExchangeRateResponse
from app.schemas.geo import GeoResponseDTO
from app.schemas.weather import WeatherDTO, WeatherOpenAPIResponse

logger = logging.getLogger(__name__)

_weather_cache: TTLCache = TTLCache(maxsize=1000, ttl=600)
_currency_cache: TTLCache = TTLCache(maxsize=200, ttl=3600)

class AssistantService:

    def get_geo_by_city(self, city: str) -> GeoResponseDTO:
        with httpx.Client(base_url=settings.openweather_base_url) as client:
            response = client.get("/geo/1.0/direct", params={
                "q": city,
                "limit": 1,
                "appid": settings.openweather_api_key,
            })
            response.raise_for_status()
            data = response.json()

        if not data:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Місто не знайдено: {city}"
            )

        return GeoResponseDTO(**data[0])
    def get_weather_by_geo(self, geo: GeoResponseDTO) -> WeatherOpenAPIResponse:
        with httpx.Client(base_url=settings.openweather_base_url) as client:
            response = client.get("/data/2.5/weather", params={
                "lat": geo.lat,
                "lon": geo.lon,
                "appid": settings.openweather_api_key,
                "units": settings.openweather_units,
                "lang": settings.openweather_lang,
            })
            response.raise_for_status()

        return WeatherOpenAPIResponse(**response.json())

    def get_weather_by_city(self, city: str) -> WeatherDTO:
        cache_key = city.strip().lower()

        # Проверяем кэш вручную (аналог @Cacheable)
        if cache_key in _weather_cache:
            return _weather_cache[cache_key]

        from fastapi import HTTPException, status
        try:
            geo = self.get_geo_by_city(city)
            weather_response = self.get_weather_by_geo(geo)

            main_str: Optional[str] = None
            description: Optional[str] = None
            if weather_response.weather:
                main_str = weather_response.weather[0].main
                description = weather_response.weather[0].description

            result = WeatherDTO(
                temp=int(weather_response.main.temp) if weather_response.main else None,
                feels_like=int(weather_response.main.feels_like) if weather_response.main else None,
                humidity=weather_response.main.humidity if weather_response.main else None,
                speed=weather_response.wind.speed if weather_response.wind else None,
                main=main_str,
                description=description,
                country=weather_response.sys.country if weather_response.sys else None,
            )

            _weather_cache[cache_key] = result  # сохраняем в кэш
            return result

        except HTTPException:
            raise
        except httpx.HTTPError as e:
            logger.error("OpenWeather API недоступне для міста '%s': %s", city, str(e))
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Сервіс погоди тимчасово недоступний. Спробуйте пізніше",
            )
        except Exception as e:
            logger.error("Внутрішня помилка при отриманні погоди для '%s': %s", city, str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Внутрішня помилка сервера",
            )

    def get_currency(self, base: str) -> CurrencyDTO:

        from fastapi import HTTPException
        base = base.strip().upper()
        cache_key = base

        if cache_key in _currency_cache:
            logger.info("Currency cache hit: %s", base)
            return _currency_cache[cache_key]

        try:
            with httpx.Client(base_url=settings.exchangerate_base_url) as client:
                response = client.get(
                    f"/v6/{settings.exchangerate_api_key}/latest/{base}",
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()

            parsed = ExchangeRateResponse(**data)

            if parsed.result != "success":
                # ExchangeRate-API возвращает 200 даже при ошибке, проверяем result
                error_map = {
                    "unsupported-code": f"Валюта '{base}' не підтримується.",
                    "malformed-request": "Некоректний запит до API валют.",
                    "invalid-key": "Невалідний API-ключ для сервісу валют.",
                    "quota-reached": "Вичерпано ліміт запитів до сервісу валют.",
                    "plan-upgrade-required": "Потрібен апгрейд плану ExchangeRate-API.",
                }
                detail = error_map.get(parsed.error_type or "",
                                       f"Помилка ExchangeRate-API: {parsed.error_type}")
                raise HTTPException(status_code=400, detail=detail)

            result = CurrencyDTO(
                base_code=parsed.base_code,
                conversion_rates=parsed.conversion_rates,
            )
            _currency_cache[cache_key] = result
            return result

        except HTTPException:
            raise
        except httpx.HTTPStatusError as e:
            logger.error("ExchangeRate HTTP помилка для '%s': %s", base, e)
            # 404 от API = невідома валюта
            if e.response.status_code == 404:
                raise HTTPException(status_code=404,
                                    detail=f"Валюта '{base}' не знайдена.")
            raise HTTPException(status_code=502,
                                detail="Сервіс валют тимчасово недоступний.")
        except httpx.RequestError as e:
            logger.error("ExchangeRate недоступний для '%s': %s", base, e)
            raise HTTPException(status_code=503,
                                detail="Сервіс валют тимчасово недоступний.")
        except Exception as e:
            logger.error("Внутрішня помилка валют для '%s': %s", base, e)
            raise HTTPException(status_code=500, detail="Внутрішня помилка сервера.")


assistant_service = AssistantService()