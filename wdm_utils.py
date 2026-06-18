import re
import statistics
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup


URLS = [
    "https://dir.indiamart.com/impcat/timber-wood.html",
    "https://dir.indiamart.com/impcat/teak-wood.html",
    "https://housing.com/news/teak-wood-price/",
    "https://www.tradeindia.com/manufacturers/timber-wood.html",
    "https://www.tradingeconomics.com/commodity/timber",
]

KEYWORDS = ("timber", "lumber", "wood", "price", "usd", "dollar", "board")
PRICE_KEYWORDS = (
    "timber",
    "lumber",
    "wood",
    "teak",
    "price",
    "trend",
    "cubic",
    "feet",
    "foot",
    "piece",
)
INR_MARKERS = ("\u20b9", "rs", "inr", "rupee")
USD_MARKERS = ("$", "usd", "dollar")
EXCLUDED_SNIPPET_TERMS = (
    "cubic centimeter",
    "moulding",
    "molding",
    "pest control",
    "service",
)


def _get_usd_to_inr_rate():
    try:
        response = requests.get("https://open.er-api.com/v6/latest/USD", timeout=8)
        response.raise_for_status()
        payload = response.json()
        rate = payload.get("rates", {}).get("INR")
        return float(rate) if rate else None
    except Exception:
        return None


def _to_float(raw):
    return float(raw.replace(",", "").strip())


def _is_reasonable_price(value, currency):
    if currency == "INR":
        return 200 <= value <= 25000
    return 1 <= value <= 250


def _has_marker(text, markers):
    lower = text.lower()
    return any(marker in lower or marker in text for marker in markers)


def _extract_price_observations(text):
    """Extract currency-adjacent values so dimensions/ratings do not become prices."""
    compact = " ".join(text.split())
    if not _has_marker(compact, INR_MARKERS + USD_MARKERS):
        return []

    observations = []
    number = r"(\d{1,4}(?:,\d{3})*(?:\.\d{1,2})?)"
    patterns = [
        ("INR", rf"(?:\u20b9|rs\.?|inr)\s*{number}\s*(?:-|to|–)\s*(?:\u20b9|rs\.?|inr)?\s*{number}"),
        ("INR", rf"{number}\s*(?:-|to|–)\s*{number}\s*(?:\u20b9|rs\.?|inr)"),
        ("INR", rf"(?:\u20b9|rs\.?|inr)\s*{number}"),
        ("INR", rf"{number}\s*(?:\u20b9|rs\.?|inr)"),
        ("USD", rf"(?:\$|usd)\s*{number}\s*(?:-|to|–)\s*(?:\$|usd)?\s*{number}"),
        ("USD", rf"{number}\s*(?:-|to|–)\s*{number}\s*(?:\$|usd)"),
        ("USD", rf"(?:\$|usd)\s*{number}"),
        ("USD", rf"{number}\s*(?:\$|usd)"),
    ]

    for currency, pattern in patterns:
        for match in re.finditer(pattern, compact, flags=re.IGNORECASE):
            values = [_to_float(group) for group in match.groups() if group]
            for value in values:
                if _is_reasonable_price(value, currency):
                    observations.append(
                        {
                            "value": value,
                            "currency": currency,
                            "snippet": compact[max(0, match.start() - 80) : match.end() + 80],
                        }
                    )

    unique = {}
    for row in observations:
        key = (row["currency"], round(row["value"], 2))
        unique[key] = row
    return list(unique.values())


def _extract_quotes(soup):
    quotes = []
    for tag in soup.find_all(["p", "li", "td", "th", "span", "div"]):
        text = " ".join(tag.get_text(" ", strip=True).split())
        lower = text.lower()
        if len(text) < 25:
            continue
        if any(k in lower for k in KEYWORDS) and _extract_price_observations(text):
            quotes.append(text[:220])
        if len(quotes) == 3:
            break
    return quotes


def _extract_source_observations(soup):
    observations = []
    for tag in soup.find_all(["p", "li", "td", "th", "span", "div"]):
        text = " ".join(tag.get_text(" ", strip=True).split())
        lower = text.lower()
        if len(text) < 8:
            continue
        if not _has_marker(text, INR_MARKERS + USD_MARKERS):
            continue
        if not any(keyword in lower for keyword in PRICE_KEYWORDS):
            continue
        observations.extend(_extract_price_observations(text))

    unique = {}
    for row in observations:
        key = (row["currency"], round(row["value"], 2), row["snippet"][:120])
        unique[key] = row
    return list(unique.values())


def _to_inr_values(observations, usd_to_inr):
    values = []
    seen = set()
    for observation in observations:
        snippet = observation.get("snippet", "").lower()
        if any(term in snippet for term in EXCLUDED_SNIPPET_TERMS):
            continue

        if observation["currency"] == "INR":
            value = observation["value"]
        elif usd_to_inr:
            value = observation["value"] * usd_to_inr
        else:
            continue

        if not 200 <= value <= 25000:
            continue

        key = round(value, 2)
        if key not in seen:
            values.append(value)
            seen.add(key)
    return values


def _trim_extremes(values):
    if len(values) < 8:
        return values

    sorted_values = sorted(values)
    trim_count = max(1, round(len(sorted_values) * 0.1))
    return sorted_values[trim_count:-trim_count] or sorted_values


def get_market_price():
    """Return structured, web-only wood market data from multiple URLs."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        )
    }

    usd_to_inr = _get_usd_to_inr_rate()
    extracted_rows = []
    failures = []

    for url in URLS:
        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            observations = _extract_source_observations(soup)
            values_inr = _to_inr_values(observations, usd_to_inr)
            if not values_inr:
                continue

            detected_currency = (
                "INR" if any(row["currency"] == "INR" for row in observations) else "USD"
            )
            representative = statistics.median(values_inr)
            extracted_rows.append(
                {
                    "source": url,
                    "detected_currency": detected_currency,
                    "price_inr": round(float(representative), 2),
                    "min_inr": round(min(values_inr), 2),
                    "max_inr": round(max(values_inr), 2),
                    "sample_count": len(values_inr),
                    "values_inr": [round(value, 2) for value in values_inr],
                    "quotes": _extract_quotes(soup),
                }
            )
        except Exception as exc:
            failures.append({"source": url, "error": str(exc)[:160]})

    if not extracted_rows:
        return {
            "status": "no_india_price_data",
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            "sources_attempted": len(URLS),
            "sources_succeeded": 0,
            "extracted_prices": [],
            "summary": {},
            "failures": failures,
        }

    raw_values = [
        value
        for row in extracted_rows
        for value in row.get("values_inr", [row["price_inr"]])
    ]
    values = _trim_extremes(raw_values)
    summary = {
        "min_inr": round(min(values), 2),
        "avg_inr": round(sum(values) / len(values), 2),
        "max_inr": round(max(values), 2),
        "median_inr": round(float(statistics.median(values)), 2),
        "unit": "INR (India-focused web-extracted value)",
        "usd_to_inr_rate": round(usd_to_inr, 4) if usd_to_inr else None,
        "sample_count": len(values),
        "raw_sample_count": len(raw_values),
    }

    return {
        "status": "ok",
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sources_attempted": len(URLS),
        "sources_succeeded": len(extracted_rows),
        "extracted_prices": extracted_rows,
        "summary": summary,
        "failures": failures,
    }
