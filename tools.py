import requests

TIMEOUT = 10  # seconds - don't let a slow website freeze the program


def get_weather(city: str) -> dict:
    """Return current drone-relevant weather for a US city."""

    # 1. Turn the city name into coordinates
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1, "countryCode": "US"},
        timeout=TIMEOUT,
    ).json()

    if not geo.get("results"):
        return {"error": f"Could not find a city named '{city}'"}

    place = geo["results"][0]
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
    return {
        "location": f"{place['name']}, {place.get('admin1', '')}",
        "temperature_f": now["temperature_2m"],
        "wind_mph": now["wind_speed_10m"],
        "gusts_mph": now["wind_gusts_10m"],
        "precipitation_in": now["precipitation"],
        "cloud_cover_pct": now["cloud_cover"],
    }


# This part only runs when you run this file directly - handy for testing
if __name__ == "__main__":
    print(get_weather("Jackson"))
    print(get_weather("Starkville"))
    print(get_weather("Notarealcityxyz"))