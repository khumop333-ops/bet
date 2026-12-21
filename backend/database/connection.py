"""
EdgeFootball AI — Supabase connection.

Uses the PostgREST HTTP interface directly (standard library only — no
extra dependency). Credentials come from GitHub Secrets / environment:

    SUPABASE_URL           https://<project>.supabase.co
    SUPABASE_SERVICE_KEY   service-role key (server side only)
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional


class DatabaseConfigError(RuntimeError):
    pass


class SupabaseClient:
    """Minimal PostgREST client for the EdgeFootball schema."""

    def __init__(self, url: str, key: str, timeout: int = 30):
        if not url.startswith("http"):
            raise DatabaseConfigError("SUPABASE_URL must be an http(s) URL.")
        if not key:
            raise DatabaseConfigError("Supabase key is empty.")
        self.url = url.rstrip("/")
        self.key = key
        self.timeout = timeout

    # ------------------------------------------------------------------ #

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, str]] = None,
        body: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Any:
        query = f"?{urllib.parse.urlencode(params)}" if params else ""
        request = urllib.request.Request(
            f"{self.url}{path}{query}",
            method=method,
            headers={
                "apikey": self.key,
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                **(headers or {}),
            },
            data=json.dumps(body).encode("utf-8") if body is not None else None,
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise RuntimeError(f"Supabase {method} {path} -> HTTP {exc.code}: {detail}") from None
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Supabase connection failed: {exc.reason}") from None

    # ------------------------------------------------------------------ #

    def select(
        self,
        table: str,
        columns: str = "*",
        filters: Optional[Dict[str, Any]] = None,
        order: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, str] = {"select": columns}
        for key, value in (filters or {}).items():
            if isinstance(value, (list, tuple)):
                params[key] = f"in.({','.join(str(v) for v in value)})"
            else:
                params[key] = f"eq.{value}"
        if order:
            params["order"] = order
        if limit is not None:
            params["limit"] = str(limit)
        return self._request("GET", f"/rest/v1/{table}", params=params) or []

    def insert(self, table: str, rows: List[Dict[str, Any]], upsert: bool = False) -> Any:
        headers = {"Prefer": "resolution=merge-duplicates" if upsert else "return=representation"}
        return self._request("POST", f"/rest/v1/{table}", body=rows, headers=headers)

    def update(self, table: str, match: Dict[str, Any], values: Dict[str, Any]) -> Any:
        params = {k: f"eq.{v}" for k, v in match.items()}
        return self._request("PATCH", f"/rest/v1/{table}", params=params, body=values)

    def rpc(self, function: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        return self._request("POST", f"/rest/v1/rpc/{function}", body=payload or {})

    def health(self) -> Dict[str, Any]:
        """Cheap connectivity check against the rest endpoint."""
        rows = self.select("app_settings", limit=1)
        return {"ok": True, "settings_sample": len(rows)}


def get_client() -> SupabaseClient:
    """Build a client from the environment (raises with guidance if unset)."""
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_SERVICE_KEY", "").strip() or os.getenv("SUPABASE_KEY", "").strip()
    if not url or not key:
        raise DatabaseConfigError(
            "Set SUPABASE_URL and SUPABASE_SERVICE_KEY in GitHub Secrets "
            "(Settings -> Secrets and variables -> Actions)."
        )
    return SupabaseClient(url, key)
