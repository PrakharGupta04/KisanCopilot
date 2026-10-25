"""
MCP Server 1: Farmer Profile & KCC Account Lookup.
Communicates over standard input/output (stdio transport).
"""
import asyncio
import json
import os
import re
import asyncpg
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from dotenv import load_dotenv

load_dotenv()

server = Server("farmer-kcc-server")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://kisan:kisan_pass@localhost:5432/kisan_db")
# asyncpg expects postgresql:// (not postgresql+asyncpg://)
if DATABASE_URL.startswith("postgresql+asyncpg://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://", 1)


def is_valid_uuid(val: str) -> bool:
    pattern = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
    return bool(re.match(pattern, str(val).lower().strip()))


@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="get_farmer_profile",
            description="Lookup synthetic farmer profile by UUID (land size, crops, village, district, state, coordinates).",
            inputSchema={
                "type": "object",
                "properties": {
                    "farmer_id": {"type": "string", "description": "The farmer UUID string"}
                },
                "required": ["farmer_id"],
            },
        ),
        Tool(
            name="get_kcc_details",
            description="Lookup Kisan Credit Card (KCC) account, credit limit, outstanding balance, and renewal status.",
            inputSchema={
                "type": "object",
                "properties": {
                    "farmer_id": {"type": "string", "description": "The farmer UUID string"}
                },
                "required": ["farmer_id"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict):
    farmer_id = str(arguments.get("farmer_id", "")).strip()

    # Input guardrail: UUID validation
    if not is_valid_uuid(farmer_id):
        return [TextContent(type="text", text=json.dumps({"error": f"Invalid farmer_id UUID format: '{farmer_id}'"}))]

    try:
        conn = await asyncpg.connect(DATABASE_URL)
        try:
            if name == "get_farmer_profile":
                row = await conn.fetchrow(
                    "SELECT farmer_id, name, village, district, state, lat, lon, land_area_ha, "
                    "primary_crop, secondary_crop, soil_type, irrigation_type FROM farmers WHERE farmer_id=$1::uuid",
                    farmer_id,
                )
                if not row:
                    return [TextContent(type="text", text=json.dumps({"error": f"Farmer '{farmer_id}' not found"}))]

                data = dict(row)
                data["farmer_id"] = str(data["farmer_id"])
                data["lat"] = float(data["lat"])
                data["lon"] = float(data["lon"])
                data["land_area_ha"] = float(data["land_area_ha"])
                return [TextContent(type="text", text=json.dumps(data))]

            elif name == "get_kcc_details":
                row = await conn.fetchrow(
                    "SELECT kcc_id, account_number, bank_name, sanctioned_limit, outstanding, "
                    "interest_rate_pct, renewal_due_date, overdue_days, collateral_type "
                    "FROM kcc_accounts WHERE farmer_id=$1::uuid",
                    farmer_id,
                )
                if not row:
                    return [TextContent(type="text", text=json.dumps({"error": f"No KCC account found for farmer '{farmer_id}'"}))]

                data = dict(row)
                data["kcc_id"] = str(data["kcc_id"])
                data["sanctioned_limit"] = float(data["sanctioned_limit"])
                data["outstanding"] = float(data["outstanding"])
                data["interest_rate_pct"] = float(data["interest_rate_pct"])
                data["renewal_due_date"] = str(data["renewal_due_date"])
                data["overdue_days"] = int(data["overdue_days"])

                # Determine repayment score
                if data["overdue_days"] > 30:
                    data["repayment_score"] = "POOR"
                elif data["overdue_days"] > 0 or (data["sanctioned_limit"] > 0 and data["outstanding"] / data["sanctioned_limit"] > 0.85):
                    data["repayment_score"] = "FAIR"
                else:
                    data["repayment_score"] = "GOOD"

                return [TextContent(type="text", text=json.dumps(data))]

            else:
                return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: '{name}'"}))]
        finally:
            await conn.close()
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": f"Database query failed: {str(e)}"}))]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
