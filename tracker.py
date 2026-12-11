# tracker.py: tracks Decent DE1 machine configurations and prices
import json
import pathlib
import requests
from bs4 import BeautifulSoup

PAGES = {
    "price": "https://decentespresso.com/price?de1pro",
    "de1_sale": "https://decentespresso.com/de1_sale",
}

HEADERS = {"User-Agent": "Mozilla/5.0 (decent-tracker; personal change monitor)"}

out_dir = pathlib.Path("snapshots")
out_dir.mkdir(exist_ok=True)


def get_machine_prices(soup):
    """Read the hidden product data block and return one line per machine and currency."""
    rows = []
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
                for offer in offers:
                    stock = offer.get("availability", "").split("/")[-1]
                    rows.append(
                        f'{product.get("name")} | {offer.get("price")} {offer.get("priceCurrency")}'
                        f' | {stock} | {product.get("sku")}'
                    )
    return rows


all_prices = set()

for name, url in PAGES.items():
    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()
    except requests.RequestException as error:
        print(f"Could not fetch {name}: {error}")
        continue

    soup = BeautifulSoup(response.text, "html.parser")

    # 1) Prices and versions from the hidden product data
    all_prices.update(get_machine_prices(soup))

    # 2) Visible text (configuration details on the sale page)
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    lines = [line.strip() for line in soup.get_text("\n").splitlines()]
    text = "\n".join(line for line in lines if line)
    (out_dir / f"{name}.txt").write_text(text + "\n", encoding="utf-8")
    print(f"Saved {name}: {len(text)} characters")

(out_dir / "machine_prices.txt").write_text("\n".join(sorted(all_prices)) + "\n", encoding="utf-8")
print(f"Saved machine_prices: {len(all_prices)} price lines")
