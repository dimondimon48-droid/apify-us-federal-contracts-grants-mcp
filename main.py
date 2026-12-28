"""Apify Store Actor entrypoint for US Federal Contracts & Grants Intel (PPE)."""
from __future__ import annotations

import asyncio

from apify import Actor

from federal_client import search_contracts, search_grants


async def _safe_charge(event_name: str, count: int = 1) -> None:
    if count <= 0:
        return
    try:
        await Actor.charge(event_name=event_name, count=count)
    except Exception as exc:  # pragma: no cover - local env compatibility
        Actor.log.debug(f"Skipping charge({event_name}, {count}): {exc}")


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        mode = str(inp.get("mode", "both")).strip().lower()
        keyword = str(inp.get("keyword", "artificial intelligence")).strip()
        limit = max(1, min(100, int(inp.get("limit", 25))))
        include_md = bool(inp.get("includeMarkdownSummary", True))

        # Optional filters
        opp_statuses = str(inp.get("oppStatuses", "posted")).strip()
        agency_code = str(inp.get("agencyCode", "")).strip()
        recipient = str(inp.get("recipient", "")).strip()
        min_award = float(inp.get("minAwardAmount", 0) or 0)
        start_date = str(inp.get("startDate", "")).strip()
        end_date = str(inp.get("endDate", "")).strip()

        await _safe_charge("actor-start", 1)

        grants: list[dict] = []
        contracts: list[dict] = []

        if mode in ("grants", "both"):
            Actor.log.info(f"Querying Grants.gov for keyword={keyword!r}, status={opp_statuses!r}, limit={limit}")
            grants = search_grants(
                keyword=keyword,
                opp_statuses=opp_statuses,
                agency_code=agency_code,
                limit=limit,
                include_markdown=include_md,
            )
            if grants:
                await Actor.push_data(grants)
                await _safe_charge("grant-record", len(grants))

        if mode in ("contracts", "both"):
            Actor.log.info(f"Querying USASpending.gov for keyword={keyword!r}, recipient={recipient!r}, limit={limit}")
            contracts = search_contracts(
                keyword=keyword,
                recipient=recipient,
                min_award_amount=min_award,
                start_date=start_date,
                end_date=end_date,
                limit=limit,
                include_markdown=include_md,
            )
            if contracts:
                await Actor.push_data(contracts)
                await _safe_charge("contract-record", len(contracts))

        Actor.log.info(f"Done: pushed {len(grants)} grant(s) and {len(contracts)} contract award(s).")


if __name__ == "__main__":
    asyncio.run(main())
