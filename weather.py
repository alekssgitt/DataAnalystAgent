import json
import ssl
from datetime import date, datetime
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import certifi

geocoding = "https://geocoding-api.open-meteo.com/v1/search"
forecast = "https://api.open-meteo.com/v1/forecast"
archive = "https://archive-api.open-meteo.com/v1/archive"
max_days = 31
measures = ("temp_max", "temp_min", "precipitation")


def fetch_weather(city: str, country: str, start_date: str, end_date: str) -> dict:
    problem = check_request(city, country, start_date, end_date)
    if problem:
        return {"error": problem}
    try:
        place = find_place(city.strip(), country.strip())
        if "error" in place:
            return place
        daily = download(place, start_date, end_date)
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        return {"error": f"The weather service could not be reached: {error}"}
    if "error" in daily:
        return daily
    rows = [{"label": "place", "value": f"{place['name']}, {place['country']}"}]
    for day, values in daily["days"]:
        for measure, value in zip(measures, values):
            rows.append({"label": f"{day} {measure}", "value": value})
    return {"rows": rows}


def check_request(city: str, country: str, start_date: str, end_date: str) -> str | None:
    if not city.strip() or not country.strip():
        return "Give both a city and a country."
    start, end = parse_date(start_date), parse_date(end_date)
    if start is None or end is None:
        return "Dates must look like 2024-01-07."
    if end < start:
        return "The end date is before the start date."
    if (end - start).days + 1 > max_days:
        return f"Ask for at most {max_days} days."
    if start < date.today() <= end:
        return "Ask for a range entirely in the past, or entirely from today onward."
    return None


def parse_date(value: str) -> date | None:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def find_place(city: str, country: str) -> dict:
    payload = get(geocoding, {"name": city, "count": 10, "language": "en", "format": "json"})
    matches = payload.get("results") or []
    wanted = country.casefold()
    chosen = [place for place in matches if wanted in {place.get("country", "").casefold(), place.get("country_code", "").casefold()}]
    if chosen:
        return chosen[0]
    if not matches:
        return {"error": f"No city named {city} was found."}
    found = ", ".join(sorted({place.get("country", "?") for place in matches}))
    return {"error": f"{city} was found in {found}. None of those is {country}."}


def download(place: dict, start_date: str, end_date: str) -> dict:
    start = parse_date(start_date)
    service = archive if start < date.today() else forecast
    payload = get(service, {
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "start_date": start_date,
        "end_date": end_date,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto",
    })
    daily = payload.get("daily") or {}
    days = daily.get("time") or []
    columns = [daily.get("temperature_2m_max"), daily.get("temperature_2m_min"), daily.get("precipitation_sum")]
    if not days or any(column is None or len(column) != len(days) for column in columns):
        return {"error": "The weather service returned an incomplete range."}
    cleaned = []
    for index, day in enumerate(days):
        cleaned.append((day, [round(float(column[index]), 1) if column[index] is not None else None for column in columns]))
    return {"days": cleaned}


def get(url: str, query: dict) -> dict:
    context = ssl.create_default_context(cafile=certifi.where())
    with urlopen(f"{url}?{urlencode(query)}", timeout=20, context=context) as response:
        return json.load(response)
