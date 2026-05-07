# Zillow Scraper

Scrapes property data from Zillow listing pages using `curl_cffi` with browser impersonation to bypass bot detection.

## Requirements

- Python 3.8+
- `curl_cffi`

```bash
pip install curl_cffi
```

## Usage

### Command line

```bash
python3 scrape.py "https://www.zillow.com/homedetails/1703-E-Leona-Dr-Spokane-WA-99208/23560018_zpid/"
```

If no URL is provided, it defaults to the above listing.

### As a module

```python
from scrape import scrape_zillow, format_property

data = scrape_zillow("https://www.zillow.com/homedetails/SOME-ADDRESS/12345_zpid/")
print(format_property(data))

# Access raw property dict
prop = data["property"]
print(prop["price"], prop["bedrooms"], prop["bathrooms"])
```

### Output

```
Address: 1703 E Leona Dr, Spokane, WA 99208
Price: $648,700
Status: OTHER
Beds: 3
Baths: 3.5
Sqft: 2,157
Year Built: 1997
Lot Size: 49,658 sqft
Property Type: SINGLE_FAMILY
Zestimate: $648,700
Rent Zestimate: $2,781/mo
Tax Rate: 0.84%
```

### Available fields

The `property` dict contains 80+ fields including:

- `price`, `bedrooms`, `bathrooms`, `livingArea`, `lotSize`, `yearBuilt`
- `homeType`, `homeStatus`, `lastSoldPrice`
- `zestimate`, `rentZestimate`, `propertyTaxRate`
- `latitude`, `longitude`, `address` (dict with street, city, state, zip)
- `description`, `photoCount`, `daysOnZillow`

## How it works

Zillow blocks standard HTTP requests and headless browsers with PerimeterX bot detection. This scraper uses `curl_cffi` with Safari TLS fingerprint impersonation to make requests that appear to come from a real browser. Property data is extracted from the `__NEXT_DATA__` JSON embedded in the page HTML.
