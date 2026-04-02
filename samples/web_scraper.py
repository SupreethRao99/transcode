import asyncio
import json
import urllib.error
import urllib.request
from typing import Any


async def fetch_json(url: str) -> dict[str, Any]:
    """Fetch JSON from a URL asynchronously using urllib in a thread pool."""
    loop = asyncio.get_event_loop()

    def _fetch() -> dict[str, Any]:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "transcode-demo/1.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                body = response.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as e:
            return {"error": f"HTTP {e.code}: {e.reason}", "url": url}
        except urllib.error.URLError as e:
            return {"error": f"URL error: {e.reason}", "url": url}

    return await loop.run_in_executor(None, _fetch)


async def fetch_many(urls: list[str]) -> list[dict[str, Any]]:
    """Fetch multiple URLs concurrently."""
    tasks = [fetch_json(url) for url in urls]
    return await asyncio.gather(*tasks)


def main() -> None:
    urls = [
        "https://httpbin.org/json",
        "https://httpbin.org/get",
        "https://httpbin.org/status/404",
    ]
    print("Fetching URLs concurrently...")
    results = asyncio.run(fetch_many(urls))
    for url, result in zip(urls, results):
        status = "error" if "error" in result else "ok"
        print(f"  [{status}] {url}")
        if status == "ok":
            keys = list(result.keys())[:3]
            print(f"         keys: {keys}")
        else:
            print(f"         {result['error']}")


if __name__ == "__main__":
    main()
