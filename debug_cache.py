from wdm_utils import get_market_price
import json
import time

print("=" * 70)
print("TEST 1: First scrape call")
print("=" * 70)
d1 = get_market_price()
print(f"Sources: {d1.get('sources_succeeded')}")
print(f"Summary: {json.dumps(d1.get('summary'), indent=2)}")
prices1 = [r['price_inr'] for r in d1.get('extracted_prices', [])]
print(f"Price values extracted: {prices1}\n")

time.sleep(2)

print("=" * 70)
print("TEST 2: Second scrape call (2 seconds later)")
print("=" * 70)
d2 = get_market_price()
print(f"Sources: {d2.get('sources_succeeded')}")
print(f"Summary: {json.dumps(d2.get('summary'), indent=2)}")
prices2 = [r['price_inr'] for r in d2.get('extracted_prices', [])]
print(f"Price values extracted: {prices2}\n")

print("=" * 70)
print("COMPARISON")
print("=" * 70)
print(f"Call 1 prices: {prices1}")
print(f"Call 2 prices: {prices2}")
print(f"Are they identical? {prices1 == prices2}")
print(f"\nCall 1 summary: {d1.get('summary')}")
print(f"Call 2 summary: {d2.get('summary')}")
print(f"Are summaries identical? {d1.get('summary') == d2.get('summary')}")

# Check if it's a median calculation issue
if prices1:
    import statistics
    print(f"\nManual calculation for Call 1:")
    print(f"  min: {min(prices1)}")
    print(f"  median: {statistics.median(prices1)}")
    print(f"  avg: {sum(prices1) / len(prices1)}")
    print(f"  max: {max(prices1)}")
