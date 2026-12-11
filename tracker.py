# tracker.py: saves the visible text of Decent Espresso pages
import pathlib                      # works with files and folders
import requests                     # downloads web pages
from bs4 import BeautifulSoup       # reads HTML and pulls out the text

# The pages to watch: a short name -> the web address
PAGES = {
    "price": "https://decentespresso.com/price",
    "new": "https://decentespresso.com/new",
    "sale": "https://decentespresso.com/sale",
    "downloads": "https://decentespresso.com/downloads",
    "blog": "https://decentespresso.com/blog/",
}

# Tell the website who is visiting (some sites block unnamed visitors)
HEADERS = {"User-Agent": "Mozilla/5.0 (decent-tracker; personal change monitor)"}

# Make a "snapshots" folder to save the text in
out_dir = pathlib.Path("snapshots")
out_dir.mkdir(exist_ok=True)

for name, url in PAGES.items():
    # Download the page; if it fails, report it and move on to the next one
    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()
    except requests.RequestException as error:
        print(f"Could not fetch {name}: {error}")
        continue

    # Throw away code that isn't visible text
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    # Keep the visible text, one line per item, without blank lines
    lines = [line.strip() for line in soup.get_text("\n").splitlines()]
    text = "\n".join(line for line in lines if line)

    # Save it, e.g. snapshots/sale.txt
    (out_dir / f"{name}.txt").write_text(text + "\n", encoding="utf-8")
    print(f"Saved {name}: {len(text)} characters")
