from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from statistics import mean
from time import perf_counter
from urllib.request import Request, urlopen

BASE = "https://minajin-megazone.github.io/Megazone-Galaxy-M365Copilot/"
TARGETS = {
    "entry": BASE,
    "main": BASE + "galaxy.html",
    "outlook": BASE + "ClickThrough_All/CopilotOutlook_Demo_v1.html",
    "cowork": BASE + "ClickThrough_All/CopilotCowork_Office_Demo_v1.html",
    "code": BASE + "ClickThrough_All/CopilotCode_GIS_Demo_v1.html",
    "scout": BASE + "ClickThrough_All/Scout_Trip_Demo_v1.html",
}
CLIENTS = 100


def request(url: str, request_id: int) -> tuple[int, float, int]:
    target = f"{url}?loadtest={request_id}"
    started = perf_counter()
    req = Request(target, headers={"User-Agent": "Megazone-LoadTest/1.0", "Cache-Control": "no-cache"})
    with urlopen(req, timeout=30) as response:
        payload = response.read()
        return response.status, perf_counter() - started, len(payload)


def run_batch(name: str, url: str, clients: int = CLIENTS) -> dict:
    started = perf_counter()
    times = []
    statuses = []
    bytes_read = 0
    errors = []
    with ThreadPoolExecutor(max_workers=clients) as pool:
        futures = [pool.submit(request, url, index) for index in range(clients)]
        for future in as_completed(futures):
            try:
                status, elapsed, size = future.result()
                statuses.append(status)
                times.append(elapsed)
                bytes_read += size
            except Exception as exc:
                errors.append(type(exc).__name__ + ":" + str(exc))
    total = perf_counter() - started
    sorted_times = sorted(times)
    percentile_95 = sorted_times[min(len(sorted_times) - 1, int(len(sorted_times) * 0.95) - 1)] if sorted_times else 0
    return {
        "target": name,
        "clients": clients,
        "success": sum(status == 200 for status in statuses),
        "failures": len(errors) + sum(status != 200 for status in statuses),
        "mean_seconds": round(mean(times), 3) if times else 0,
        "p95_seconds": round(percentile_95, 3),
        "total_seconds": round(total, 3),
        "throughput_mbps": round(bytes_read * 8 / total / 1_000_000, 2) if total else 0,
        "total_mb": round(bytes_read / 1_048_576, 2),
        "errors": errors[:5],
    }


results = [run_batch(name, url) for name, url in TARGETS.items()]
for result in results:
    print(result)
assert all(result["success"] == 100 and result["failures"] == 0 for result in results)
