import json

from wdm_utils import get_market_price


print("=" * 60)
print("TESTING WEB SCRAPER - FIRST CALL")
print("=" * 60)

d1 = get_market_price()
print(f"Status: {d1.get('status')}")
print(f"Sources succeeded: {d1.get('sources_succeeded')} / {d1.get('sources_attempted')}")
print("\nSummary:")
print(json.dumps(d1.get("summary", {}), indent=2))

print("\nPrice per source:")
for idx, row in enumerate(d1.get("extracted_prices", []), 1):
    print(f"\n  [{idx}] {row.get('source')}")
    print(f"      Representative price (INR): {row.get('price_inr')}")
    print(f"      Source range (INR): {row.get('min_inr')} - {row.get('max_inr')}")
    print(f"      Currency detected: {row.get('detected_currency')}")
    print(f"      Sample count: {row.get('sample_count')}")
    print("      Key quotes:")
    for quote in row.get("quotes", [])[:2]:
        print(f"        - {quote[:80]}...")

print("\nFailures:")
for failure in d1.get("failures", []):
    print(f"  ERROR {failure.get('source')}: {failure.get('error')}")

print("\n" + "=" * 60)
print("ANALYSIS:")
print("=" * 60)
if d1.get("sources_succeeded", 0) == 0:
    print("WARNING: No sources returned data. Scraping may be blocked or URLs may be down.")
else:
    summary = d1.get("summary", {})
    print(f"OK: {d1.get('sources_succeeded')} sources returned data")
    print(
        "Computed INR summary: "
        f"min={summary.get('min_inr')}, "
        f"avg={summary.get('avg_inr')}, "
        f"median={summary.get('median_inr')}"
    )
