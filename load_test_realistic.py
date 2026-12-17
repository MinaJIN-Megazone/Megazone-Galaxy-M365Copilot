from concurrent.futures import ThreadPoolExecutor, as_completed
from statistics import mean
from time import perf_counter, sleep
from urllib.request import Request, urlopen

BASE = "https://minajin-megazone.github.io/Megazone-Galaxy-M365Copilot/"
TARGETS = {
    "main": BASE + "galaxy.html",
    "outlook": BASE + "ClickThrough_All/CopilotOutlook_Demo_v1.html",
    "cowork": BASE + "ClickThrough_All/CopilotCowork_Office_Demo_v1.html",
    "code": BASE + "ClickThrough_All/CopilotCode_GIS_Demo_v1.html",
    "scout": BASE + "ClickThrough_All/Scout_Trip_Demo_v1.html",
}


def request(url: str) -> tuple[int, float, int]:
    started = perf_counter()
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 Megazone-EventTest/2.0"})
    with urlopen(req, timeout=45) as response:
        payload = response.read()
        return response.status, perf_counter() - started, len(payload)


def run(name: str, url: str) -> dict:
    total_started = perf_counter()
    rows = []
    errors = []
    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = []
        for batch in range(5):
            futures.extend(pool.submit(request, url) for _ in range(20))
            sleep(2)
        for future in as_completed(futures):
            try:
                rows.append(future.result())
            except Exception as exc:
                errors.append(type(exc).__name__ + ":" + str(exc))
    times = sorted(row[1] for row in rows)
    total = perf_counter() - total_started
    return {
        "target": name,
        "visitors": 100,
        "max_parallel": 20,
        "spread_seconds": 10,
        "success": sum(row[0] == 200 for row in rows),
        "failures": len(errors),
        "mean_seconds": round(mean(times), 3) if times else 0,
        "p95_seconds": round(times[int(len(times) * 0.95) - 1], 3) if times else 0,
        "total_seconds": round(total, 3),
        "errors": errors[:3],
    }

results = [run(name, url) for name, url in TARGETS.items()]
for result in results:
    print(result)
assert all(result["success"] == 100 and result["failures"] == 0 for result in results)
