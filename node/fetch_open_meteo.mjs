#!/usr/bin/env node
// Zero-dependency Node.js 18+ CLI starter for the Weather Scraper (Open-Meteo) Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/fetch_open_meteo.mjs --location Berlin --location London --forecast-days 3
//   node node/fetch_open_meteo.mjs --location "Berlin,London" --csv weather.csv
//   node node/fetch_open_meteo.mjs --dry-run

import { writeFile } from "node:fs/promises";

const ACTOR_ID = "benthepythondev~open-meteo-weather-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/open-meteo-weather-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const MAX_LOCATIONS = 200;
const DEFAULT_LOCATIONS = ["Berlin", "London"];
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0015;
const DEFAULT_MEMORY_MB = 512;
const TEMPERATURE_UNITS = ["celsius", "fahrenheit"];
const WIND_SPEED_UNITS = ["kmh", "mph", "ms", "kn"];

export const CSV_COLUMNS = [
  "query", "location", "country", "region", "latitude", "longitude",
  "elevation", "timezone", "temperature_unit", "local_time", "temperature",
  "apparent_temperature", "humidity", "precipitation", "weather_code", "weather",
  "wind_speed", "wind_direction", "is_day", "days_returned", "forecast_max",
  "forecast_min", "wet_days", "uv_index_peak", "status", "message",
];

function numeric(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return null;
  return value;
}

function cleanLocations(values = []) {
  const out = [];
  for (const raw of values ?? []) {
    const text = String(raw ?? "").trim();
    if (!text) continue;
    if (text.length > 200) throw new Error("each location must be at most 200 characters");
    if (!out.includes(text)) out.push(text);
  }
  if (out.length > MAX_LOCATIONS) throw new Error(`at most ${MAX_LOCATIONS} locations are accepted`);
  return out;
}

export function buildInput({
  locations = [],
  forecastDays = 7,
  temperatureUnit = "celsius",
  windSpeedUnit = "kmh",
} = {}) {
  let clean = cleanLocations(locations);
  if (clean.length === 0) clean = [...DEFAULT_LOCATIONS];
  const temp = String(temperatureUnit ?? "").trim().toLowerCase();
  if (!TEMPERATURE_UNITS.includes(temp)) throw new Error("temperature unit must be celsius or fahrenheit");
  const wind = String(windSpeedUnit ?? "").trim().toLowerCase();
  if (!WIND_SPEED_UNITS.includes(wind)) throw new Error("wind speed unit must be kmh, mph, ms or kn");
  let days = Math.trunc(Number(forecastDays));
  if (!Number.isFinite(days)) days = 7;
  return {
    locations: clean,
    forecastDays: Math.max(1, Math.min(16, days)),
    temperatureUnit: temp,
    windSpeedUnit: wind,
  };
}

export function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const locations = Math.max(0, actorInput.locations?.length ?? 0);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Math.round((startEvents * START_EVENT_USD + locations * RESULT_EVENT_USD) * 1e6) / 1e6;
}

