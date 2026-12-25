"""Climate and air quality for the FIRE city ranking, from Open-Meteo (free, no key).

    python scripts/fetch_fire_cities_env.py

Climate: ERA5 reanalysis via the Open-Meteo archive API, daily, 2016-2025 (ten
full years). Air: CAMS PM2.5 via the Open-Meteo air-quality API, hourly, 2025.
Writes data/fire_cities_env.json; the page generator reads it. Re-run once a
year; nothing here changes day to day.
"""
import json
import os
import statistics
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "fire_cities_env.json")
CITIES = json.load(open(os.path.join(ROOT, "content", "fire_cities.json"), encoding="utf-8"))["cities"]
UA = {"User-Agent": "ZXCapital research (static site build)"}


def get(url):
    for i in range(4):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read())
        except Exception:  # noqa: BLE001
            if i == 3:
                raise
            time.sleep(20 * (i + 1))


def climate(lat, lon):
    d = get("https://archive-api.open-meteo.com/v1/archive?latitude=%s&longitude=%s&start_date=2016-01-01&end_date=2025-12-31"
            "&daily=temperature_2m_max,temperature_2m_min,temperature_2m_mean,apparent_temperature_max,precipitation_sum,sunshine_duration,relative_humidity_2m_mean"
            "&timezone=auto" % (lat, lon))["daily"]
    t, n = d["time"], len(d["time"])
    yrs = n / 365.25
    mon = lambda m, k: statistics.mean(v for d_, v in zip(t, d[k]) if int(d_[5:7]) == m and v is not None)
    amax, prcp = d["apparent_temperature_max"], d["precipitation_sum"]
    # a "comfortable" day: feels-like high between 18 and 30 C and under 5 mm of rain
    comfy = sum(1 for a, p in zip(amax, prcp) if a is not None and 18 <= a <= 30 and (p or 0) < 5)
    return {
        "mean": round(statistics.mean(v for v in d["temperature_2m_mean"] if v is not None), 1),
        "jan_low": round(mon(1, "temperature_2m_min"), 1), "jul_high": round(mon(7, "temperature_2m_max"), 1),
        "aug_high": round(mon(8, "temperature_2m_max"), 1),
        "hot_days": round(sum(1 for v in d["temperature_2m_max"] if v is not None and v >= 32) / yrs),
        "frost_days": round(sum(1 for v in d["temperature_2m_min"] if v is not None and v < 0) / yrs),
        "rain_mm": round(sum(v or 0 for v in prcp) / yrs),
        "rain_days": round(sum(1 for v in prcp if (v or 0) >= 1) / yrs),
        "sun_h": round(sum(v or 0 for v in d["sunshine_duration"]) / 3600 / yrs),
        "humid": round(statistics.mean(v for v in d["relative_humidity_2m_mean"] if v is not None)),
        "comfy_days": round(comfy / yrs),
        "monthly_high": [round(mon(m, "temperature_2m_max"), 1) for m in range(1, 13)],
        "monthly_low": [round(mon(m, "temperature_2m_min"), 1) for m in range(1, 13)],
    }


def air(lat, lon):
    d = get("https://air-quality-api.open-meteo.com/v1/air-quality?latitude=%s&longitude=%s&start_date=2025-01-01&end_date=2025-12-31"
            "&hourly=pm2_5&timezone=auto" % (lat, lon))["hourly"]
    v = [x for x in d["pm2_5"] if x is not None]
    days = {}
    for t, x in zip(d["time"], d["pm2_5"]):
        if x is not None:
            days.setdefault(t[:10], []).append(x)
    dm = [statistics.mean(x) for x in days.values()]
    return {"pm25": round(statistics.mean(v), 1), "good_days": round(sum(1 for x in dm if x <= 15) / len(dm) * 100)}


def main():
    out = {"climate_years": "2016-2025", "air_year": "2025", "cities": {}}
    for c in CITIES:
        out["cities"][c["id"]] = {"climate": climate(c["lat"], c["lon"]), "air": air(c["lat"], c["lon"])}
        print(c["id"], out["cities"][c["id"]]["climate"]["mean"], out["cities"][c["id"]]["air"]["pm25"])
        time.sleep(2)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
