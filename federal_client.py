"""Pure-stdlib US Federal Contracts (USASpending.gov) & Grants (Grants.gov) client."""
from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from typing import Any

USASPENDING_URL = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
GRANTS_GOV_URL = "https://api.grants.gov/v1/api/search2"
USER_AGENT = "USFederalIntelMCP/1.0 (+https://apify.com/dmkwon)"


def _post_json(url: str, payload: dict[str, Any], timeout: int = 25) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fmt_usd(amount: Any) -> str:
    try:
        val = float(amount)
    except (TypeError, ValueError):
        return "N/A"
    abs_v = abs(val)
    if abs_v >= 1e9:
        return f"${val / 1e9:,.2f}B"
    if abs_v >= 1e6:
        return f"${val / 1e6:,.2f}M"
    if abs_v >= 1e3:
        return f"${val / 1e3:,.1f}K"
    return f"${val:,.0f}"


def search_grants(
    keyword: str = "",
    opp_statuses: str = "posted",
    agency_code: str = "",
    limit: int = 25,
    include_markdown: bool = True,
) -> list[dict[str, Any]]:
    payload: dict[str, Any] = {
        "rows": max(1, min(100, int(limit))),
        "oppStatuses": (opp_statuses or "posted").strip(),
    }
    if keyword.strip():
        payload["keyword"] = keyword.strip()
    if agency_code.strip():
        payload["agencies"] = agency_code.strip().upper()

    try:
        raw = _post_json(GRANTS_GOV_URL, payload)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return []
        raise

    hits = ((raw.get("data") or {}).get("oppHits")) or []
    results: list[dict[str, Any]] = []
    for row in hits[:limit]:
        opp_id = str(row.get("id") or "")
        opp_num = str(row.get("number") or "")
        title = str(row.get("title") or "").strip()
        ag_code = str(row.get("agencyCode") or "")
        agency = str(row.get("agency") or ag_code)
        status = str(row.get("oppStatus") or "")
        open_d = str(row.get("openDate") or "")
        close_d = str(row.get("closeDate") or "")
        src_url = f"https://www.grants.gov/search-results-detail/{opp_id}" if opp_id else "https://www.grants.gov/"
        rec: dict[str, Any] = {
            "record_type": "federal_grant",
            "title_or_recipient": title,
            "opportunity_id": opp_id,
            "opportunity_number": opp_num,
            "title": title,
            "agency_code": ag_code,
            "agency": agency,
            "status": status,
            "amount_or_status": status.upper() if status else "POSTED",
            "open_date": open_d,
            "close_date": close_d,
            "date_info": f"Closes {close_d}" if close_d else (f"Opened {open_d}" if open_d else ""),
            "doc_type": str(row.get("docType") or ""),
            "cfda_list": row.get("cfdaList") or [],
            "source_url": src_url,
        }
        if include_markdown:
            rec["markdown_summary"] = (
                f"**[GRANT] {title}** (`{opp_num or opp_id}`) — {agency} | "
                f"Status: {status} | Open: {open_d or 'N/A'} | Close: {close_d or 'N/A'} — {src_url}"
            )
        results.append(rec)
    return results


def search_contracts(
    keyword: str = "",
    recipient: str = "",
    min_award_amount: float = 0.0,
    start_date: str = "",
    end_date: str = "",
    limit: int = 25,
    include_markdown: bool = True,
) -> list[dict[str, Any]]:
    filters: dict[str, Any] = {
        "award_type_codes": ["A", "B", "C", "D"],
    }
    if keyword.strip():
        filters["keywords"] = [keyword.strip()]
    if recipient.strip():
        filters["recipient_search_text"] = [recipient.strip()]
    if min_award_amount and float(min_award_amount) > 0:
        filters["award_amounts"] = [{"lower_bound": float(min_award_amount)}]
    if start_date.strip() and end_date.strip():
        filters["time_period"] = [{"start_date": start_date.strip(), "end_date": end_date.strip()}]

    payload: dict[str, Any] = {
        "fields": [
            "Award ID",
            "Recipient Name",
            "Award Amount",
            "Awarding Agency",
            "Awarding Sub Agency",
            "Start Date",
            "End Date",
            "Description",
            "NAICS Code",
            "generated_internal_id",
        ],
        "filters": filters,
        "limit": max(1, min(100, int(limit))),
        "page": 1,
        "sort": "Award Amount",
        "order": "desc",
    }

    try:
        raw = _post_json(USASPENDING_URL, payload)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return []
        raise

    rows = raw.get("results") or []
    results: list[dict[str, Any]] = []
    for row in rows[:limit]:
        award_id = str(row.get("Award ID") or "")
        recipient_name = str(row.get("Recipient Name") or "").strip()
        amount = row.get("Award Amount")
        amount_str = _fmt_usd(amount)
        agency = str(row.get("Awarding Agency") or "")
        sub_agency = str(row.get("Awarding Sub Agency") or "")
        sd = str(row.get("Start Date") or "")
        ed = str(row.get("End Date") or "")
        desc = (str(row.get("Description") or "")).strip()[:450]
        naics = str(row.get("NAICS Code") or "")
        gen_id = str(row.get("generated_internal_id") or "")
        src_url = f"https://www.usaspending.gov/award/{gen_id}" if gen_id else "https://www.usaspending.gov/"
        rec: dict[str, Any] = {
            "record_type": "federal_contract",
            "title_or_recipient": recipient_name,
            "award_id": award_id,
            "recipient_name": recipient_name,
            "award_amount_usd": float(amount) if isinstance(amount, (int, float)) else 0.0,
            "amount_or_status": amount_str,
            "awarding_agency": agency,
            "agency": agency,
            "awarding_sub_agency": sub_agency,
            "start_date": sd,
            "end_date": ed,
            "date_info": f"{sd} -> {ed}" if sd or ed else "",
            "naics_code": naics,
            "description": desc,
            "source_url": src_url,
        }
        if include_markdown:
            rec["markdown_summary"] = (
                f"**[CONTRACT {amount_str}] {recipient_name}** (`{award_id}`) — "
                f"{agency}{f' / {sub_agency}' if sub_agency else ''} | NAICS {naics or 'N/A'} | "
                f"{sd} to {ed}: {desc[:200]} — {src_url}"
            )
        results.append(rec)
    return results


def _cli() -> int:
    ap = argparse.ArgumentParser(description="Live CLI test for US Federal Contracts & Grants MCP.")
    ap.add_argument("--mode", choices=["grants", "contracts", "both"], default="both")
    ap.add_argument("--keyword", default="artificial intelligence")
    ap.add_argument("--limit", type=int, default=3)
    args = ap.parse_args()

    out: dict[str, Any] = {}
    if args.mode in ("grants", "both"):
        grants = search_grants(keyword=args.keyword, limit=args.limit)
        out["grants_count"] = len(grants)
        out["grants_sample"] = grants[:2]
    if args.mode in ("contracts", "both"):
        contracts = search_contracts(keyword=args.keyword, limit=args.limit)
        out["contracts_count"] = len(contracts)
        out["contracts_sample"] = contracts[:2]
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
