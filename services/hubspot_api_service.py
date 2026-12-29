import time, requests
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from loki_logger import get_logger, log_api_call

DEFAULT_DEAL_PROPERTIES = ["dealname","amount","dealstage","pipeline","closedate","dealtype","description","createdate","hs_lastmodifieddate","hubspot_owner_id"]

class HubSpotAPIService:
    def __init__(self, base_url: str = "https://api.hubapi.com", timeout: int = 30, test_delay_seconds: float = 0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.test_delay_seconds = test_delay_seconds
        self.logger = get_logger(__name__)
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json", "Accept": "application/json"})

    def _get_headers(self, token: str) -> Dict[str, str]:
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "Accept": "application/json"}

    def validate_token(self, access_token: str) -> bool:
        if not access_token: return False
        try:
            r = self.session.get(f"{self.base_url}/crm/v3/objects/deals", params={"limit": 1}, headers=self._get_headers(access_token), timeout=self.timeout)
            return r.status_code == 200
        except Exception:
            return False

    def get_deals(self, access_token: str, limit: int = 100, after: Optional[str] = None, properties: Optional[List[str]] = None, archived: bool = False, max_retries: int = 3) -> Dict[str, Any]:
        start_time = datetime.now(timezone.utc)
        if self.test_delay_seconds > 0: time.sleep(self.test_delay_seconds)
        url = f"{self.base_url}/crm/v3/objects/deals"
        params = {"limit": min(max(1, limit), 100), "properties": ",".join(properties or DEFAULT_DEAL_PROPERTIES), "archived": str(archived).lower()}
        if after: params["after"] = after
        for attempt in range(1, max_retries + 1):
            try:
                r = self.session.get(url, params=params, headers=self._get_headers(access_token), timeout=self.timeout)
                if r.status_code == 429:
                    time.sleep(float(r.headers.get("Retry-After", 10)))
                    continue
                if r.status_code in (401, 403):
                    raise PermissionError(f"HubSpot auth error ({r.status_code})")
                r.raise_for_status()
                res = r.json()
                log_api_call(self.logger, "hubspot_get_deals", method="GET", status_code=r.status_code, duration_ms=round((datetime.now(timezone.utc)-start_time).total_seconds()*1000, 2))
                return res
            except PermissionError:
                raise
            except requests.exceptions.RequestException:
                if attempt == max_retries: raise
                time.sleep(attempt * 2)
        return {"results": []}

    def get_data(self, access_token: str, limit: int = 100, after: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        return self.get_deals(access_token, limit, after, kwargs.get("properties"), kwargs.get("archived", False))
