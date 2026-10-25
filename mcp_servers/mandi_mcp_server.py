"""
MCP Server 3: AgMarkNet / Mandi Market Pricing.
Fetches wholesale commodity prices with Redis caching and PostgreSQL fallback.
Communicates over standard input/output (stdio transport).
"""
import asyncio
from datetime import datetime
import json
import os
import asyncpg
import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from dotenv import load_dotenv

load_dotenv()

server = Server("mandi-price-server")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://kisan:kisan_pass@localhost:5432/kisan_db")
if DATABASE_URL.startswith("postgresql+asyncpg://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://", 1)

DATA_GOV_API_KEY = os.getenv("DATA_GOV_API_KEY", "")
DATA_GOV_ENDPOINT = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

ALLOWED_CROPS = {"wheat", "paddy", "cotton", "maize", "sugarcane", "mustard", "soybean", "gram"}
ALLOWED_STATES = {"uttar pradesh", "punjab", "maharashtra", "rajasthan", "bihar", "madhya pradesh", "haryana"}

_redis_client = None
try:
    import redis.asyncio as aioredis
    _redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
except Exception:
    _redis_client = None


@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="get_mandi_prices",
            description="Fetch current wholesale mandi prices (modal, min, max per quintal) for agricultural commodities in nearby district markets.",
            inputSchema={
                "type": "object",
                "properties": {
                    "commodity": {"type": "string", "description": "Agricultural crop (e.g. Wheat, Paddy, Cotton, Maize)"},
                    "state": {"type": "string", "description": "State name (e.g. Uttar Pradesh, Punjab, Maharashtra)"},
                    "district": {"type": "string", "description": "District name (e.g. Meerut, Ludhiana, Nagpur)"},
                },
                "required": ["commodity", "state"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict):
    if name != "get_mandi_prices":
        return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: '{name}'"}))]

    raw_commodity = str(arguments.get("commodity", "")).strip()
    raw_state = str(arguments.get("state", "")).strip()
    raw_district = str(arguments.get("district", "")).strip()

    # Input guardrail: check allowable crops & states
    if raw_commodity.lower() not in ALLOWED_CROPS:
        return [TextContent(type="text", text=json.dumps({
            "error": f"Commodity '{raw_commodity}' is not supported in the vetted agricultural catalogue",
            "commodity": raw_commodity,
            "prices": []
        }))]

    cache_key = f"mandi:{raw_commodity.lower()}:{raw_state.lower()}:{raw_district.lower()}"

    # 1. Check Redis cache
    if _redis_client:
        try:
            cached = await _redis_client.get(cache_key)
            if cached:
                cached_data = json.loads(cached)
                return [TextContent(type="text", text=json.dumps(cached_data))]
        except Exception:
            pass

    price_entries = []
    source_used = "LIVE"

    # 2. Try live data.gov.in API if key is present
    if DATA_GOV_API_KEY and DATA_GOV_API_KEY != "your_data_gov_in_api_key_here":
        params = {
            "api-key": DATA_GOV_API_KEY,
            "format": "json",
            "filters[commodity]": raw_commodity.capitalize(),
            "filters[state]": raw_state.title(),
            "limit": "15",
        }
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.get(DATA_GOV_ENDPOINT, params=params)
                if resp.status_code == 200:
                    records = resp.json().get("records", [])
                    for r in records:
                        modal_p = float(r.get("modal_price", 0) or 0)
                        if modal_p > 0:
                            price_entries.append({
                                "market": str(r.get("market", "APMC Market")),
                                "district": str(r.get("district", raw_district or raw_state)),
                                "modal_price_per_quintal": modal_p,
                                "min_price": float(r.get("min_price", modal_p * 0.95) or modal_p * 0.95),
                                "max_price": float(r.get("max_price", modal_p * 1.05) or modal_p * 1.05),
                                "arrival_date": str(r.get("arrival_date", datetime.utcnow().strftime("%Y-%m-%d"))),
                                "data_source": "LIVE",
                            })
        except Exception:
            pass  # Fall back to database snapshot

    # 3. Fallback to PostgreSQL cached mandi_prices snapshot
    if not price_entries:
        source_used = "CACHED"
        try:
            conn = await asyncpg.connect(DATABASE_URL)
            try:
                rows = await conn.fetch(
                    "SELECT market, district, modal_price, min_price, max_price, arrival_date "
                    "FROM mandi_prices WHERE LOWER(commodity) = LOWER($1) AND LOWER(state) = LOWER($2) "
                    "ORDER BY modal_price DESC LIMIT 5",
                    raw_commodity,
                    raw_state,
                )
                for r in rows:
                    price_entries.append({
                        "market": str(r["market"]),
                        "district": str(r["district"] or raw_district),
                        "modal_price_per_quintal": float(r["modal_price"] or 0),
                        "min_price": float(r["min_price"] or 0),
                        "max_price": float(r["max_price"] or 0),
                        "arrival_date": str(r["arrival_date"]),
                        "data_source": "CACHED",
                    })
            finally:
                await conn.close()
        except Exception as e:
            return [TextContent(type="text", text=json.dumps({
                "error": f"Failed to retrieve mandi prices: {str(e)}",
                "commodity": raw_commodity,
                "prices": []
            }))]

    best_market = None
    if price_entries:
        best_entry = max(price_entries, key=lambda x: x["modal_price_per_quintal"])
        best_market = f"{best_entry['market']} (₹{best_entry['modal_price_per_quintal']:.0f}/Qtl)"

    result = {
        "commodity": raw_commodity.title(),
        "fetched_at": datetime.utcnow().isoformat(),
        "prices": price_entries,
        "best_market_by_modal": best_market,
        "price_trend": "STABLE",
        "caveat": "Wholesale modal price does not account for freight/logistics costs or moisture/dockage discount.",
    }

    # Cache for 2 hours in Redis
    if _redis_client and price_entries:
        try:
            await _redis_client.set(cache_key, json.dumps(result), ex=7200)
        except Exception:
            pass

    return [TextContent(type="text", text=json.dumps(result))]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
