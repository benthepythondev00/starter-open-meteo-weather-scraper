---
name: open-meteo-weather-scraper-starter
description: Fetch current weather and a 1 to 16 day forecast for any city or lat,lon pair with the Weather Scraper (Open-Meteo) Apify Actor. Returns one structured row per location with temperature, feels-like, humidity, precipitation, wind, UV index, sunrise and sunset. Use for travel forecasts, logistics planning, multi-city weather feeds and weather data exports.
---

# Weather Scraper Starter (Open-Meteo)

## What this skill does

This skill runs the public [Weather Scraper (Open-Meteo) Apify Actor](https://apify.com/benthepythondev/open-meteo-weather-scraper) and returns one structured row per location. Each row carries a `current` block with temperature, feels-like, humidity, precipitation, weather code and text, wind speed and direction, plus a `daily` array with high and low temperature, precipitation sum and probability, wind, UV index, sunrise and sunset. City names are geocoded automatically, or pass `lat,lon` coordinates. No Open-Meteo key, login or browser is needed.

Use it when a task asks for weather forecasts, multi-city weather feeds, travel or event planning data, logistics risk checks or a CSV of daily temperatures. Do not use it for historical weather, air quality, marine forecasts or weather alerts it does not return.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/fetch_open_meteo.py --location Berlin --location London --forecast-days 3 --csv weather.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~open-meteo-weather-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00305&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"locations":["Berlin","London"],"forecastDays":3,"temperatureUnit":"celsius","windSpeedUnit":"kmh"}'
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `locations` | array of strings | City names such as `Berlin`, or `lat,lon` pairs such as `52.52,13.41`; starter accepts up to 200 and defaults to `["Berlin","London"]` |
| `forecastDays` | integer | 1 to 16 days; Actor default 7 |
| `temperatureUnit` | string | `celsius` or `fahrenheit` |
| `windSpeedUnit` | string | `kmh`, `mph`, `ms` or `kn` |

## Output fields

| Field | Meaning |
| --- | --- |
| `location`, `country`, `region`, `timezone` | Geocoded place metadata |
| `latitude`, `longitude`, `elevation` | Coordinates and elevation |
| `current` | Current time, temperature, apparent temperature, humidity, precipitation, weather code and text, wind speed and direction, day flag |
| `daily` | One entry per forecast day with weather, temp_max, temp_min, apparent_max, precipitation_sum, precipitation_probability_max, wind_speed_max, uv_index_max, sunrise, sunset, temp_range |
| `days_returned`, `forecast_max`, `forecast_min`, `wet_days`, `uv_index_peak` | Starter summary fields across the daily forecast |
| `query` | Original location string you passed |

An unknown city is skipped. If no location can be geocoded, the run returns one row with `status: "no_results"` and `message`.

## Cost rule

The Free Apify plan charges $0.0015 per location ($1.50 per 1,000 results) plus a $0.00005 Actor Start event. Higher plans pay from $0.00105 per location. Keep the location list small for exploration, pass `maxTotalChargeUsd`, and inspect the request with `--dry-run` before spending. Use `memory=512` so the start event is charged once.

## Files

- `python/fetch_open_meteo.py` and `node/fetch_open_meteo.mjs`: zero-dependency CLIs with `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and output from a public run
- `docs/starter-research.md`: live pricing, competitor notes and Open-Meteo terms
- `llms.txt`: compact repository map
