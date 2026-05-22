import httpx

from app.services.url_validation import has_http_scheme, is_local_or_private_url


class LiveUrlChecker:
    async def check(self, url: str) -> tuple[bool | None, dict[str, object]]:
        if not url.strip():
            return None, {"reason": "missing_live_url"}

        if not has_http_scheme(url):
            return False, {"reason": "invalid_live_url"}

        if is_local_or_private_url(url):
            return False, {"reason": "localhost_or_private_url"}

        try:
            async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
                response = await client.head(url)
                if response.status_code >= 400 or response.status_code == 405:
                    response = await client.get(url)
        except httpx.HTTPError as exc:
            return None, {"reason": "live_url_request_failed", "error": str(exc)}

        return response.status_code < 400, {
            "status_code": response.status_code,
            "final_url": str(response.url),
        }
