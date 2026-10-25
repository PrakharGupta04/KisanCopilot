"""
MCP Server 2: Agro-Meteorological Weather Forecast.
Queries Open-Meteo API with Redis caching and agro-risk heuristics.
Communicates over standard input/output (stdio transport).
"""
import asyncio
from datetime import datetime
import json
import os
import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from dotenv import load_dotenv

load_dotenv()

server = Server("weather-forecast-server")

OPEN_METEO_BASE_URL = os.getenv("OPEN_METEO_BASE_URL", "https://api.open-meteo.com/v1/forecast")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Optional Redis connection
_redis_client = None
try:
    import redis.asyncio as aioredis
    _redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
except Exception:
    _redis_client = None


def validate_indian_coordinates(lat: float, lon: float) -> bool:
    # India bounding box roughly: Lat 6°N - 38°N, Lon 68°E - 98°E
    return 6.0 <= lat <= 38.0 and 68.0 <= lon <= 98.0


@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="get_weather_forecast",
            description="Retrieve 7-day weather forecast, rain accumulation, temperature extremes, and drought/flood risks for farm coordinates.",
            inputSchema={
                "type": "object",
                "properties": {
                    "lat": {"type": "number", "description": "Latitude coordinate in India"},
                    "lon": {"type": "number", "description": "Longitude coordinate in India"},
                    "location_name": {"type": "string", "description": "Village or District name"},
                    "days": {"type": "integer", "description": "Forecast days (default 7)", "default": 7},
                },
                "required": ["lat", "lon"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict):
    if name != "get_weather_forecast":
        return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: '{name}'"}))]

    lat = float(arguments.get("lat", 0.0))
    lon = float(arguments.get("lon", 0.0))
    location_name = str(arguments.get("location_name", f"Lat {lat:.2f}, Lon {lon:.2f}"))
    days = min(max(int(arguments.get("days", 7)), 1), 14)

    # Guardrail: Check Indian geographic boundary
    if not validate_indian_coordinates(lat, lon):
        return [TextContent(type="text", text=json.dumps({
            "error": f"Coordinates ({lat}, {lon}) outside valid agricultural boundary for India (Lat 6-38, Lon 68-98)",
            "data_source": "UNAVAILABLE"
        }))]

    cache_key = f"weather:{lat:.2f}:{lon:.2f}:{days}"

    # Check Redis cache
    if _redis_client:
        try:
            cached = await _redis_client.get(cache_key)
            if cached:
                cached_data = json.loads(cached)
                cached_data["data_source"] = "CACHED"
                return [TextContent(type="text", text=json.dumps(cached_data))]
        except Exception:
            pass  # Fail gracefully to live API

    # Live call to Open-Meteo
    url = (
        f"{OPEN_METEO_BASE_URL}?latitude={lat}&longitude={lon}"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_sum"
        f"&timezone=Asia/Kolkata&forecast_days={days}"
    )

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                daily = data.get("daily", {})
                max_temps = daily.get("temperature_2m_max", [])
                min_temps = daily.get("temperature_2m_min", [])
                rainfalls = daily.get("precipitation_sum", [])

                max_t = max(max_temps) if max_temps else 32.0
                min_t = min(min_temps) if min_temps else 20.0
                total_rain = sum(r for r in rainfalls if r is not None)

                # Agro-risk heuristics
                drought_risk = "LOW"
                flood_risk = "LOW"
                advisory_parts = []

                if total_rain < 5.0 and max_t >= 38.0:
                    drought_risk = "HIGH"
                    advisory_parts.append("High heat stress and drought risk. Schedule light, frequent irrigations in early mornings or evenings.")
                elif total_rain < 10.0:
                    drought_risk = "MEDIUM"
                    advisory_parts.append("Dry spell expected. Maintain soil moisture through mulching.")

                if total_rain > 120.0:
                    flood_risk = "HIGH"
                    advisory_parts.append("Heavy rainfall warning! Clear field drainage channels immediately to prevent waterlogging.")
                elif total_rain > 60.0:
                    flood_risk = "MEDIUM"
                    advisory_parts.append("Moderate to heavy showers anticipated. Avoid pesticide spraying before rains.")

                if not advisory_parts:
                    advisory_parts.append(f"Favorable conditions with {total_rain:.1f} mm rain and peak temp {max_t:.1f}°C. Proceed with routine field operations.")

                weather_res = {
                    "data_source": "OPEN_METEO",
                    "fetched_at": datetime.utcnow().isoformat(),
                    "location": location_name,
                    "forecast_days": days,
                    "max_temp_c": round(max_t, 1),
                    "min_temp_c": round(min_t, 1),
                    "rainfall_mm_7day": round(total_rain, 1),
                    "drought_risk": drought_risk,
                    "flood_risk": flood_risk,
                    "crop_advisory": " ".join(advisory_parts),
                    "uncertainty_note": "Weather forecast model from Open-Meteo. Cross-verify with district agromet bulletins.",
                }

                # Cache in Redis with 1 hour TTL
                if _redis_client:
                    try:
                        await _redis_client.set(cache_key, json.dumps(weather_res), ex=3600)
                    except Exception:
                        pass

                return [TextContent(type="text", text=json.dumps(weather_res))]
            else:
                return [TextContent(type="text", text=json.dumps({
                    "error": f"Open-Meteo returned status {resp.status_code}",
                    "data_source": "UNAVAILABLE"
                }))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({
            "error": f"Weather API error: {str(e)}",
            "data_source": "UNAVAILABLE"
        }))]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
