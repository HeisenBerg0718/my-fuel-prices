import html
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/128.0.0.0 Safari/537.36"
    )
}

# Exact state names matching your dashboard + CarDekho URL slugs + baseline fallbacks
STATES = [
    ("andaman and nicobar islands", "andaman-and-nicobar", 82.46, 78.05, 85.00, 929.0),
    ("andhra pradesh", "andhra-pradesh", 109.74, 97.57, 94.00, 960.5),
    ("arunachal pradesh", "arunachal-pradesh", 90.92, 80.44, 88.00, 955.0),
    ("assam", "assam", 98.19, 89.42, 88.50, 952.0),
    ("bihar", "bihar", 105.58, 92.42, 89.13, 951.0),
    ("chandigarh", "chandigarh", 94.30, 82.45, 89.00, 912.5),
    ("chhattisgarh", "chhattisgarh", 100.39, 93.33, 90.00, 974.0),
    ("dadra and nagar haveli and daman and diu", "daman-and-diu", 92.55, 88.04, 84.00, 935.0),
    ("delhi", "delhi", 94.77, 87.67, 75.09, 942.0),
    ("goa", "goa", 96.60, 88.37, 92.00, 917.0),
    ("gujarat", "gujarat", 94.65, 90.32, 80.50, 947.5),
    ("haryana", "haryana", 95.35, 88.19, 82.12, 911.5),
    ("himachal pradesh", "himachal-pradesh", 94.96, 87.28, 86.00, 947.5),
    ("jammu and kashmir", "jammu-and-kashmir", 99.65, 84.95, 86.00, 989.0),
    ("jharkhand", "jharkhand", 97.86, 92.62, 89.50, 960.5),
    ("karnataka", "karnataka", 102.92, 88.99, 85.00, 945.5),
    ("kerala", "kerala", 107.33, 96.21, 86.00, 952.0),
    ("ladakh", "ladakh", 102.50, 87.90, 88.00, 1015.0),
    ("lakshadweep", "lakshadweep", 100.75, 95.70, 90.00, 985.0),
    ("madhya pradesh", "madhya-pradesh", 106.52, 91.89, 90.15, 908.5),
    ("maharashtra", "maharashtra", 111.78, 98.40, 89.50, 945.0),
    ("manipur", "manipur", 99.13, 85.17, 90.00, 976.5),
    ("meghalaya", "meghalaya", 96.17, 87.56, 89.00, 968.0),
    ("mizoram", "mizoram", 99.24, 88.02, 90.00, 1005.0),
    ("nagaland", "nagaland", 97.75, 88.85, 89.50, 975.0),
    ("odisha", "odisha", 101.11, 92.69, 89.00, 929.0),
    ("puducherry", "puducherry", 94.26, 84.48, 86.00, 918.0),
    ("punjab", "punjab", 97.43, 87.90, 87.90, 938.5),
    ("rajasthan", "rajasthan", 104.72, 90.21, 92.20, 906.5),
    ("sikkim", "sikkim", 101.75, 88.95, 90.00, 982.0),
    ("tamil nadu", "tamil-nadu", 100.80, 92.39, 88.50, 918.5),
    ("telangana", "telangana", 107.46, 95.70, 95.00, 955.0),
    ("tripura", "tripura", 97.53, 86.55, 82.00, 965.0),
    ("uttar pradesh", "uttar-pradesh", 94.69, 87.81, 94.00, 940.5),
    ("uttarakhand", "uttarakhand", 93.45, 88.32, 91.00, 922.0),
    ("west bengal", "west-bengal", 105.01, 91.82, 89.50, 929.0),
]

# Extra direct city scrapes for guaranteed key cities
KEY_CITIES = [
    ("dhule|maharashtra", "dhule"),
    ("jalgaon|maharashtra", "jalgaon"),
    ("nashik|maharashtra", "nashik"),
    ("mumbai|maharashtra", "mumbai"),
    ("pune|maharashtra", "pune"),
    ("surat|gujarat", "surat"),
    ("ahmedabad|gujarat", "ahmedabad"),
    ("new delhi|delhi", "new-delhi"),
    ("bengaluru urban|karnataka", "bangalore"),
    ("chennai|tamil nadu", "chennai"),
    ("hyderabad|telangana", "hyderabad"),
    ("kolkata|west bengal", "kolkata"),
    ("jaipur|rajasthan", "jaipur"),
]

