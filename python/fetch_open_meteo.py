#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Weather Scraper (Open-Meteo) Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_open_meteo.py --location Berlin --location London --forecast-days 3
    python3 python/fetch_open_meteo.py --location "Berlin,London" --csv weather.csv
    python3 python/fetch_open_meteo.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~open-meteo-weather-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/open-meteo-weather-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
MAX_LOCATIONS = 200
DEFAULT_LOCATIONS = ["Berlin", "London"]
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0015
DEFAULT_MEMORY_MB = 512
TEMPERATURE_UNITS = ("celsius", "fahrenheit")
WIND_SPEED_UNITS = ("kmh", "mph", "ms", "kn")

CSV_COLUMNS = [
    "query",
    "location",
    "country",
    "region",
    "latitude",
    "longitude",
    "elevation",
    "timezone",
    "temperature_unit",
    "local_time",
    "temperature",
    "apparent_temperature",
    "humidity",
    "precipitation",
    "weather_code",
    "weather",
    "wind_speed",
    "wind_direction",
    "is_day",
    "days_returned",
    "forecast_max",
    "forecast_min",
    "wet_days",
    "uv_index_peak",
    "status",
    "message",
]


def _number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _clean_locations(values: Optional[List[str]]) -> List[str]:
    out: List[str] = []
    for raw in values or []:
        text = str(raw or "").strip()
        if not text:
            continue
        if len(text) > 200:
            raise ValueError("each location must be at most 200 characters")
        if text not in out:
            out.append(text)
    if len(out) > MAX_LOCATIONS:
        raise ValueError(f"at most {MAX_LOCATIONS} locations are accepted")
    return out