export function buildRunUrl({ maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null && maxChargeUsd !== undefined) {
    params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  }
  if (timeoutSecs !== null && timeoutSecs !== undefined) {
    params.set("timeout", String(Math.trunc(timeoutSecs)));
  }
  if (memoryMb !== null && memoryMb !== undefined) {
    params.set("memory", String(Math.trunc(memoryMb)));
  }
  const query = params.toString();
  return `${API_BASE}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

export function tempRange(day) {
  const high = numeric(day?.temp_max);
  const low = numeric(day?.temp_min);
  if (high === null || low === null) return null;
  return Math.round((high - low) * 100) / 100;
}

export function forecastStats(daily = []) {
  const highs = daily.map((day) => numeric(day?.temp_max)).filter((v) => v !== null);
  const lows = daily.map((day) => numeric(day?.temp_min)).filter((v) => v !== null);
  const rains = daily.map((day) => numeric(day?.precipitation_sum));
  const uvs = daily.map((day) => numeric(day?.uv_index_max)).filter((v) => v !== null);
  return {
    days_returned: daily.length,
    forecast_max: highs.length ? Math.max(...highs) : null,
    forecast_min: lows.length ? Math.min(...lows) : null,
    wet_days: rains.filter((value) => value !== null && value > 0).length,
    uv_index_peak: uvs.length ? Math.max(...uvs) : null,
  };
}

export function normalizeRow(row) {
  const daily = Array.isArray(row.daily) ? row.daily : [];
  return {
    ...row,
    daily: daily.map((day) => (day && typeof day === "object" ? { ...day, temp_range: tempRange(day) } : day)),
    ...forecastStats(daily),
  };
}

export function flattenRow(row) {
  const normal = normalizeRow(row);
  const current = normal.current && typeof normal.current === "object" ? normal.current : {};
  const source = {
    query: normal.query,
    location: normal.location,
    country: normal.country,
    region: normal.region,
    latitude: normal.latitude,
    longitude: normal.longitude,
    elevation: normal.elevation,
    timezone: normal.timezone,
    temperature_unit: normal.temperature_unit,
    local_time: current.time,
    temperature: current.temperature,
    apparent_temperature: current.apparent_temperature,
    humidity: current.humidity,
    precipitation: current.precipitation,
    weather_code: current.weather_code,
    weather: current.weather,
    wind_speed: current.wind_speed,
    wind_direction: current.wind_direction,
    is_day: current.is_day,
    days_returned: normal.days_returned,
    forecast_max: normal.forecast_max,
    forecast_min: normal.forecast_min,
    wet_days: normal.wet_days,
    uv_index_peak: normal.uv_index_peak,
    status: normal.status,
    message: normal.message,
  };
  const flat = {};
  for (const column of CSV_COLUMNS) flat[column] = source[column] ?? null;
  return flat;
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function toCsv(rows) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    const flat = flattenRow(row);
    lines.push(CSV_COLUMNS.map((column) => csvCell(flat[column])).join(","));
  }
  return `${lines.join("\n")}\n`;
}

export async function fetchRows(actorInput, token, { maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const url = buildRunUrl({ maxChargeUsd, timeoutSecs, memoryMb });
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      "User-Agent": "starter-open-meteo-weather-scraper/1.0",
    },
    body: JSON.stringify(actorInput),
  });
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 500);
    throw new Error(`Apify API returned HTTP ${response.status}: ${detail}`);
  }
  const payload = await response.json();
  if (!Array.isArray(payload)) throw new Error(`Unexpected response from the Apify API: ${JSON.stringify(payload).slice(0, 500)}`);
  return payload;
}

function summarize(rows) {
  if (rows.length === 0) return "0 weather records returned";
  const statuses = [...new Set(rows.map((r) => r.status).filter(Boolean))].sort();
  if (statuses.length > 0) return `${rows.length} row(s) returned with status: ${statuses.join(", ")}`;
  const locations = new Set(rows.map((r) => r.query ?? r.location ?? "").filter(Boolean));
  return `${rows.length} weather record(s) across ${locations.size} location(s)`;
}

function parseArgs(argv) {
  const args = {
    location: [], forecastDays: 7, temperatureUnit: "celsius", windSpeedUnit: "kmh",
    maxCharge: null, timeout: null, memory: DEFAULT_MEMORY_MB, token: null,
    output: null, csv: null, dryRun: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`Missing value for ${flag}`);
      i += 1;
      return argv[i];
    };
    switch (flag) {
      case "--location": args.location.push(next()); break;
      case "--forecast-days": args.forecastDays = Number(next()); break;
      case "--temperature-unit": args.temperatureUnit = next(); break;
      case "--wind-speed-unit": args.windSpeedUnit = next(); break;
      case "--max-charge": args.maxCharge = Number(next()); break;
      case "--timeout": args.timeout = Number(next()); break;
      case "--memory": args.memory = Number(next()); break;
      case "--token": args.token = next(); break;
      case "--output": args.output = next(); break;
      case "--csv": args.csv = next(); break;
      case "--dry-run": args.dryRun = true; break;
      case "--help":
      case "-h": args.help = true; break;
      default: throw new Error(`Unknown option: ${flag}`);
    }
  }
  return args;
}

function split(values) {
  const out = [];
  for (const value of values ?? []) {
    for (const part of String(value).split(",")) {
      const trimmed = part.trim();
      if (trimmed) out.push(trimmed);
    }
  }
  return out;
}

const HELP = `Fetch current weather and daily forecasts with the Weather Scraper (Open-Meteo) Apify Actor.

Options:
  --location <name>         City name or lat,lon pair (repeatable or comma separated; default Berlin,London)
  --forecast-days <n>       Forecast days, 1-16 (default 7)
  --temperature-unit <unit> celsius or fahrenheit (default celsius)
  --wind-speed-unit <unit>  kmh, mph, ms or kn (default kmh)
  --max-charge <usd>        Apify maxTotalChargeUsd cap; defaults to the computed worst case
  --timeout <secs>          Apify run timeout
  --memory <mb>             Apify memory in MB (default 512)
  --token <token>           Apify token (default APIFY_TOKEN environment variable)
  --output <file>           Write full JSON rows to a file
  --csv <file>              Write a flat CSV to a file
  --dry-run                 Print the request without calling Apify

Actor page: ${PRODUCT_URL}
`;

export async function main(argv = process.argv.slice(2)) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  if (args.help) {
    console.log(HELP);
    return 0;
  }
  if (!Number.isFinite(args.memory) || args.memory < 128) {
    console.error("Input error: --memory must be at least 128");
    return 2;
  }
  let payload;
  try {
    payload = buildInput({
      locations: split(args.location),
      forecastDays: args.forecastDays,
      temperatureUnit: args.temperatureUnit,
      windSpeedUnit: args.windSpeedUnit,
    });
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!Number.isFinite(cap) || cap <= 0) {
    console.error("Input error: --max-charge must be greater than 0");
    return 2;
  }
  const url = buildRunUrl({ maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory });
  if (args.dryRun) {
    console.log(JSON.stringify({
      url,
      input: payload,
      max_total_charge_usd: cap,
      estimated_max_charge_usd: computedCap,
    }, null, 2));
    return 0;
  }
  const token = args.token ?? process.env.APIFY_TOKEN ?? "";
  if (!token) {
    console.error(`Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`);
    return 2;
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, {
      maxChargeUsd: cap,
      timeoutSecs: args.timeout,
      memoryMb: args.memory,
    });
  } catch (error) {
    console.error(error.message);
    return 1;
  }
  const normalized = rows.map(normalizeRow);
  if (args.output) {
    await writeFile(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csv) {
    await writeFile(args.csv, toCsv(normalized), "utf8");
  }
  if (args.output || args.csv) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csv) console.error(`CSV: ${args.csv}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
  return 0;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().then((code) => process.exit(code));
}