# Mirror old/alternate scraped names to official district names in the dashboard
ALIASES = {
    "aurangabad|maharashtra": ["chhatrapati sambhajinagar|maharashtra"],
    "ahmednagar|maharashtra": ["ahilyanagar|maharashtra"],
    "osmanabad|maharashtra": ["dharashiv|maharashtra"],
    "mumbai|maharashtra": ["mumbai suburban|maharashtra"],
    "bangalore|karnataka": ["bengaluru urban|karnataka", "bengaluru rural|karnataka"],
    "bengaluru|karnataka": ["bengaluru urban|karnataka", "bengaluru rural|karnataka"],
    "mysore|karnataka": ["mysuru|karnataka"],
    "mangalore|karnataka": ["mangaluru|karnataka", "dakshina kannada|karnataka"],
    "belgaum|karnataka": ["belagavi|karnataka"],
    "bellary|karnataka": ["ballari|karnataka"],
    "gulbarga|karnataka": ["kalaburagi|karnataka"],
    "bijapur|karnataka": ["vijayapura|karnataka"],
    "shimoga|karnataka": ["shivamogga|karnataka"],
    "hubli|karnataka": ["dharwad|karnataka"],
    "gurgaon|haryana": ["gurugram|haryana"],
    "mewat|haryana": ["nuh|haryana"],
    "allahabad|uttar pradesh": ["prayagraj|uttar pradesh"],
    "faizabad|uttar pradesh": ["ayodhya|uttar pradesh"],
    "hoshangabad|madhya pradesh": ["narmadapuram|madhya pradesh"],
    "baroda|gujarat": ["vadodara|gujarat"],
    "kutch|gujarat": ["kachchh|gujarat"],
    "panchmahal|gujarat": ["panchmahals|gujarat"],
    "trivandrum|kerala": ["thiruvananthapuram|kerala"],
    "cochin|kerala": ["ernakulam|kerala"],
    "kochi|kerala": ["ernakulam|kerala"],
    "calicut|kerala": ["kozhikode|kerala"],
    "pondicherry|puducherry": ["puducherry|puducherry"],
    "new delhi|delhi": ["central delhi|delhi", "south delhi|delhi", "north delhi|delhi", "east delhi|delhi", "west delhi|delhi"],
}

BOUNDS = {"petrol": (70.0, 135.0), "diesel": (65.0, 125.0), "cng": (50.0, 135.0)}
SKIP_WORDS = (
    "highest", "lowest", "average", "date", "city", "price", "rate",
    "state", "change", "trend", "cost", "today", "yesterday", "month", "day",
)


def fetch_html(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def clean_text(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(txt)).strip()


def extract_price(text: str, fuel: str):
    lo, hi = BOUNDS[fuel]
    for m in re.finditer(r"(?:₹|&#8377;|&\#x20b9;|Rs\.?)\s*([0-9]{2,3}(?:\.[0-9]{1,2})?)", text):
        val = float(m.group(1))
        if lo <= val <= hi:
            return round(val, 2)
    return None


def parse_district_table(page_html: str, fuel: str) -> dict:
    districts = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page_html, flags=re.S | re.I):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S | re.I)
        if len(cells) < 2:
            continue
        name = clean_text(cells[0])
        if not name or len(name) > 42 or any(ch.isdigit() for ch in name):
            continue
        low = name.lower()
        if any(w in low for w in SKIP_WORDS):
            continue
        price = extract_price(cells[1], fuel)
        if price is not None:
            districts[low] = price
    return districts


def scrape_state(row):
    state_name, slug, fb_p, fb_d, fb_c, fb_lpg = row
    state_rates = {"petrol": fb_p, "diesel": fb_d, "cng": fb_c, "lpg": fb_lpg}
    dist_map = {}  # { dist_lower: { petrol, diesel, cng } }

    for fuel in ("petrol", "diesel", "cng"):
        page = None
        for suffix in ("state", "city"):
            try:
                page = fetch_html(f"https://www.cardekho.com/{fuel}-price-in-{slug}-{suffix}")
                if page:
                    break
            except Exception:
                continue
        if not page:
            continue

        top_val = extract_price(page[:25000], fuel) or extract_price(page, fuel)
        if top_val is not None:
            state_rates[fuel] = top_val

        for dist_name, val in parse_district_table(page, fuel).items():
            dist_map.setdefault(dist_name, {})[fuel] = val

    return state_name, state_rates, dist_map


def scrape_key_city(item):
    city_id, slug = item
    res = {}
    for fuel in ("petrol", "diesel", "cng"):
        try:
            page = fetch_html(f"https://www.cardekho.com/{fuel}-price-in-{slug}-city")
            val = extract_price(page[:25000], fuel) or extract_price(page, fuel)
            if val is not None:
                res[fuel] = val
        except Exception:
            continue
    return city_id, res


def main():
    states_out = {}
    cities_out = {}

    with ThreadPoolExecutor(max_workers=12) as pool:
        for state_name, state_rates, dist_map in pool.map(scrape_state, STATES):
            states_out[state_name] = state_rates
            for dist_name, rates in dist_map.items():
                cid = f"{dist_name}|{state_name}"
                cities_out[cid] = {
                    "petrol": rates.get("petrol", state_rates["petrol"]),
                    "diesel": rates.get("diesel", state_rates["diesel"]),
                    "cng": rates.get("cng", state_rates["cng"]),
                    "lpg": state_rates["lpg"],
                }

        for city_id, rates in pool.map(scrape_key_city, KEY_CITIES):
            state_name = city_id.split("|", 1)[1]
            sr = states_out.get(state_name, {})
            existing = cities_out.get(city_id, {})
            cities_out[city_id] = {
                "petrol": rates.get("petrol", existing.get("petrol", sr.get("petrol"))),
                "diesel": rates.get("diesel", existing.get("diesel", sr.get("diesel"))),
                "cng": rates.get("cng", existing.get("cng", sr.get("cng"))),
                "lpg": sr.get("lpg", 945.0),
            }

    # Mirror aliases so both old and new official district names match
    for src_id, targets in ALIASES.items():
        if src_id in cities_out:
            for tgt in targets:
                cities_out.setdefault(tgt, cities_out[src_id])

    payload = {
        "updatedAt": datetime.now(IST).strftime("%d %b %Y, %I:%M %p IST"),
        "districtCount": len(cities_out),
        "stateCount": len(states_out),
        "states": states_out,
        "cities": cities_out,
    }

    with open("fuel.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Saved fuel.json: {len(cities_out)} districts across {len(states_out)} states.")


if __name__ == "__main__":
    main()
