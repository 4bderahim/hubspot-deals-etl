import dlt
from typing import Dict, Any, Iterator, Optional, Callable
from datetime import datetime, timezone
from .hubspot_api_service import HubSpotAPIService, DEFAULT_DEAL_PROPERTIES
from loki_logger import get_logger

def _parse_float(v):
    try: return float(v) if v not in (None, "") else None
    except Exception: return None

def _transform_deal(raw: Dict[str, Any], scan_id: str, tenant_id: str, extracted_at: str) -> Dict[str, Any]:
    p = raw.get("properties") or {}
    return {
        "id": str(raw.get("id")), "dealname": p.get("dealname"), "amount": _parse_float(p.get("amount")),
        "dealstage": p.get("dealstage"), "pipeline": p.get("pipeline"), "closedate": p.get("closedate"),
        "dealtype": p.get("dealtype"), "description": p.get("description"), "hubspot_owner_id": p.get("hubspot_owner_id"),
        "createdate": p.get("createdate") or raw.get("createdAt"),
        "hs_lastmodifieddate": p.get("hs_lastmodifieddate") or raw.get("updatedAt"),
        "archived": bool(raw.get("archived", False)), "raw_properties": p,
        "_extracted_at": extracted_at, "_scan_id": scan_id, "_tenant_id": tenant_id,
    }

def create_data_source(job_config: Dict[str, Any], auth_config: Dict[str, Any], filters: Dict[str, Any], checkpoint_callback: Optional[Callable] = None, check_cancel_callback: Optional[Callable] = None, check_pause_callback: Optional[Callable] = None, resume_from: Optional[Dict[str, Any]] = None):
    logger = get_logger(__name__)
    api = HubSpotAPIService(base_url="https://api.hubapi.com", test_delay_seconds=0.5)
    token = auth_config.get("accessToken")
    org_id = job_config.get("organizationId")
    if not token or not org_id: raise ValueError("Missing accessToken or organizationId")
    job_id = filters.get("scan_id") or job_config.get("scanId", "unknown")
    props = filters.get("properties") or DEFAULT_DEAL_PROPERTIES
    archived = bool(filters.get("includeArchived", False))

    @dlt.resource(name="hubspot_deals", write_disposition="merge", primary_key="id")
    def hubspot_deals() -> Iterator[Dict[str, Any]]:
        after = resume_from.get("cursor") if resume_from else None
        page = resume_from.get("page_number", 0) if resume_from else 0
        total = resume_from.get("records_processed", 0) if resume_from else 0
        while page < 1000:
            if check_cancel_callback and check_cancel_callback(job_id):
                if checkpoint_callback: checkpoint_callback(job_id, {"phase": "cancelled", "records_processed": total, "cursor": after, "page_number": page, "batch_size": 100})
                break
            if check_pause_callback and check_pause_callback(job_id):
                if checkpoint_callback: checkpoint_callback(job_id, {"phase": "paused", "records_processed": total, "cursor": after, "page_number": page, "batch_size": 100})
                break
            data = api.get_deals(token, limit=100, after=after, properties=props, archived=archived)
            results = data.get("results", [])
            now = datetime.now(timezone.utc).isoformat()
            for r in results:
                total += 1
                yield _transform_deal(r, job_id, org_id, now)
            page += 1
            nxt = data.get("paging", {}).get("next", {}).get("after")
            if checkpoint_callback and (page % 2 == 0 or not nxt):
                checkpoint_callback(job_id, {"phase": "hubspot_deals", "records_processed": total, "cursor": nxt, "page_number": page, "batch_size": 100, "last_processed_id": results[-1]["id"] if results else None})
            if not nxt:
                logger.info("Extraction complete", extra={"job_id": job_id, "total_records": total})
                break
            after = nxt
    return hubspot_deals
