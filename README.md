# Weather Scraper Starter: Python and Node.js CLI for Open-Meteo Forecasts

Run the [Weather Scraper (Open-Meteo) Apify Actor](https://apify.com/benthepythondev/open-meteo-weather-scraper) from a terminal with zero third-party dependencies. Pass city names or `lat,lon` pairs and get one structured row per location: current conditions plus a daily forecast with temperature, feels-like, humidity, precipitation, wind, UV index, sunrise, sunset and a readable weather description. Python 3.9+ and Node.js 18+ clients share the same flags.

The Actor geocodes each city through the public Open-Meteo API, normalizes the WMO weather codes and returns clean JSON. This starter handles the Apify API request, input validation, worst-case spending cap, dry-run preview, JSON output and flat CSV export. You need a free Apify API token. No Open-Meteo key, login or browser is required.

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch a three-day forecast for Berlin and London with Python:

```bash
python3 python/fetch_open_meteo.py --location Berlin --location London --forecast-days 3
```

4. Or run the same query with Node.js 18+:

```bash
node node/fetch_open_meteo.mjs --location Berlin --location London --forecast-days 3
```

Both commands print a JSON array of weather rows. Add `--csv weather.csv` for a spreadsheet file, or `--output weather.json` to save the rows.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~open-meteo-weather-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00305&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"locations":["Berlin","London"],"forecastDays":3,"temperatureUnit":"celsius","windSpeedUnit":"kmh"}'
```

## What is included

| File | Purpose |
| --- | --- |
| `python/fetch_open_meteo.py` | Zero-dependency Python CLI for `run-sync-get-dataset-items`, with JSON and CSV output |
| `node/fetch_open_meteo.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags |
| `examples/sample-input.json` | Ready input for Berlin and London with a three-day forecast |
| `examples/sample-output.json` | Two real rows from public actor run `QUCtKtuIaFRiZYvBc` on November 30, 2026 (dataset `QTsOOKgtmMtDhoSXq`) |
| `tests/test_starter.py` | Unit tests for input mapping, derived fields, CSV output and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, competitor table and verification notes |
| `schema/input-schema.json` | Input schema copied from the actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the actor package |
| `schema/output-schema.json` | Output schema copied from the actor package |
| `schema/actor-snapshot.json` | Live actor identity and per-plan pricing snapshot |
| `skills/open-meteo-weather-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Location | `--location Berlin` | `--location Berlin` | City name such as `Berlin` or a `lat,lon` pair such as `52.52,13.41`. Comma separated or repeated, maximum 200. Default: `Berlin,London`. |
| Forecast days | `--forecast-days 3` | `--forecast-days 3` | Number of forecast days, 1 to 16 (default: 7) |
| Temperature unit | `--temperature-unit fahrenheit` | `--temperature-unit fahrenheit` | `celsius` or `fahrenheit` (default: `celsius`) |
| Wind speed unit | `--wind-speed-unit mph` | `--wind-speed-unit mph` | `kmh`, `mph`, `ms` or `kn` (default: `kmh`) |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from locations and memory |
| Timeout | `--timeout 120` | `--timeout 120` | Apify run timeout in seconds |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB (default: 512, keeps `apify-actor-start` at one event) |
| JSON file | `--output weather.json` | `--output weather.json` | Write full rows to a file |
| CSV file | `--csv weather.csv` | `--csv weather.csv` | Write the flat weather table |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify |

Examples:

```bash
# Five cities in Fahrenheit, saved as CSV
python3 python/fetch_open_meteo.py \
  --location Berlin,London,New York,Tokyo,Sydney \
  --forecast-days 7 --temperature-unit fahrenheit --csv world-weather.csv

# Coordinates for a non-city location
node node/fetch_open_meteo.mjs --location "52.52,13.41" --forecast-days 5 --output berlin.json

