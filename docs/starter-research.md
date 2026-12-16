# Open-Meteo Weather Scraper starter: research and verification notes

Checked on 2026-12-16 against the live Apify Store API, the actor build and a public actor run.

## Product facts

- Actor: `benthepythondev/open-meteo-weather-scraper` (id `Sq0qgJoJ8R3a1EHdy`), page https://apify.com/benthepythondev/open-meteo-weather-scraper
- Live title: "Weather Scraper (Open-Meteo)"
- Build checked: `Eyl1Iz5dtnpUVTzHw` (build 1.0.5, status SUCCEEDED)
- Public run used for sample rows: `QUCtKtuIaFRiZYvBc` on 2026-11-30, dataset `QTsOOKgtmMtDhoSXq`, status SUCCEEDED, build 1.0.5
- Input schema: `locations` (array of city names or `lat,lon` pairs), `forecastDays` (integer 1 to 16, default 7), `temperatureUnit` (`celsius` or `fahrenheit`), `windSpeedUnit` (`kmh`, `mph`, `ms` or `kn`)
- Output: one row per geocoded location with location metadata, a `current` object and a `daily` array. Unknown cities are skipped; if nothing is geocoded the actor returns one `status: "no_results"` row.
- Actor stats on 2026-12-16: 176 total runs, 4 total users, 29 runs in the last 30 days with 0 failures.

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0015 | $0.00135 | $0.001275 | $0.0012 | $0.001125 | $0.00105 |

The Free plan price is $1.50 per 1,000 results. The Gold plan price is $1.20 per 1,000 results. The start event is charged once per GB of memory, minimum one event; the starter pins `memory=512`.

## Competitor store listings (Apify Store API, 2026-12-16)

| Actor | Developer | Price per result | Users (30 days) | Total users | Rating | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| https://apify.com/epctex/weather-scraper | epctex | $0.0006 ($0.60/1k) on Free | 4 | 380 | 5.0 from 7 reviews, no written review text | Weather.com source; oldest listing in the group (2020) |
| https://apify.com/cloud9_ai/open-meteo-scraper | cloud9_ai | $0.0015 ($1.50/1k) on Free | 10 | 65 | No ratings yet | Open-Meteo forecast and historical data; 1 aborted run in 30 days |
| https://apify.com/accelerationengg/weather-forecast | Acceleration | Pay per platform usage (free actor) | 3 | 199 | 5.0 from 13 reviews, one text review "work is appreciated" | Daily city forecast |
| https://apify.com/automation-lab/open-meteo-scraper | Automation Lab | $0.00115 ($1.15/1k) on Free, Gold $0.0006 | 2 | 11 | 5.0 from 1 review, no written review text | Open-Meteo daily and hourly; start event $0.001 |
| https://apify.com/filip_cicvarek/weather-data-scraper | Filip Cicvarek | $0.0005 ($0.50/1k) on Free | 1 | 81 | 5.0 from 1 review, no written review text | Weather.com source; 0 of 3 runs succeeded in the last 30 days |
| https://apify.com/benthepythondev/open-meteo-weather-scraper | benthepythondev | $0.0015 ($1.50/1k) on Free | 0 | 4 | No ratings yet | Current actor for this starter |

The Store API does not expose a reviews endpoint and the Apify review page loads review text from a separate API that returned no written review text for these weather actors. Ratings are star-only for the weather listings checked, so this research does not quote weather actor review text.

## Voice of the customer and market context

- APIHiver tested six keyless weather APIs on 2026-10-21 and reported: "Open-Meteo's free API is for non-commercial use. Its terms count sites or apps with ads or subscriptions as commercial." Source: https://apihiver.com/blog/free-weather-api-no-api-key
- Open-Meteo's own terms state the Free API allows fewer than 10,000 calls per day, 5,000 per hour and 600 per minute, and is non-commercial only. Commercial use needs a paid subscription. Sources: https://open-meteo.com/en/terms and https://open-meteo.com/en/pricing
- TrustRadius reviewer insights for Apify report pricing predictability as a recurring concern, with "unpredictable credit-based pricing model" and "costs escalate significantly at scale" as listed cons. Source: https://www.trustradius.com/products/apify/reviews
- Software Advice reviewers on Apify ask for a pre-run cost estimate: "Also wish there was a way to estimate how much a run will cost before you actually run it, because I've had a couple surprise bills when I was still tweaking the settings." Source: https://www.softwareadvice.com/data-extraction/apify-profile/reviews/

## Why a starter for this actor

- The actor has no runnable public starter repository, while free Open-Meteo wrappers and weather scrapers are a crowded Apify category with no written customer reviews.
- Developers searching for a weather API or Open-Meteo scraper want a copy-paste run with a spending cap before they commit to an Apify plan. The starter answers that with a zero-dependency Python and Node.js CLI, `--dry-run`, worst-case `maxTotalChargeUsd`, JSON output and a flat CSV export.
- The starter is MIT-licensed, links only Apify-native docs and the official Open-Meteo pages, and includes a `SKILL.md` so coding agents can discover and run it.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `days_returned` | Length of the actor's `daily` array |
| `forecast_max` | Highest `temp_max` across the daily forecast, or null |
| `forecast_min` | Lowest `temp_min` across the daily forecast, or null |
| `wet_days` | Count of daily entries where `precipitation_sum > 0` |
| `uv_index_peak` | Highest `uv_index_max` across the daily forecast, or null |
| `daily[].temp_range` | `temp_max - temp_min` rounded to 2 decimals, or null |

The CLI also computes a worst-case Free-plan `maxTotalChargeUsd` cap from the location count, sets `memory=512` so the start event is one event, and supports JSON and flat CSV output.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/fetch_open_meteo.py --dry-run
node node/fetch_open_meteo.mjs --dry-run
```

## Sources

- https://apify.com/benthepythondev/open-meteo-weather-scraper
- https://api.apify.com/v2/acts/Sq0qgJoJ8R3a1EHdy
- https://apify.com/epctex/weather-scraper
- https://apify.com/cloud9_ai/open-meteo-scraper
- https://apify.com/accelerationengg/weather-forecast
- https://apify.com/automation-lab/open-meteo-scraper
- https://apify.com/filip_cicvarek/weather-data-scraper
- https://apihiver.com/blog/free-weather-api-no-api-key
- https://open-meteo.com/en/terms
- https://open-meteo.com/en/pricing
- https://www.trustradius.com/products/apify/reviews
- https://www.softwareadvice.com/data-extraction/apify-profile/reviews/
