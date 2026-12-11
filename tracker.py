# tracker.py: tracks Decent DE1 machine configurations, prices and sale serial numbers
import json
import pathlib
import requests
from bs4 import BeautifulSoup

PAGES = {
    "price": "https://decentespresso.com/price?de1pro",
    "de1_sale": "https://decentespresso.com/de1_sale",
}

# Serial numbers to watch for, and which sale machine they belong to
WATCH_MODEL = "220V MASHUP2"
WATCHED_SERIALS = {"13059", "13060", "13061", "13062"}

HEADERS = {"User-Agent": "Mozilla/5.0 (decent-tracker; personal change monitor)"}
SERIALS_URL = "https://decentespresso.com/serials_sale.adp?action=list&sku="

out_dir = pathlib.Path("snapshots")
out_dir.mkdir(exist_ok=True)


def get_products(soup):
    """Read the hidden product data block: returns a list of (name, sku, offers)."""
    products = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except json.JSONDecodeError:
            continue
        groups = data.get("@graph", [data]) if isinstance(data, dict) else data
        for group in groups:
            for product in group.get("hasVariant", [group]):
                offers = product.get("offers", [])
                if isinstance(offers, dict):
                    offers = [offers]
                products.append((product.get("name"), product.get("sku"), offers))
    return products


all_prices = set()
sale_skus = {}   # MASHUP sale machine name -> its product code

for name, url in PAGES.items():
    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()
    except requests.RequestException as error:
        print(f"Could not fetch {name}: {error}")
        continue

    soup = BeautifulSoup(response.text, "html.parser")

    # 1) Prices and versions from the hidden product data
    for product_name, sku, offers in get_products(soup):
        if product_name and "MASHUP" in product_name and sku:
            sale_skus[product_name] = sku
        for offer in offers:
            stock = offer.get("availability", "").split("/")[-1]
            all_prices.add(
                f"{product_name} | {offer.get('price')} {offer.get('priceCurrency')} | {stock} | {sku}"
            )

    # 2) Visible text (configuration details on the sale page)
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    lines = [line.strip() for line in soup.get_text("\n").splitlines()]
    text = "\n".join(line for line in lines if line)
    (out_dir / f"{name}.txt").write_text(text + "\n", encoding="utf-8")
    print(f"Saved {name}: {len(text)} characters")

(out_dir / "machine_prices.txt").write_text("\n".join(sorted(all_prices)) + "\n", encoding="utf-8")
print(f"Saved machine_prices: {len(all_prices)} price lines")

# 3) Serial numbers for sale on each MASHUP machine
serial_lines = []
watched_found = []
for product_name, sku in sorted(sale_skus.items()):
    try:
        data = requests.get(SERIALS_URL + sku, headers=HEADERS, timeout=30).json()
    except (requests.RequestException, ValueError) as error:
        print(f"Could not fetch serials for {product_name}: {error}")
        continue
    for unit in data.get("serials", []):
        serial = str(unit.get("sn"))
        status = unit.get("status")
        serial_lines.append(f"{product_name} | {serial} | {status}")
        if WATCH_MODEL in product_name and serial in WATCHED_SERIALS:
            watched_found.append(f"{serial} ({status})")

(out_dir / "sale_serials.txt").write_text("\n".join(serial_lines) + "\n", encoding="utf-8")
(out_dir / "watched_serials_found.txt").write_text(
    "\n".join(watched_found) + ("\n" if watched_found else ""), encoding="utf-8"
)
print(f"Saved sale_serials: {len(serial_lines)} units; watched found: {watched_found or 'none'}")