def build_input(
    locations: Optional[List[str]] = None,
    forecast_days: int = 7,
    temperature_unit: str = "celsius",
    wind_speed_unit: str = "kmh",
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    clean = _clean_locations(locations) or list(DEFAULT_LOCATIONS)
    temp = str(temperature_unit or "").strip().lower()
    if temp not in TEMPERATURE_UNITS:
        raise ValueError("temperature unit must be celsius or fahrenheit")
    wind = str(wind_speed_unit or "").strip().lower()
    if wind not in WIND_SPEED_UNITS:
        raise ValueError("wind speed unit must be kmh, mph, ms or kn")
    try:
        days = int(forecast_days)
    except (TypeError, ValueError):
        days = 7
    return {
        "locations": clean,
        "forecastDays": max(1, min(16, days)),
        "temperatureUnit": temp,
        "windSpeedUnit": wind,
    }


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: one start event plus one result per location."""
    locations = max(0, len(actor_input.get("locations", [])))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + locations * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def temp_range(day: Dict[str, Any]) -> Optional[float]:
    """Daily high minus daily low, when both values are numeric."""
    high = _number(day.get("temp_max"))
    low = _number(day.get("temp_min"))
    if high is None or low is None:
        return None
    return round(high - low, 2)


def forecast_stats(daily: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Summarise the daily forecast array into comparison-friendly fields."""
    highs = [v for v in (_number(day.get("temp_max")) for day in daily) if v is not None]
    lows = [v for v in (_number(day.get("temp_min")) for day in daily) if v is not None]
    rains = [_number(day.get("precipitation_sum")) for day in daily]
    uvs = [v for v in (_number(day.get("uv_index_max")) for day in daily) if v is not None]
    return {
        "days_returned": len(daily),
        "forecast_max": max(highs) if highs else None,
        "forecast_min": min(lows) if lows else None,
        "wet_days": sum(1 for value in rains if value is not None and value > 0),
        "uv_index_peak": max(uvs) if uvs else None,
    }


def normalize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Keep every Actor field and add forecast summary fields."""
    out = dict(row)
    daily = row.get("daily") if isinstance(row.get("daily"), list) else []
    out["daily"] = [dict(day, temp_range=temp_range(day)) if isinstance(day, dict) else day for day in daily]
    out.update(forecast_stats(daily))
    return out


def flatten_row(row: Dict[str, Any]) -> Dict[str, Any]:
    normal = normalize_row(row)
    current = normal.get("current") if isinstance(normal.get("current"), dict) else {}
    flat: Dict[str, Any] = {
        "query": normal.get("query"),
        "location": normal.get("location"),
        "country": normal.get("country"),
        "region": normal.get("region"),
        "latitude": normal.get("latitude"),
        "longitude": normal.get("longitude"),
        "elevation": normal.get("elevation"),
        "timezone": normal.get("timezone"),
        "temperature_unit": normal.get("temperature_unit"),
        "local_time": current.get("time"),
        "temperature": current.get("temperature"),
        "apparent_temperature": current.get("apparent_temperature"),
        "humidity": current.get("humidity"),
        "precipitation": current.get("precipitation"),
        "weather_code": current.get("weather_code"),
        "weather": current.get("weather"),
        "wind_speed": current.get("wind_speed"),
        "wind_direction": current.get("wind_direction"),
        "is_day": current.get("is_day"),
        "days_returned": normal.get("days_returned"),
        "forecast_max": normal.get("forecast_max"),
        "forecast_min": normal.get("forecast_min"),
        "wet_days": normal.get("wet_days"),
        "uv_index_peak": normal.get("uv_index_peak"),
        "status": normal.get("status"),
        "message": normal.get("message"),
    }
    return {column: flat.get(column) for column in CSV_COLUMNS}


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(flatten_row(row))


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-open-meteo-weather-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=600) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 weather records returned"
    statuses = sorted({str(row.get("status")) for row in rows if row.get("status")})
    if statuses:
        return f"{len(rows)} row(s) returned with status: {', '.join(statuses)}"
    locations = len({str(row.get("query") or row.get("location") or "") for row in rows})
    return f"{len(rows)} weather record(s) across {locations} location(s)"


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch current weather and daily forecasts with the Weather Scraper (Open-Meteo) Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--location",
        action="append",
        help="City name (e.g. Berlin) or lat,lon pair; comma separated or repeated (default: Berlin,London)",
    )
    parser.add_argument("--forecast-days", type=int, default=7, help="Forecast days, 1-16 (default 7)")
    parser.add_argument(
        "--temperature-unit",
        default="celsius",
        choices=TEMPERATURE_UNITS,
        help="Temperature unit (default celsius)",
    )
    parser.add_argument(
        "--wind-speed-unit",
        default="kmh",
        choices=WIND_SPEED_UNITS,
        help="Wind speed unit (default kmh)",
    )
    parser.add_argument("--max-charge", type=float, default=None, help="Apify maxTotalChargeUsd cap; defaults to the computed worst case")
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument("--memory", type=int, default=DEFAULT_MEMORY_MB, help="Apify run memory in MB (default 512)")
    parser.add_argument("--token", default=None, help="Apify token (default: APIFY_TOKEN environment variable)")
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument("--dry-run", action="store_true", help="Print the request without calling Apify")
    return parser.parse_args(argv)


def _split(values: Optional[List[str]]) -> List[str]:
    out: List[str] = []
    for value in values or []:
        for part in str(value).split(","):
            part = part.strip()
            if part:
                out.append(part)
    return out


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < 128:
        print("Input error: --memory must be at least 128", file=sys.stderr)
        return 2
    try:
        payload = build_input(
            locations=_split(args.location),
            forecast_days=args.forecast_days,
            temperature_unit=args.temperature_unit,
            wind_speed_unit=args.wind_speed_unit,
        )
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(json.dumps({
            "url": url,
            "input": payload,
            "max_total_charge_usd": cap,
            "estimated_max_charge_usd": computed_cap,
        }, indent=2))
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.", file=sys.stderr)
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = [normalize_row(row) for row in rows]
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