# Inspect the request and spending cap before running
python3 python/fetch_open_meteo.py --location Berlin --dry-run
```

### How location lookup works

The Actor accepts a city name and geocodes it to the first Open-Meteo match, or you can pass coordinates directly as `lat,lon`. An unknown city is skipped and logged; if no location can be geocoded, the run returns one row with `status: "no_results"`.

## Output and derived fields

The starter keeps every Actor field and adds summary fields that make forecasts easier to compare and load into a warehouse:

| Field | Meaning |
| --- | --- |
| `days_returned` | Number of daily forecast entries returned |
| `forecast_max` | Highest `temp_max` across the daily forecast, or `null` |
| `forecast_min` | Lowest `temp_min` across the daily forecast, or `null` |
| `wet_days` | Count of daily entries where `precipitation_sum > 0` |
| `uv_index_peak` | Highest `uv_index_max` across the daily forecast, or `null` |
| `daily[].temp_range` | `temp_max - temp_min` rounded to two decimals, or `null` |

Each row also keeps the Actor's `current` block (`time`, `temperature`, `apparent_temperature`, `humidity`, `precipitation`, `weather_code`, `weather`, `wind_speed`, `wind_direction`, `is_day`) and `daily` entries (`date`, `weather_code`, `weather`, `temp_max`, `temp_min`, `apparent_max`, `precipitation_sum`, `precipitation_probability_max`, `wind_speed_max`, `uv_index_max`, `sunrise`, `sunset`).

The CSV column order is: `query, location, country, region, latitude, longitude, elevation, timezone, temperature_unit, local_time, temperature, apparent_temperature, humidity, precipitation, weather_code, weather, wind_speed, wind_direction, is_day, days_returned, forecast_max, forecast_min, wet_days, uv_index_peak, status, message`. The CSV has one row per location.

## Real output

This row came from public actor run `QUCtKtuIaFRiZYvBc` on November 30, 2026 with dataset `QTsOOKgtmMtDhoSXq`, for Berlin with a three-day forecast. The starter adds the summary fields and per-day `temp_range`:

```json
{
  "location": "Berlin",
  "country": "Germany",
  "region": "State of Berlin",
  "latitude": 52.528915,
  "longitude": 13.423877,
  "elevation": 46,
  "timezone": "Europe/Berlin",
  "temperature_unit": "°C",
  "current": {
    "time": "2026-11-30T13:00",
    "temperature": 1.1,
    "apparent_temperature": -2.5,
    "humidity": 76,
    "precipitation": 0,
    "weather_code": 1,
    "weather": "Mainly clear",
    "wind_speed": 7.2,
    "wind_direction": 174,
    "is_day": true
  },
  "daily": [
    {
      "date": "2026-11-30",
      "weather_code": 3,
      "weather": "Overcast",
      "temp_max": 1.8,
      "temp_min": -1.5,
      "apparent_max": -1.5,
      "precipitation_sum": 0,
      "precipitation_probability_max": 0,
      "wind_speed_max": 12.7,
      "uv_index_max": 1.15,
      "sunrise": "2026-11-30T07:52",
      "sunset": "2026-11-30T15:56",
      "temp_range": 3.3
    }
  ],
  "query": "Berlin",
  "days_returned": 3,
  "forecast_max": 4.7,
  "forecast_min": -1.5,
  "wet_days": 1,
  "uv_index_peak": 1.15
}
```

For Berlin the three-day forecast peaks at 4.7 °C, drops to -1.5 °C and has one wet day (0.6 mm on December 2). Full rows for Berlin and London are in `examples/sample-output.json`.

## Pricing and limits

- Apify lists this Actor from $1.20 per 1,000 results (Gold). The live pay-per-event grid on December 16, 2026 is: Free $0.0015 per result ($1.50 per 1,000), Bronze $0.00135 ($1.35), Silver $0.001275 ($1.275), Gold $0.0012 ($1.20), Platinum $0.001125 ($1.125), Diamond $0.00105 ($1.05).
- The Actor Start event adds $0.00005 on the Free plan, $0.000045 on Bronze, $0.0000425 on Silver, $0.00004 on Gold, $0.0000375 on Platinum and $0.000035 on Diamond. The starter sends `memory=512` so the start event is charged once.
- Pass `--max-charge` to set Apify `maxTotalChargeUsd`. Without it, the starter computes the Free-plan worst case: start event plus location count times $0.0015.
- `forecastDays` accepts 1 to 16. The number of forecast days does not change the number of result rows, so each location costs one result event regardless of the forecast length.
- Results are a snapshot from the moment the run calls Open-Meteo. Schedule the Actor in Apify for fresh forecasts.

## Data source terms

The Actor reads the public [Open-Meteo](https://open-meteo.com/) API. Open-Meteo's terms state that the free API is for non-commercial use, with limits of 10,000 calls per day, 5,000 per hour and 600 per minute, and that commercial use needs a paid subscription. Review the [Open-Meteo terms](https://open-meteo.com/en/terms) and [pricing](https://open-meteo.com/en/pricing) before using the output in a commercial product.

## FAQ

**How do I get weather forecast data with Python?**

Export a free Apify API token as `APIFY_TOKEN`, then run `python3 python/fetch_open_meteo.py --location Berlin --forecast-days 3`. The script calls the Weather Scraper (Open-Meteo) Actor through the Apify API and prints one JSON row per location with current conditions and a daily forecast. No Open-Meteo login or browser is needed.

**Is there a free Open-Meteo API?**

Open-Meteo publishes a keyless API for non-commercial use with daily limits. This starter calls the Apify Actor so you get a managed run, a spending cap, storage and export formats without writing your own HTTP client. For commercial production use, check Open-Meteo's paid commercial licence.

**How much does a run cost?**

On the Free Apify plan each location costs $0.0015 ($1.50 per 1,000 results) plus a $0.00005 run start. Higher Apify plans pay from $0.00105 per location ($1.05 per 1,000) and the Store page lists from $1.20 per 1,000. Use `--max-charge` to cap a run and `--dry-run` to inspect the request before spending anything.

**Can I pass coordinates instead of a city name?**

Yes. Pass a `lat,lon` pair such as `--location "52.52,13.41"` and the Actor skips geocoding. You can mix city names and coordinate pairs in one run.

**How many days of forecast can I get?**

Between 1 and 16 days per run with `--forecast-days`. The default is 7.

**Can I switch to Fahrenheit or mph?**

Yes. Use `--temperature-unit fahrenheit` and `--wind-speed-unit mph`. Supported wind units are `kmh`, `mph`, `ms` and `kn`.

**What happens with an unknown city?**

The Actor logs the miss and skips it. If no location can be geocoded, the run returns one row with `status: "no_results"` so you can tell an empty result from a failed run.

**Can I run it on a schedule or from a workflow?**

Yes. Schedule the Actor in Apify, call the documented Apify API endpoint from your own service, or wrap the Python and Node.js scripts in cron, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors.

**Is scraping Open-Meteo legal?**

The Actor extracts publicly available weather data through the Open-Meteo API. You are responsible for following Open-Meteo's terms, applicable laws and attribution requirements when you store or republish the output. This project is independent and is not affiliated with or endorsed by Open-Meteo.

## Related links

- [Weather Scraper (Open-Meteo) on Apify Store](https://apify.com/benthepythondev/open-meteo-weather-scraper)
- [Actor API documentation page](https://apify.com/benthepythondev/open-meteo-weather-scraper.md)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Open-Meteo forecast API documentation](https://open-meteo.com/en/docs)
- [Open-Meteo terms of use](https://open-meteo.com/en/terms)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
node node/fetch_open_meteo.mjs --dry-run
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
