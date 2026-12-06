<p align="center">
  <b>English</b> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">Amazon Competitor Monitor</h1>

<p align="center">Open-source Python &amp; GitHub Actions tracker for Amazon prices, Buy Box, hijackers, BSR, and negative reviews—powered by Pangolinfo's structured ASIN API.</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#why-structured-asin-apis-beat-html-watchers">Why API</a> ·
  <a href="#what-it-detects">Scenarios</a> ·
  <a href="#alerts--channels">Alerts</a> ·
  <a href="#api-endpoints--architecture">API &amp; Architecture</a> ·
  <a href="#self-hosted-repo-vs-amz-data-tracker">Tracker</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub Actions test status" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Most Amazon sellers only need plain answers to five questions: Did a competitor drop their price? Did you lose the Buy Box (featured offer)? Did a new hijacker (follow seller) jump on your listing? Did Best Sellers Rank (BSR) slip? Did 1-star and 2-star reviews spike?

Pointing a generic HTML page watcher like [changedetection.io](https://github.com/dgtlmoon/changedetection.io) at an Amazon product URL rarely holds up. You end up maintaining proxies, fighting anti-bot blocks, and fixing broken CSS selectors—only to get noisy alerts whenever a carousel or ZIP-specific delivery banner shifts.

This repository takes the structured route. It runs scheduled checks against [Pangolinfo's Scraper API](https://www.pangolinfo.com/), saves SQLite and JSON snapshots, diffs the fields that matter, and sends alerts to Slack/webhooks, Email, Feishu/Lark, WeCom, or Apprise. No Amazon HTML, no third-party packages on the default path, MIT licensed.

<p align="center">
  <img alt="Diagram of an Amazon competitor check. A watch list of an ASIN, site code, ZIP code, and seller name is sent to Pangolinfo at scrapeapi.pangolinfo.com. The structured API returns JSON for price, star, seller, Best Sellers Rank, follow-seller offers, and reviews. The monitor compares that with the last snapshot, writes a short summary, sends an alert on enabled channels, and adds a suggested next step. Nothing is sent when nothing changed. Example labels; the monitor does not fetch Amazon HTML." src="assets/hero.png" width="100%">
</p>

---

## Quick Start {#quick-start}

Requires **Python 3.11+**. No third-party packages are needed for the default setup (Apprise is optional).

### 1. Run the offline demo

Try the diff engine and alert formatter on local fixture data. This makes no API calls and sends no notifications:

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

### 2. Run a live check

Get an API token from [tool.pangolinfo.com](https://tool.pangolinfo.com/), or from `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. The [Free plan](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) includes 60 credits. Reconcile each call with `pointCost` on the response.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Add PANGOLINFO_API_KEY to .env
# Edit config/watchlist.json with real ASINs and set "example": false
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

> **Safety defaults:** If `PANGOLINFO_API_KEY` is empty, `run` exits `0` without calling the API. Targets marked `"example": true` are skipped, so the shipped sample does not spend credits (override with `--allow-examples`). The first successful snapshot is a baseline and does not alert.

### 3. Diff snapshots or run tests

```bash
# Diff two local snapshot files
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json

# Run unit tests
PYTHONPATH=src python -m unittest discover -s tests -v
```

Optional editable install: `pip install -e .` (or `pip install -e '.[apprise]'` for Apprise).

### 4. Schedule with GitHub Actions

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) runs daily at `06:00 UTC` and can be started by hand. Add `PANGOLINFO_API_KEY` and any notification secrets in the repository settings. The job reads `config/watchlist.json`. That path is in `.gitignore`, and the committed example stays `"example": true`, so it is not the file the Action loads. If the key or `config/watchlist.json` is missing, the workflow exits `0` and does not call the API. Apprise is installed in the job only when `APPRISE_URLS` is set.

Optional GitHub Actions secrets: `WEBHOOK_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`, `SMTP_STARTTLS`, `SMTP_SSL`, `FEISHU_WEBHOOK_URL`, `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`, `WECOM_WEBHOOK_URL`, `WECOM_MENTIONED`, `APPRISE_URLS`, `NOTIFY_PLUGINS`.

---

## Why Structured ASIN APIs Beat HTML Watchers {#why-structured-asin-apis-beat-html-watchers}

An Amazon product page is a dynamic storefront, not a stable data record. Delivery estimates change by postal code, carousels rotate constantly, and follow-seller offers live in structured rows (`condition`, `price`, `shipsFrom`, `soldBy`, `isFeatured`) that a whole-page HTML diff cannot cleanly isolate.

With Pangolinfo's [Amazon Scraper API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview), proxies, anti-bot handling, postal-code targeting, and layout parsing stay on the API side. You send an ASIN and a marketplace code, and get consistent JSON.

<p align="center">
  <img alt="Comparison of a generic HTML page watcher and this ASIN monitor." src="assets/comparison.png" width="100%">
</p>

| | Generic HTML watcher (e.g. changedetection.io) | Amazon Competitor Monitor |
| --- | --- | --- |
| **Configuration** | Product URL + fragile CSS selectors / browser steps | ASIN, `site` code (e.g. `amz_us`), optional ZIP code |
| **Alert signal** | Page markup changed (often ads, banners, or layout) | A field moved: price, strikethrough price, stock, Buy Box, hijacker / follow seller, BSR, reviews |
| **Proxies and parsing** | Yours to maintain; breaks when Amazon updates HTML | Handled by Pangolinfo's API |
| **Buy Box** | Whatever text your selector still matches | `isFeatured` on a follow-seller row. There is no separate Buy Box field |
| **Failures you can branch on** | A timeout, or a hash that can include a block page | `9200` timeout, `9204` not found, `9206` redirect |
| **Another ASIN** | Another page adapter and more proxy work | The same JSON request shape across 13 Amazon marketplaces |
| **After a change** | A raw diff or a hash | A short summary, the fields that moved, and a suggested next step |

---

## What It Detects {#what-it-detects}

Examples and screenshots use the local fixtures in [`examples/fixtures/cases`](examples/fixtures/cases) (ASINs such as `B0EXAMPLE1`), not live Amazon listings. A suggested next step is a triage prompt, not official Amazon policy.

### 1. Buy Box (featured offer) lost to a hijacker

<p align="center">
  <img alt="Before and after diagram: Northline Home loses the featured offer at $29.99 to Harbor Goods at $24.99 on amz_us." src="assets/case-featured-offer.png" width="100%">
</p>

- **Watched:** `seller`, `price`, and follow-seller rows (`isFeatured`, `soldBy`, `price`) from `amzProductDetail` and the [Follow Seller API](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI).
- **What happened:** On `amz_us`, Harbor Goods takes `isFeatured` at `$24.99` while Northline Home stays listed at `$29.99`.
- **Next step:** Compare your price, shipping speed, and seller metrics with the new featured row before you match or hold. Set `our_seller` when you want this worded as a Buy Box loss.

### 2. Competitor price drop and strikethrough price

<p align="center">
  <img alt="Before and after diagram: Thames Lighting drops price from £34.99 to £27.50 with a List Price of £39.99 on amz_uk." src="assets/case-price-drop.png" width="100%">
</p>

- **Watched:** `price` and `strikethroughPrice` (`List Price`, `UVP`, `Statt`) from `amzProductDetail`.
- **What happened:** On `amz_uk`, Thames Lighting stays featured while the price falls from `£34.99` to `£27.50` and a `List Price £39.99` appears.
- **Next step:** Check whether the drop is the featured offer or one follow-seller row, and read `strikethroughPrice` before you treat it as a lasting cut.

### 3. New hijacker / follow seller appears

<p align="center">
  <img alt="Before and after diagram: Nordlicht Markt appears at 21,99€ on amz_de as a non-featured New offer." src="assets/case-new-seller.png" width="100%">
</p>

- **Watched:** Follow-seller identities (`soldBy`, `options`, `shipsFrom`) and each row's price.
- **What happened:** On `amz_de`, Nordlicht Markt lands at `21,99€` (New) and undercuts Beispiel Handel (`24,99€`) without taking `isFeatured`.
- **Next step:** Read condition, shipping, and fulfillment before you react. A cheaper offer does not always win the Buy Box.

### 4. Best Sellers Rank (BSR) slips

<p align="center">
  <img alt="Before and after diagram: Electronics BSR slips from #1,240 to #4,890 on amz_jp." src="assets/case-bsr.png" width="100%">
</p>

- **Watched:** `bestSellersRankItems[].text`, with `bestSellersRank` as the fallback.
- **What happened:** On `amz_jp`, the Electronics rank moves from `#1,240` to `#4,890` (a larger number is a worse rank) while price and seller stay put.
- **Next step:** Confirm the category, then look at recent reviews before you change ads. Keep `zipcode` the same across runs so delivery text stays comparable.

### 5. Negative reviews spike

<p align="center">
  <img alt="Before and after diagram: 1-star share jumps from 4% to 11% on amz_es with two new low-star review IDs." src="assets/case-reviews.png" width="100%">
</p>

- **Watched:** `ratingDistribution`, `star`, `rating`, and, when reviews are on, new `reviewId`s from the [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`).
- **What happened:** On `amz_es`, the 1-star share jumps from `4%` to `11%` (default threshold: `+5` percentage points), star moves `4.5 → 4.2`, and two low-star reviews appear.
- **Next step:** Read the new 1-star and 2-star reviews before you edit the listing or reply in public. The distribution spike shows up even with `amzReviewV2` off. Turning it on adds review ids, titles, and dates.

### Example CLI and report

<p align="center">
  <img alt="Terminal output of python -m amazon_competitor_monitor demo." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Summary cards rendered from the demo command." src="assets/screenshot-report.png" width="100%">
</p>

The full sample is [`examples/sample-report.md`](examples/sample-report.md). Regenerate it with `PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md`.

---

## Watchlist Configuration {#watchlist-configuration}

`config/watchlist.example.json` is the schema. Secrets do not belong in the watch list. The loader rejects API keys, tokens, webhook URLs, and passwords in that JSON, including Feishu, WeCom, and Apprise values. Keep them in `.env` or in GitHub Actions secrets.

Each target has `id`, `asin` (10 letters or digits), `site`, an optional `zipcode`, and an optional `our_seller` (matched to `soldBy` and the product-detail `seller`). Switches cover product detail, follow seller, reviews, keyword, and Best Sellers. Reviews default off (`page_count` 1–10, `filter_by_star` such as `critical` or `one_star`). Keyword and Best Sellers stay off until enabled, and then each needs `content` or a `url`.

Thresholds sit beside the targets: `negative_review_percentage_points` (default `5`) and `new_critical_reviews` (default `2`).

Snapshots go to `data/monitor.sqlite3` and `data/snapshots/` (both gitignored).

---

## Alerts & Channels {#alerts--channels}

Nothing goes out when nothing changed. You can turn on one channel or several. If `config/notify.json` is absent, a channel turns on when its environment variables are set. Copy `config/notify.example.json` to `config/notify.json` for an explicit list. In that file, `enabled: false` stays off even if the environment variable is set. The file names variables such as `url_env` and `password_env`. The loader rejects a raw URL or password there.

Alert body text is English, matching the CLI report.

| Channel | Environment variables | Payload and notes |
| --- | --- | --- |
| **Webhook / Slack** | `WEBHOOK_URL` | JSON with plain-language `text` (Slack-ready), a flat `changes` list, and grouped `alerts` (`watched`, `fields`, `summary`, `suggestions`). |
| **Email (SMTP)** | `SMTP_HOST`, `SMTP_FROM`, `SMTP_TO` (usually also `SMTP_USERNAME` and `SMTP_PASSWORD`) | The same plain-language alert. Port defaults to `587` with STARTTLS. For implicit TLS, often on `465`, set `SMTP_SSL=true` and `SMTP_STARTTLS=false`. If SMTP is only half-configured, the run stops before any API fetch. |
| **Feishu / Lark** | `FEISHU_WEBHOOK_URL` (optional `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`) | Custom-bot text. In `notify.json`, `lark` is an alias of `feishu`. This repo caps the body at 15,000 bytes as a safety cap, not an official Feishu limit. The full text stays on stdout and in the webhook JSON. |
| **WeCom (企业微信)** | `WECOM_WEBHOOK_URL` (optional `WECOM_MENTIONED` userids or `@all`) | Group-bot text, kept within the 2048-byte limit. In `notify.json`, `wechat_work` is an alias of `wecom`. |
| **Apprise** | `APPRISE_URLS` | Optional bridge for Discord, Telegram, Teams, PagerDuty, and other URLs Apprise already supports. Install with `pip install -e '.[apprise]'`. |

Personal WeChat is not a channel here. There is no official personal-WeChat API to call. Use a WeCom group bot, a webhook bridge you already run, or Apprise.

If one channel fails, the others are still attempted and the process exits non-zero. The snapshot is already stored, so that change is not detected again on the next run.

### Custom notification plugins

Register a channel without touching the diff. Put a module on `PYTHONPATH` and list it in `NOTIFY_PLUGINS` (comma-separated):

```python
from amazon_competitor_monitor.notify import register_channel

class CrmChannel:
    name = "crm"

    def __init__(self, token: str):
        self.token = token

    def send(self, message):
        body = message.text()
        payload = message.to_payload()
        # POST payload to your CRM. Do not log the token.

def build(spec, environ):
    name = spec["token_env"]
    token = str(environ.get(name) or "").strip()
    if not token:
        raise ValueError(f"{name} is empty.")
    return CrmChannel(token)

register_channel("crm", build)
```

```json
{ "type": "crm", "enabled": true, "token_env": "CRM_TOKEN" }
```

---

## API Endpoints & Architecture {#api-endpoints--architecture}

<p align="center">
  <img alt="Architecture diagram of the reference monitor." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Flowchart of one scheduled pass." src="assets/flowchart.png" width="100%">
</p>

**Base URL:** `https://scrapeapi.pangolinfo.com` · **Auth header:** `Authorization: Bearer <token>`

| Job | Endpoint | Parser | Documented JSON credits |
| --- | --- | --- | --- |
| Product detail | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Follow sellers | `POST /api/v1/scrape/follow-seller` | response `parserType` `amzFollowSeller` | 1 |
| Reviews *(optional)* | `POST /api/v1/scrape` | `amzReviewV2` | 5 in the overview; 5 per page when `pageCount` is set |
| Keyword *(optional)* | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Best Sellers *(optional)* | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

The follow-seller request does not send `parserName`. It sends `bizContext.asin` plus `site`, or `follow_seller_url` when you supply a site URL. It does not send a `/dp/` product URL. Product detail sends `parserName` `amzProductDetail` with `format: "json"`, using `site` and the ASIN in `content`, or a `url` you supply.

Reconcile every charge with `pointCost` on the response. Plan prices stay on the [billing page](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans).

**Marketplaces (13):** `amz_us`, `amz_uk`, `amz_de`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`. Example ZIP codes from the docs, not a closed set: `10041` (US), `W1S 3AS` (UK), `80331` (DE), `100-0004` (JP), `28001` (ES), `03001-000` (BR).

**Errors:** `9204` (ASIN not on that marketplace) and `9206` (redirect) are recorded and not retried. A failed section is not diffed as if the listing had gone empty. `9200` (timeout) and a dropped connection are retried once. `1004` (invalid token) and `2001` (out of credits), along with the other account-level codes in the client, stop the run.

**Stored fields:** Product detail keeps `asin`, `title`, `price`, `strikethroughPrice`, `star`, `rating`, `brand`, `seller`, `shipper`, `delivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution`, `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems`. Follow-seller rows keep `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured` (`isFeatured` may be omitted when the row is not featured). Reviews keep `reviewId`, `star`, `title`, `date`, `purchased`. Review body and author are left out on purpose.

This runner makes synchronous calls, which fits a scheduled watch list. For 100+ concurrent requests, Pangolinfo documents an [Async API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI). Keyword and Best Sellers checks cover the single page one call returns. They do not walk `nextPage`. See [keyword search](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search) and [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers).

```bash
curl -X POST "https://scrapeapi.pangolinfo.com/api/v1/scrape" \
  -H "Authorization: Bearer $PANGOLINFO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "site": "amz_us",
    "content": "B0EXAMPLE1",
    "parserName": "amzProductDetail",
    "format": "json",
    "bizContext": {"zipcode": "10041"}
  }'
```

`B0EXAMPLE1` is a fixture id from this repo, not a live ASIN.

---

## Self-Hosted Repo vs. AMZ Data Tracker {#self-hosted-repo-vs-amz-data-tracker}

This repository is an open-source runner you operate yourself. When the team wants a hosted workspace with history, charts, shared watch lists, and Excel or JSON export, that product is **AMZ Data Tracker**. It shares billing plans with the Scraper API.

| | This repository | AMZ Data Tracker |
| --- | --- | --- |
| **Where it runs** | Your machine or GitHub Actions | Hosted on Pangolinfo |
| **What you get** | Watch list, scheduled fetch, SQLite/JSON diffs, alerts into your own channels | Watch objects, scheduled tasks, history, team export |
| **Charts and Excel** | Build them on the snapshot files if you need them | Built in |
| **Credits** | Scraper API `pointCost` (product detail and follow seller are each documented at 1 credit) | 1.5 credits per page, per the Tracker FAQ |

**Tracker and skills:** [Beginner guide (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) · [Watch list (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement) · [Tasks (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement) · [FAQ (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq) · [Shared plans (EN)](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) · [Daily Competitor Radar (EN)](https://docs.pangolinfo.com/en-help-center/skills) · [Skills (ZH)](https://docs.pangolinfo.com/cn-help-center/skills)

---

## FAQ {#faq}

<details>
<summary>Why not use changedetection.io or another HTML watcher for Amazon price tracking?</summary>
<p>Those tools diff page markup, so ads, carousels, and ZIP-specific delivery banners land in the same alert as the price. They also do not give you follow-seller rows or the <code>isFeatured</code> flag, and you keep the proxies and the selectors. This monitor sends an ASIN and a <code>site</code> code to Pangolinfo and reads JSON.</p>
</details>

<details>
<summary>How do I monitor Amazon Buy Box changes and listing hijackers?</summary>
<p>Turn on follow seller in <code>config/watchlist.json</code> and set <code>our_seller</code> to your store name. The monitor watches <code>isFeatured</code> next to the product-detail <code>seller</code>. It alerts when another seller takes the featured offer, or when a new hijacker (follow seller) shows up on the ASIN.</p>
</details>

<details>
<summary>Which Amazon marketplaces are supported?</summary>
<p>The 13 codes documented for these calls: <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code>, and <code>amz_br</code>. Pass a <code>zipcode</code> that matches the marketplace when you want stable delivery text.</p>
</details>

<details>
<summary>How many API credits does each scheduled check cost?</summary>
<p>Product detail and follow seller are each documented at 1 credit for JSON, so a successful pair is 2 credits per ASIN before optional calls. Reviews are 5 in the API overview, and 5 per page when <code>pageCount</code> is set. Keyword and Best Sellers are 1 each. Reconcile the charge with <code>pointCost</code> on the response. The Free plan is documented at 60 credits.</p>
</details>

<details>
<summary>Can it send alerts to Slack, Feishu, WeCom, or personal WeChat?</summary>
<p>Slack works through <code>WEBHOOK_URL</code>. Email, Feishu/Lark, a WeCom group bot, and Apprise (Discord, Telegram, Teams, and others) are the other built-in paths. Personal WeChat has no official API here. Use a WeCom group bot, a webhook bridge you already run, or Apprise.</p>
</details>

<details>
<summary>Should I use this GitHub repo or AMZ Data Tracker?</summary>
<p>Use this repo when you want a Python job on your own schedule, with snapshots on disk and alerts in your own inbox or chat. Use AMZ Data Tracker when the team wants the hosted workspace, history, charts, and Excel or JSON export.</p>
</details>

---

## Related Projects {#related-projects}

| Project | Description |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Official Scraper API examples and the open keyword-page parser |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Follow-seller API examples |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | MCP server for Amazon review research |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | MCP bridge for Pangolinfo Amazon tools |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Voice-of-customer skill built on review collection |
| [pangolinfo.com](https://www.pangolinfo.com) · [API docs](https://docs.pangolinfo.com) · [llms.txt](https://docs.pangolinfo.com/llms.txt) | Official site, API reference, and the docs index for agents |

## License {#license}

[MIT](LICENSE) © 2026 PANGOLIN INFO TECH PTE. LTD.
