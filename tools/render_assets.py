"""Draw README diagrams and screenshots from the example demo output.

Runtime code does not depend on Pillow. This script is only for regenerating
assets/ after a fixture change:

    pip install pillow
    PYTHONPATH=src python tools/render_assets.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from amazon_competitor_monitor.demo import demo_changes  # noqa: E402

OUT = ROOT / "assets"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

BG = (244, 246, 251)
WHITE = (255, 255, 255)
INK = (28, 35, 51)
MUTED = (92, 107, 130)
ACCENT = (43, 75, 211)
SOFT = (232, 237, 252)
LINE = (213, 219, 232)
RED = (153, 42, 42)
RED_SOFT = (252, 236, 236)
GREEN = (6, 118, 71)
GREEN_SOFT = (230, 245, 237)


def font(size: int, bold: bool = False, mono: bool = False):
    path = FONT_MONO if mono else FONT_BOLD if bold else FONT
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, face, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if draw.textlength(trial, font=face) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def text(draw, xy, value, face, fill=INK):
    draw.text(xy, value, font=face, fill=fill)


def card(draw, box, fill=WHITE, outline=LINE, radius=18, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw, start, end, fill=ACCENT):
    draw.line([start, end], fill=fill, width=4)
    ex, ey = end
    draw.polygon([(ex, ey), (ex - 14, ey - 8), (ex - 14, ey + 8)], fill=fill)


def footer(draw, width, height, label):
    face = font(18)
    draw.line([(64, height - 58), (width - 64, height - 58)], fill=LINE, width=2)
    text(draw, (64, height - 46), label, face, MUTED)


def save(image: Image.Image, name: str):
    OUT.mkdir(exist_ok=True)
    path = OUT / name
    image.save(path, "PNG", optimize=True)
    print(path)


def hero():
    image = Image.new("RGB", (1600, 980), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1600, 8), fill=ACCENT)
    text(draw, (72, 40), "AMAZON COMPETITOR MONITOR", font(20, bold=True), ACCENT)
    text(draw, (72, 78), "Check the ASIN, then alert on what changed.", font(42, bold=True), INK)
    subtitle = "Pangolinfo returns price, strikethrough price, stock, star, seller, BSR, offers, and reviews as JSON. A page watcher returns HTML."
    for index, line in enumerate(wrap(draw, subtitle, font(24), 1400)):
        text(draw, (72, 160 + index * 34), line, font(24), MUTED)

    boxes = [
        (72, 280, 470, 760),
        (600, 280, 1000, 760),
        (1130, 280, 1528, 760),
    ]
    titles = ["Watch list", "Structured API", "Field diff"]
    bodies = [
        ["ASIN B0EXAMPLE1", "site amz_us", "zipcode 10041", "your seller name"],
        ["POST /api/v1/scrape", "parser amzProductDetail", "POST …/follow-seller", "price · star · seller", "BSR · offers · reviews"],
        ["compare with last snapshot", "short summary", "alert on your channels", "suggested next step", "no send if nothing changed"],
    ]
    for box, title, rows in zip(boxes, titles, bodies):
        card(draw, box, fill=WHITE, outline=ACCENT, width=3)
        draw.rounded_rectangle((box[0], box[1], box[2], box[1] + 64), radius=18, fill=ACCENT)
        draw.rectangle((box[0], box[1] + 40, box[2], box[1] + 64), fill=ACCENT)
        text(draw, (box[0] + 24, box[1] + 16), title, font(26, bold=True), WHITE)
        y = box[1] + 92
        for row in rows:
            pill = (box[0] + 24, y, box[2] - 24, y + 52)
            card(draw, pill, fill=SOFT, outline=SOFT, radius=12, width=1)
            text(draw, (box[0] + 40, y + 12), row, font(22), INK)
            y += 68
    arrow(draw, (486, 520), (584, 520))
    arrow(draw, (1016, 520), (1114, 520))
    footer(image_draw := draw, 1600, 980, "Example labels. The monitor calls scrapeapi.pangolinfo.com. It does not fetch Amazon HTML.")
    del image_draw
    save(image, "hero.png")


def architecture():
    image = Image.new("RGB", (1600, 900), BG)
    draw = ImageDraw.Draw(image)
    text(draw, (64, 36), "How a run is put together", font(40, bold=True))
    text(draw, (64, 92), "One process. Official endpoints only. Snapshots stay on the machine that runs the job.", font(22), MUTED)
    nodes = [
        (64, 180, 360, 340, "config/watchlist.json", "ASIN, site, zipcode\noptional reviews"),
        (430, 180, 760, 340, "Runner", "Skips example targets.\nSkips a missing API key."),
        (830, 180, 1240, 340, "Pangolinfo client", "Bearer token\nscrapeapi.pangolinfo.com"),
        (1310, 180, 1536, 420, "Parsers", "amzProductDetail\nfollow-seller\namzReviewV2\namzKeyword\namzBestSellers"),
    ]
    for box in nodes:
        x1, y1, x2, y2, title, body = box
        card(draw, (x1, y1, x2, y2), outline=ACCENT, width=3)
        text(draw, (x1 + 20, y1 + 18), title, font(22, bold=True), ACCENT)
        for i, line in enumerate(body.split("\n")):
            text(draw, (x1 + 20, y1 + 64 + i * 30), line, font(20), INK)
    arrow(draw, (372, 260), (418, 260))
    arrow(draw, (772, 260), (818, 260))
    arrow(draw, (1252, 260), (1298, 260))

    lower = [
        (64, 480, 500, 760, "SQLite + JSON snapshots", "Previous capture is the baseline.\nA failed call is stored as a notice,\nnot as an empty listing."),
        (560, 480, 1000, 760, "Field diff", "price, strikethroughPrice, inStock,\nstar, rating, seller, BSR,\nfollow-seller offers, reviews."),
        (1060, 480, 1536, 760, "Report and alerts", "Plain text on stdout.\nWebhook, email, Feishu, WeCom.\nSummary plus a next step."),
    ]
    for x1, y1, x2, y2, title, body in lower:
        card(draw, (x1, y1, x2, y2))
        text(draw, (x1 + 24, y1 + 24), title, font(24, bold=True))
        for i, line in enumerate(body.split("\n")):
            text(draw, (x1 + 24, y1 + 80 + i * 34), line, font(20), MUTED)
    footer(draw, 1600, 900, "Reference implementation. Charts, shared workspaces, and export live in AMZ Data Tracker.")
    save(image, "architecture.png")


def flowchart():
    image = Image.new("RGB", (1600, 860), BG)
    draw = ImageDraw.Draw(image)
    text(draw, (64, 36), "One scheduled pass", font(40, bold=True))
    steps = [
        (64, "1", "Load watch list", "Skip targets marked example."),
        (360, "2", "API key?", "No key: exit 0, no request."),
        (656, "3", "Fetch ASIN", "Detail, follow sellers, optional reviews."),
        (952, "4", "Save snapshot", "SQLite row and a JSON file."),
        (1248, "5", "Diff and alert", "Summary and a next step, on the channels you enabled."),
    ]
    for x, number, title, body in steps:
        card(draw, (x, 180, x + 280, 520), outline=ACCENT, width=3)
        draw.ellipse((x + 104, 204, x + 176, 276), fill=ACCENT)
        text(draw, (x + 124, 218), number, font(32, bold=True), WHITE)
        text(draw, (x + 20, 310), title, font(24, bold=True))
        y = 370
        for line in wrap(draw, body, font(20), 240):
            text(draw, (x + 20, y), line, font(20), MUTED)
            y += 30
    for x in (344, 640, 936, 1232):
        arrow(draw, (x, 350), (x + 16, 350))
    notes = [
        (64, 600, "9204 and 9206 are recorded and not retried."),
        (560, 600, "9200 and a dropped connection are retried once."),
        (1060, 600, "1004 or 2001 stops the run."),
    ]
    for x, y, line in notes:
        card(draw, (x, y, x + 470, y + 90), fill=SOFT, outline=SOFT, radius=14)
        text(draw, (x + 18, y + 30), line, font(18), INK)
    footer(draw, 1600, 860, "Synchronous calls. The async API is the documented path for callback and higher concurrency jobs.")
    save(image, "flowchart.png")


def comparison():
    image = Image.new("RGB", (1600, 1080), BG)
    draw = ImageDraw.Draw(image)
    text(draw, (64, 36), "HTML page watcher  vs  structured ASIN API", font(40, bold=True))
    text(draw, (64, 96), "Same question from a seller: did a competitor move? The two tools answer it differently.", font(22), MUTED)
    left = (64, 170, 760, 960)
    right = (840, 170, 1536, 960)
    card(draw, left)
    card(draw, right, outline=ACCENT, width=3)
    text(draw, (88, 194), "Generic HTML watcher", font(28, bold=True), MUTED)
    text(draw, (864, 194), "This monitor + Pangolinfo", font(28, bold=True), ACCENT)
    rows = [
        ("What you point at", "A product page URL", "An ASIN and a site code"),
        ("What changes", "Markup, banners, layout", "price, stock, seller, BSR, offers"),
        ("Who maintains parsing", "You, per page", "Pangolinfo's API"),
        ("Proxies and blocks", "Yours to operate", "Handled with the API call"),
        ("Follow sellers", "Not a field on the HTML diff", "Offer rows, including isFeatured"),
        ("Another competitor", "Another selector set", "Another ASIN on the same call"),
        ("After a change", "A hash, if you wired an alert", "Summary, the fields, and a next step"),
    ]
    y = 270
    for label, bad, good in rows:
        text(draw, (88, y), label, font(18, bold=True), MUTED)
        text(draw, (864, y), label, font(18, bold=True), ACCENT)
        y += 28
        text(draw, (88, y), bad, font(22), INK)
        text(draw, (864, y), good, font(22), INK)
        y += 62
    footer(draw, 1600, 1080, "No speed score and no uptime percentage. The difference is what the change is made of.")
    save(image, "comparison.png")


def case_panel(filename, title, marketplace, before_lines, after_lines, decision):
    image = Image.new("RGB", (1600, 720), BG)
    draw = ImageDraw.Draw(image)
    text(draw, (64, 32), title, font(36, bold=True))
    text(draw, (64, 86), marketplace + "   ·   example fixture, not a live listing", font(20), MUTED)
    card(draw, (64, 150, 740, 520), fill=WHITE)
    card(draw, (860, 150, 1536, 520), fill=WHITE, outline=ACCENT, width=3)
    draw.rounded_rectangle((88, 174, 230, 216), radius=12, fill=RED_SOFT)
    draw.rounded_rectangle((884, 174, 1010, 216), radius=12, fill=GREEN_SOFT)
    text(draw, (108, 182), "Before", font(20, bold=True), RED)
    text(draw, (904, 182), "After", font(20, bold=True), GREEN)
    for column, lines in ((96, before_lines), (892, after_lines)):
        y = 246
        for line in lines:
            face = font(22, bold=line.startswith("•"))
            text(draw, (column, y), line, face, INK)
            y += 42
    arrow(draw, (756, 330), (844, 330))
    card(draw, (64, 550, 1536, 640), fill=SOFT, outline=SOFT, radius=14)
    text(draw, (88, 574), "A seller might next: " + decision, font(22), INK)
    footer(draw, 1600, 720, "Numbers and seller names are fixtures in examples/fixtures. They are not production metrics.")
    save(image, filename)


def _fit_lines(draw, lines, face, width):
    fitted = []
    for line in lines:
        if not line:
            fitted.append("")
            continue
        remaining = line
        while remaining:
            if draw.textlength(remaining, font=face) <= width:
                fitted.append(remaining)
                break
            cut = len(remaining)
            while cut > 1 and draw.textlength(remaining[:cut], font=face) > width:
                cut -= 1
            split = remaining.rfind(" ", 0, cut)
            if split < 1:
                split = cut
            fitted.append(remaining[:split])
            remaining = remaining[split:].lstrip()
    return fitted


def screenshots():
    changes, report = demo_changes()
    face = font(16, mono=True)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lines = _fit_lines(probe, report.splitlines(), face, 1540)
    height = 120 + len(lines) * 24
    image = Image.new("RGB", (1680, height), (23, 28, 41))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((20, 20, 1660, height - 20), radius=18, fill=(15, 18, 28))
    for index, color in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        draw.ellipse((48 + index * 28, 44, 66 + index * 28, 62), fill=color)
    text(draw, (156, 40), "python -m amazon_competitor_monitor demo", font(16, mono=True), (186, 196, 214))
    y = 88
    for line in lines:
        stripped = line.lstrip()
        color = (255, 214, 140) if stripped.startswith("EXAMPLE") else (226, 232, 240)
        if stripped.startswith("- ") or stripped.startswith("Next:"):
            color = (167, 213, 255)
        text(draw, (48, y), line, face, color)
        y += 24
    save(image, "screenshot-cli.png")

    grouped = []
    seen = []
    for change in changes:
        key = change["asin"]
        if key not in seen:
            seen.append(key)
            grouped.append((change, []))
        grouped[-1][1].append(change["summary"])
    card_image = Image.new("RGB", (1480, 140 + len(grouped) * 176), BG)
    draw = ImageDraw.Draw(card_image)
    text(draw, (48, 32), "Example run · five ASINs", font(34, bold=True))
    text(draw, (48, 84), "Rendered from the demo command. Fixture data, not a live result.", font(20), MUTED)
    y = 140
    body = font(20)
    for change, summaries in grouped:
        card(draw, (48, y, 1432, y + 160))
        text(draw, (72, y + 16), f"{change['label']}  ·  {change['asin']}  ·  {change['site']}", font(20, bold=True), ACCENT)
        shown = summaries[:2]
        text_y = y + 58
        for summary in shown:
            wrapped = wrap(draw, summary, body, 1320)
            text(draw, (72, text_y), wrapped[0], body, INK)
            text_y += 32
        y += 176
    save(card_image, "screenshot-report.png")


def main():
    hero()
    architecture()
    flowchart()
    comparison()
    case_panel(
        "case-featured-offer.png",
        "Featured offer lost to a follow seller",
        "amz_us  ·  isFeatured on the Follow Seller API",
        ["• soldBy Northline Home", "• price $29.99", "• isFeatured true", "• product seller Northline Home"],
        ["• soldBy Harbor Goods", "• price $24.99", "• isFeatured true", "• Northline still listed at $29.99"],
        "Compare price and delivery with the offer that is now featured.",
    )
    case_panel(
        "case-price-drop.png",
        "A competitor drops the listing price",
        "amz_uk  ·  price and strikethroughPrice",
        ["• seller Thames Lighting", "• price £34.99", "• strikethroughPrice none", "• isFeatured still theirs"],
        ["• seller Thames Lighting", "• price £27.50", "• List Price £39.99", "• same featured seller"],
        "Check the featured offer and the list price before matching the drop.",
    )
    case_panel(
        "case-new-seller.png",
        "A new follow seller appears",
        "amz_de  ·  follow-seller offer rows",
        ["• Beispiel Handel  24,99€", "• isFeatured true", "• one offer on the ASIN", ""],
        ["• Beispiel Handel  24,99€", "• Nordlicht Markt  21,99€", "• new row, not featured", "• condition New"],
        "Read the new seller's price, condition, and shipping before reacting.",
    )
    case_panel(
        "case-bsr.png",
        "Best Sellers Rank gets worse",
        "amz_jp  ·  bestSellersRankItems",
        ["• #1,240 in Electronics", "• price unchanged ￥2,480", "• same seller", ""],
        ["• #4,890 in Electronics", "• same link, worse number", "• price unchanged", ""],
        "Confirm the category, then look at price and reviews before blaming ads.",
    )
    case_panel(
        "case-reviews.png",
        "Negative reviews jump",
        "amz_es  ·  ratingDistribution and amzReviewV2",
        ["• star 4.5", "• 1-star share 4%", "• rating count (320)", ""],
        ["• star 4.2", "• 1-star share 11%", "• REXAMPLE001 at 1.0", "• REXAMPLE002 at 2.0"],
        "Read the new 1-star and 2-star reviews before changing the listing.",
    )
    screenshots()


if __name__ == "__main__":
    main()
