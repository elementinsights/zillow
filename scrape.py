import json
import re
import sys
from curl_cffi import requests


def scrape_zillow(url: str) -> dict:
    zpid_match = re.search(r'/(\d+)_zpid', url)
    if not zpid_match:
        return {"error": "Could not extract zpid from URL"}
    zpid = zpid_match.group(1)

    session = requests.Session(impersonate="safari")
    session.get("https://www.zillow.com/", timeout=15)
    resp = session.get(url, timeout=15)

    if resp.status_code != 200:
        return {"error": f"HTTP {resp.status_code}"}

    html = resp.text
    if "px-captcha" in html:
        return {"error": "CAPTCHA detected"}

    data = {"zpid": zpid, "url": url}

    # Extract __NEXT_DATA__ (primary data source)
    next_match = re.search(
        r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>',
        html, re.DOTALL,
    )
    if next_match:
        try:
            next_data = json.loads(next_match.group(1))
            props = next_data.get("props", {}).get("pageProps", {})

            if "gdpClientCache" in props:
                cache_str = props["gdpClientCache"]
                cache = json.loads(cache_str) if isinstance(cache_str, str) else cache_str
                for key, val in cache.items():
                    if isinstance(val, str):
                        try:
                            val = json.loads(val)
                        except json.JSONDecodeError:
                            continue
                    if isinstance(val, dict) and "property" in val:
                        data["property"] = val["property"]
                        break

            if "componentProps" in props and not data.get("property"):
                cp = props["componentProps"]
                cache_str = cp.get("gdpClientCache", "")
                if isinstance(cache_str, str) and cache_str:
                    try:
                        cache = json.loads(cache_str)
                        for key, val in cache.items():
                            if isinstance(val, str):
                                try:
                                    val = json.loads(val)
                                except json.JSONDecodeError:
                                    continue
                            if isinstance(val, dict) and "property" in val:
                                data["property"] = val["property"]
                                break
                    except json.JSONDecodeError:
                        pass

        except json.JSONDecodeError:
            pass

    # Extract JSON-LD
    ld_matches = re.findall(
        r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
        html, re.DOTALL,
    )
    for match in ld_matches:
        try:
            parsed = json.loads(match)
            if isinstance(parsed, dict):
                data.setdefault("json_ld", []).append(parsed)
        except json.JSONDecodeError:
            pass

    return data


def format_property(data: dict) -> str:
    prop = data.get("property", {})
    if not prop:
        return json.dumps(data, indent=2, default=str)[:3000]

    addr = prop.get("address", {})
    lines = [
        f"Address: {addr.get('streetAddress', 'N/A')}, {addr.get('city', '')}, {addr.get('state', '')} {addr.get('zipcode', '')}",
    ]

    price = prop.get("price")
    if isinstance(price, (int, float)):
        lines.append(f"Price: ${price:,.0f}")
    else:
        lines.append(f"Price: {price or 'N/A'}")

    lines.append(f"Status: {prop.get('homeStatus', 'N/A')}")
    lines.append(f"Beds: {prop.get('bedrooms', 'N/A')}")
    lines.append(f"Baths: {prop.get('bathrooms', 'N/A')}")

    sqft = prop.get("livingArea")
    lines.append(f"Sqft: {sqft:,}" if isinstance(sqft, (int, float)) else f"Sqft: {sqft or 'N/A'}")

    lines.append(f"Year Built: {prop.get('yearBuilt', 'N/A')}")

    lot = prop.get("lotSize")
    lines.append(f"Lot Size: {lot:,} sqft" if isinstance(lot, (int, float)) else f"Lot Size: {lot or 'N/A'}")

    lines.append(f"Property Type: {prop.get('homeType', 'N/A')}")

    zest = prop.get("zestimate")
    if isinstance(zest, (int, float)):
        lines.append(f"Zestimate: ${zest:,.0f}")

    rent_zest = prop.get("rentZestimate")
    if isinstance(rent_zest, (int, float)):
        lines.append(f"Rent Zestimate: ${rent_zest:,.0f}/mo")

    tax = prop.get("propertyTaxRate")
    if tax:
        lines.append(f"Tax Rate: {tax}%")

    desc = prop.get("description")
    if desc:
        lines.append(f"\nDescription:\n{desc}")

    return "\n".join(lines)


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else (
        "https://www.zillow.com/homedetails/1703-E-Leona-Dr-Spokane-WA-99208/23560018_zpid/"
    )
    result = scrape_zillow(url)
    print(format_property(result))
