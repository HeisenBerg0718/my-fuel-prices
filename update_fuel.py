import json, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# Top city overrides: key -> (cardekho-slug, petrol_fb, diesel_fb, cng_fb, lpg)
CITIES = {
    "dhule|maharashtra": ("dhule", 112.19, 98.84, 93.65, 962.0),
    "jalgaon|maharashtra": ("jalgaon", 112.60, 98.47, 101.60, 947.5),
    "nashik|maharashtra": ("nashik", 112.24, 98.89, 98.50, 945.5),
    "surat|gujarat": ("surat", 101.70, 97.95, 93.76, 947.5),
    "mumbai|maharashtra": ("mumbai", 103.54, 97.83, 91.50, 941.5),
    "pune|maharashtra": ("pune", 111.90, 98.55, 101.50, 945.0),
    "new delhi|delhi": ("new-delhi", 102.12, 95.20, 86.98, 942.0),
    "ahmedabad|gujarat": ("ahmedabad", 101.83, 98.15, 100.77, 949.0),
    "bengaluru|karnataka": ("bangalore", 110.93, 99.56, 99.00, 944.5),
    "chennai|tamil nadu": ("chennai", 107.74, 99.55, 101.50, 957.5),
    "hyderabad|telangana": ("hyderabad", 115.73, 104.23, 115.00, 994.0),
    "kolkata|west bengal": ("kolkata", 113.51, 99.82, 103.00, 968.0),
    "nagpur|maharashtra": ("nagpur", 111.72, 98.38, 88.90, 993.5),
}

# State benchmarks covering all 785 districts & custom towns: state -> (slug, petrol_fb, diesel_fb, cng_fb)
STATES = {
    "andhra pradesh": ("andhra-pradesh", 117.73, 105.20, 103.81),
    "arunachal pradesh": ("arunachal-pradesh", 99.69, 87.32, 95.00),
    "assam": ("assam", 106.76, 97.23, 93.02),
    "bihar": ("bihar", 115.06, 99.36, 98.90),
    "chhattisgarh": ("chhattisgarh", 109.73, 101.32, 98.00),
    "goa": ("goa", 104.13, 95.88, 101.33),
    "gujarat": ("gujarat", 102.15, 98.15, 93.04),
    "haryana": ("haryana", 103.32, 96.01, 98.06),
    "himachal pradesh": ("himachal-pradesh", 108.64, 95.28, 109.79),
    "jharkhand": ("jharkhand", 105.43, 101.31, 101.11),
    "karnataka": ("karnataka", 111.79, 99.56, 99.45),
    "kerala": ("kerala", 113.74, 104.40, 103.71),
    "madhya pradesh": ("madhya-pradesh", 115.61, 100.65, 104.00),
    "maharashtra": ("maharashtra", 111.78, 98.48, 101.50),
    "manipur": ("manipur", 106.87, 92.59, 95.00),
    "meghalaya": ("meghalaya", 101.92, 94.13, 95.00),
    "mizoram": ("mizoram", 106.81, 95.16, 95.00),
    "nagaland": ("nagaland", 103.67, 96.18, 95.00),
    "odisha": ("odisha", 110.32, 100.68, 97.70),
    "punjab": ("punjab", 105.56, 95.47, 96.00),
    "rajasthan": ("rajasthan", 112.31, 98.25, 103.50),
    "sikkim": ("sikkim", 110.95, 97.70, 98.00),
    "tamil nadu": ("tamil-nadu", 108.95, 99.55, 101.50),
    "telangana": ("telangana", 117.06, 104.23, 115.00),
    "tripura": ("tripura", 96.70, 93.85, 93.00),
    "uttar pradesh": ("uttar-pradesh", 101.67, 95.71, 97.59),
    "uttarakhand": ("uttarakhand", 102.16, 95.05, 97.00),
    "west bengal": ("west-bengal", 114.28, 99.82, 103.00),
    "chandigarh": ("chandigarh", 101.54, 89.47, 99.00),
    "delhi": ("delhi", 102.12, 95.20, 86.98),
    "jammu and kashmir": ("jammu-and-kashmir", 106.35, 92.81, 105.90),
    "puducherry": ("pondicherry", 103.37, 93.79, 87.50),
}

def fetch_rate(url, fallback):
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=12) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        m = re.search(r"stands at\s*(?:₹|Rs\.?)\s*([0-9]{2,3}(?:\.[0-9]{1,2})?)", html, re.I)
        if m:
            val = float(m.group(1))
            if 60 <= val <= 160:
                return round(val, 2)
    except Exception:
        pass
    return fallback

def fetch_city(item):
    key, (slug, p_fb, d_fb, c_fb, lpg) = item
    return key, {
        "petrol": fetch_rate(f"https://www.cardekho.com/petrol-price-in-{slug}-city", p_fb),
        "diesel": fetch_rate(f"https://www.cardekho.com/diesel-price-in-{slug}-city", d_fb),
        "cng": fetch_rate(f"https://www.cardekho.com/cng-price-in-{slug}-city", c_fb),
        "lpg": lpg,
    }

def fetch_state(item):
    key, (slug, p_fb, d_fb, c_fb) = item
    return key, {
        "petrol": fetch_rate(f"https://www.cardekho.com/petrol-price-in-{slug}-state", p_fb),
        "diesel": fetch_rate(f"https://www.cardekho.com/diesel-price-in-{slug}-state", d_fb),
        "cng": fetch_rate(f"https://www.cardekho.com/cng-price-in-{slug}-state", c_fb),
    }

with ThreadPoolExecutor(max_workers=8) as ex:
    cities_out = dict(ex.map(fetch_city, CITIES.items()))
    states_out = dict(ex.map(fetch_state, STATES.items()))

output = {
    "updatedAt": datetime.now(IST).strftime("%Y-%m-%d %I:%M %p IST"),
    "cities": cities_out,
    "states": states_out,
}

with open("fuel.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)
print(f"Updated fuel.json: {len(cities_out)} cities, {len(states_out)} states")
