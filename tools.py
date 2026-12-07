import requests



TIMEOUT = 10  # seconds - don't let a slow website freeze the program
# Safety limits live in CODE, not just the prompt
LIMITS = {"wind_mph": 20, "gusts_mph": 25, "precipitation_in": 0}


def check_limits(wx: dict) -> list[str]:
    """Return rule violations. Empty list = weather is OK to fly."""
    problems = []
    if wx["wind_mph"] > LIMITS["wind_mph"]:
        problems.append(f"Wind {wx['wind_mph']} mph is over {LIMITS['wind_mph']} mph")
    if wx["gusts_mph"] > LIMITS["gusts_mph"]:
        problems.append(f"Gusts {wx['gusts_mph']} mph are over {LIMITS['gusts_mph']} mph")
    if wx["precipitation_in"] > LIMITS["precipitation_in"]:
        problems.append(f"Precipitation detected ({wx['precipitation_in']} in)")
    return problems










def get_weather(city: str, state: str = "") -> dict:
    """Return current drone-relevant weather for a US city."""

    # 1. Turn the city name into coordinates (get several matches, not just 1)
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 10, "countryCode": "US"},
        timeout=TIMEOUT,
    ).json()

    matches = geo.get("results", [])
    if state:
        matches = [p for p in matches if p.get("admin1", "").lower() == state.lower()]

    if not matches:
        where = f"{city}, {state}" if state else city
        return {"error": f"Could not find '{where}'. Use the full state name, e.g. 'Mississippi'."}

    # Same city name in more than one state? Don't guess.
    states = sorted({p.get("admin1", "") for p in matches})
    if len(states) > 1:
        return {"error": f"'{city}' exists in several states: {', '.join(states)}. Ask the pilot which one."}

    place = matches[0]
    lat, lon = place["latitude"], place["longitude"]








    # 2. Get current weather at those coordinates
    weather = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,wind_speed_10m,wind_gusts_10m,precipitation,cloud_cover",
            "wind_speed_unit": "mph",
            "temperature_unit": "fahrenheit",
            "precipitation_unit": "inch",
        },
        timeout=TIMEOUT,
    ).json()

    now = weather["current"]
    result = {
        "location": f"{place['name']}, {place.get('admin1', '')}",
        "temperature_f": now["temperature_2m"],
        "wind_mph": now["wind_speed_10m"],
        "gusts_mph": now["wind_gusts_10m"],
        "precipitation_in": now["precipitation"],
        "cloud_cover_pct": now["cloud_cover"],
    }
    result["violations"] = check_limits(result)
    result["weather_ok"] = not result["violations"]
    return result







   #This part only runs when you run this file directly - handy for testing
if __name__ == "__main__":
    print(get_weather("Jackson", "Mississippi"))  # works
    print(get_weather("Jackson"))                 # ambiguous, error
    print(get_weather("Jackson", "MS"))           # abbreviation, error