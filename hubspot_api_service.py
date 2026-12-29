import time
import requests
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from loki_logger import get_logger, log_api_call


DEFAULT_DEAL_PROPERTIES = [
    "dealname",
    "amount",
    "dealstage",
    "pipeline",
    "closedate",
    "dealtype",
    "description",
    "createdate",
    "hs_lastmodifieddate",
    "hubspot_owner_id",
]


class HubSpotAPIService:
    """
    Service for interacting with HubSpot CRM v3 Deals API.
    Handles authentication, cursor pagination, rate limiting (150 req / 10s), and error handling.
    """

    def __init__(
        self,
        base_url: str = "https://api.hubapi.com",
        timeout: int = 30,
        test_delay_seconds: float = 0,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.test_delay_seconds = test_delay_seconds
        self.logger = get_logger(__name__)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "HubSpot-Deals-ETL-Service/1.0",
            }
        )

    def _get_headers(self, access_token: str) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def validate_token(self, access_token: str) -> bool:
        """Validate HubSpot Private App access token against CRM v3 Deals endpoint."""
        if not access_token or not isinstance(access_token, str):
            return False

        url = f"{self.base_url}/crm/v3/objects/deals"
        try:
            response = self.session.get(
                url,
                params={"limit": 1},
                headers=self._get_headers(access_token),
                timeout=self.timeout,
            )
            is_valid = response.status_code == 200
            if is_valid:
                self.logger.info("HubSpot token validation successful")
            else:
                self.logger.warning(
                    "HubSpot token validation failed",
                    extra={"status_code": response.status_code},
                )
            return is_valid
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Token validation request error: {e}")
            return False

    def get_deals(
        self,
        access_token: str,
        limit: int = 100,
        after: Optional[str] = None,
        properties: Optional[List[str]] = None,
        archived: bool = False,
        max_retries: int = 3,
    ) -> Dict[str, Any]:
        """
        Fetch paginated deals from HubSpot CRM v3 API (/crm/v3/objects/deals).
        Supports HubSpot rate limiting (150 requests / 10 seconds) with retry/backoff.
        """
        start_time = datetime.now(timezone.utc)

        if self.test_delay_seconds > 0:
            time.sleep(self.test_delay_seconds)

        url = f"{self.base_url}/crm/v3/objects/deals"
        props = properties if properties else DEFAULT_DEAL_PROPERTIES

        params: Dict[str, Any] = {
            "limit": min(max(1, limit), 100),
            "properties": ",".join(props),
            "archived": str(archived).lower(),
        }
        if after:
            params["after"] = after

        headers = self._get_headers(access_token)

        for attempt in range(1, max_retries + 1):
            try:
                response = self.session.get(
                    url, params=params, headers=headers, timeout=self.timeout
                )

                # Handle HubSpot 429 Too Many Requests (150 req / 10 sec limit)
                if response.status_code == 429:
                    retry_after = float(response.headers.get("Retry-After", 10))
                    self.logger.warning(
                        f"HubSpot rate limit hit (429). Sleeping {retry_after}s (attempt {attempt}/{max_retries})"
                    )
                    time.sleep(retry_after)
                    continue

                if response.status_code == 401:
                    raise PermissionError("Invalid or unauthorized HubSpot access token (401)")

                if response.status_code == 403:
                    raise PermissionError("Missing required HubSpot scope: crm.objects.deals.read (403)")

                response.raise_for_status()
                result = response.json()

                duration_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
                log_api_call(
                    self.logger,
                    "hubspot_get_deals",
                    method="GET",
                    status_code=response.status_code,
                    duration_ms=round(duration_ms, 2),
                )
                return result

            except (PermissionError, ValueError):
                raise
            except requests.exceptions.RequestException as e:
                status_code = getattr(getattr(e, "response", None), "status_code", 500)
                if attempt == max_retries:
                    self.logger.error(
                        f"HubSpot API request failed after {max_retries} attempts: {e}",
                        extra={"status_code": status_code},
                    )
                    raise
                backoff = attempt * 2
                self.logger.warning(f"Transient error ({e}); retrying in {backoff}s...")
                time.sleep(backoff)

        return {"results": []}

    # Backward-compatible alias for scaffold callers
    def get_data(
        self,
        access_token: str,
        limit: int = 100,
        after: Optional[str] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        return self.get_deals(
            access_token=access_token,
            limit=limit,
            after=after,
            properties=kwargs.get("properties"),
            archived=kwargs.get("archived", False),
        )