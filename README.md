<!--
Amazon competitor monitoring, price tracking, Buy Box, featured offer, follow seller, Best Sellers Rank, BSR, negative reviews, strikethrough price, ASIN structured data versus HTML page watching, price drop alert, Pangolinfo, amazon.com, amazon.co.uk
-->

<p align="center">
  <b>English</b> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">Amazon Competitor Monitor</h1>

<p align="center">Scheduled ASIN checks on Pangolinfo's API. When a price, offer, rank, or review field moves, you get a short summary and a suggested next step.</p>

<p align="center">
  <a href="#why-page-watchers-fall-short">Why</a> ·
  <a href="#what-this-repository-is">Scope</a> ·
  <a href="#how-the-approaches-differ">Comparison</a> ·
  <a href="#endpoints-and-fields">APIs</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#run-it">Run</a> ·
  <a href="#alerts">Alerts</a> ·
  <a href="#case-studies">Cases</a> ·
  <a href="#this-repo-and-amz-data-tracker">Tracker</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub Actions test status" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Sellers looking up Amazon competitor monitoring usually want a few plain answers. Did someone cut the price. Did you lose the featured offer, the row people call the Buy Box. Did a new follow seller land on the ASIN. Did Best Sellers Rank get worse. Did 1-star and 2-star reviews jump.

Pointing a generic page watcher at an Amazon product URL is a poor fit for that. A tool such as [changedetection.io](https://github.com/dgtlmoon/changedetection.io) watches HTML. You take on the proxy, the selector, and the anti-bot work yourself, and it can still fall over the next time the layout moves. The alert only means the page changed. That might be a carousel, a recommendation row, or delivery text for a different postal code.

This repository does that job instead. It uses [Pangolinfo](https://www.pangolinfo.com/)'s API to return price, strikethrough price, stock, star rating, seller, Best Sellers Rank, follow-seller offers, and reviews for an ASIN. On a schedule it fetches those fields for the targets you configured, stores them, and compares them with the last snapshot. When a field changes it writes a short summary, sends an alert on the channels you turned on, and adds a suggested next step for that kind of change. It does not download Amazon HTML. You run it yourself. It is not a hosted product, and it does not replace [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide).

<p align="center">
  <img alt="Diagram of an Amazon competitor check. A watch list of an example ASIN, site code, ZIP code, and seller name is sent to Pangolinfo at scrapeapi.pangolinfo.com. The structured API returns JSON for price, star, seller, Best Sellers Rank, follow-seller offers, and reviews. The monitor compares that with the last snapshot, writes a short summary, sends an alert on the channels you enabled, and adds a suggested next step. Nothing is sent when nothing changed. The footer says the monitor does not fetch Amazon HTML." src="assets/hero.png" width="100%">
</p>

## Why page watchers fall short

Dropping an Amazon product URL into a page watcher feels quick. Keeping it honest is the part that drags.

The product page is a rendered storefront, not a stable record. Delivery text follows the postal code. Coupons, carousels, and recommendation rows change when the offer you care about did not. When Amazon rearranges the markup, the selector is yours to fix, and the fix may not hold. Follow sellers are rows: condition, price, delivery, ships-from, sold-by, and whether that row is the featured offer. A whole-page diff does not hand you those rows.

Pangolinfo's [API overview](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) describes the other shape. Send an ASIN, a keyword, or a product URL and you get structured JSON. The same page says Pangolinfo handles proxies, page access, postal-code targeting, and parsing. You still choose the ASIN and read the result. The request stays `amzProductDetail`, or the follow-seller endpoint, when the HTML moves.

That is the practical difference on the three things sellers ask about:

- **Efficiency.** Each check is a documented JSON call. Product detail and follow seller are each listed at 1 credit for JSON. You do not download a full product document and pull the price back out of a CSS selector. Another competitor is another ASIN on the same request shape.
- **Reliability.** Responses carry `code`, `message`, and `pointCost`. `9204` means the ASIN is not on that marketplace, so retrying it blindly will not help. `9206` means the ASIN redirected. This runner does not follow the destination by itself. `9200` is a timeout and is retried once. A green "page changed" alert has no equivalent of those outcomes, and a block page can look like a content change.
- **Scale.** The product-detail, follow-seller, keyword, and Best Sellers references document the same 13 marketplace codes, from `amz_us` and `amz_uk` through `amz_jp`, `amz_de`, `amz_es`, and `amz_br`. The [async API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) is the documented callback path for high-concurrency work. The docs' index describes it for workloads with 100+ concurrent requests per account. This repository runs the synchronous calls, which fits a scheduled watch list. It is not that hosted fleet.

<p align="center">
  <img alt="Comparison of a generic HTML page watcher and this ASIN monitor. The HTML column points at a product page URL and reacts to markup, banners, and layout. You keep the selectors and the proxies. The API column points at an ASIN plus a site code and compares price, stock, seller, Best Sellers Rank, and follow-seller rows including isFeatured. After a change, the HTML side gives you a hash if you wired an alert. This monitor gives a summary, the fields that moved, and a suggested next step. The footer says there is no speed score and no uptime percentage." src="assets/comparison.png" width="100%">
</p>

## What this repository is

This is the open reference implementation: a watch list, the official API, SQLite and JSON snapshots, field-level diffs, alerts on channels you configure, and a GitHub Action. It is MIT licensed. It runs on your machine or in Actions.

It is not a hosted product, and it does not replace AMZ Data Tracker. Shared watch lists, task history, charts, and Excel or JSON export live in that product. English billing docs describe the plans as shared by the Scraper API and AMZ Data Tracker. An English beginner guide for Tracker was not present when this README was written. The Chinese guides below are the ones that resolved.

You bring a Pangolinfo token. The console is [tool.pangolinfo.com](https://tool.pangolinfo.com/). The token also comes from `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. The auth guide describes it as a long-lived Bearer credential. The [billing rules](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) document a Free plan of 60 credits. Product-detail JSON and follow seller are each documented at 1 credit per request, so a successful pair is 2 credits before optional reviews, keyword, or Best Sellers. Reconcile that with `pointCost` on the response. Plan prices stay on the billing page so this README does not freeze them.

## How the approaches differ

| | HTML page watcher | This monitor |
| --- | --- | --- |
| You configure | A URL, and often a CSS selector or browser step | An ASIN, a documented `site` code, and an optional ZIP code |
| The alert means | The watched markup changed | A documented field changed: price, strikethrough price, stock, star, rating count, seller, Best Sellers Rank, follow-seller offers, review mix |
| Parsing and proxies | Yours to keep current, and the selector can still break | Pangolinfo's, as described in the API overview. You still choose the targets and read the alert |
| Featured offer | Whatever text your selector still matches | `isFeatured` on a follow-seller row. Sellers usually call that row the Buy Box |
| The next ASIN | Another page adapter | The same `parserName` and endpoint |
| Failure you can branch on | A timeout or a hash change, including block pages | `code` values such as `9200`, `9204`, and `9206` |
| After a change | Whatever notification you bolted on | A summary, the fields that moved, and a suggested next step, sent to the channels you enabled |
| History, charts, team export | Whatever you build | AMZ Data Tracker for the hosted workflow. This repo stores the snapshots from the runs you execute |

## Endpoints and fields

Base URL: `https://scrapeapi.pangolinfo.com`. Header: `Authorization: Bearer <token>` and `Content-Type: application/json`.

| Job | Request | Parser | Documented JSON credits |
| --- | --- | --- | --- |
| Product detail | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Follow sellers | `POST /api/v1/scrape/follow-seller` | response `parserType` example `amzFollowSeller` | 1 |
| Reviews, optional | `POST /api/v1/scrape` | `amzReviewV2` | 5 in the overview; the review page also says 5 per page when `pageCount` is set |
| Keyword, optional | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Best Sellers, optional | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

Product detail is called with `format: "json"`. Pass `site` plus `content` (the ASIN), or pass your own `url`. `bizContext.zipcode` is optional and must match the marketplace. The reference lists example ZIP codes such as `10041` (US), `W1S 3AS` (UK), `80331` (Germany), `100-0004` (Japan), `28001` (Spain), and `03001-000` (Brazil). Those are examples from the docs, not a closed set.

Follow seller sends `bizContext.asin` and either `site` or a site `url`. This runner uses `site` unless you set `follow_seller_url`. It does not send a `/dp/` URL to that endpoint.

Marketplace codes documented for product detail, follow seller, keyword, and Best Sellers: `amz_us`, `amz_de`, `amz_uk`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`.

Fields this runner stores from product detail, when the response includes them: `asin`, `title`, `price`, `strikethroughPrice` (`key`, `value`, optional `tip`), `star`, `rating`, `brand`, `seller` (`name`, `id`, `link`, `hasLink`), `shipper`, `delivery.deliveryTime`, `delivery.fastestDelivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution` (`star`, `percentage`), `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems` (`link`, `text`). `bestSellersRankItems` is in the official response example next to the `bestSellersRank` string.

Follow-seller rows: `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured`. The docs say `isFeatured` may be omitted when the row is not the featured offer. Sellers call that featured offer the Buy Box. The API field name in this repo stays `isFeatured`.

Review objects stored here are `reviewId`, `star`, `title`, `date`, and `purchased`. Review body, author name, and avatar are left out of the snapshot on purpose.

`9204` and `9206` are recorded and not retried. A failed section is not diffed as if the listing had gone empty. `9200` and a dropped connection are retried once. `1004` (token) and `2001` (credits), along with the other account-level codes in the client, stop the run.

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

`B0EXAMPLE1` is a fixture id from this repo, not a live ASIN. The product-detail guide's own curl uses a real-shaped `/dp/` URL. Both forms are documented. Keyword and Best Sellers docs: [keyword search](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search), [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers). A keyword or Best Sellers check in this runner covers the single page returned by one call. It does not walk `nextPage`.

## Architecture

<p align="center">
  <img alt="Architecture of the reference monitor. A JSON watch list feeds a runner that skips example targets and a missing API key. The client sends a Bearer token to scrapeapi.pangolinfo.com. Parsers are amzProductDetail, the follow-seller endpoint, amzReviewV2, amzKeyword, and amzBestSellers. Snapshots go to SQLite and JSON. A field diff produces a text report and alerts through webhook, email, Feishu, or WeCom, with a summary and a suggested next step." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Flowchart of one scheduled pass. Load the watch list and skip example targets. Exit 0 when the API key is missing, with no request. Fetch product detail and follow sellers, with optional reviews. Save a SQLite snapshot and a JSON file. If a field changed, send a summary and a suggested next step on the channels you enabled. Notes say 9204 and 9206 are not retried, 9200 is retried once, and 1004 or 2001 stops the run." src="assets/flowchart.png" width="100%">
</p>

## Run it

Python 3.11 or newer. No third-party packages on the default path. Apprise is optional and is imported only if you turn that channel on.

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` diffs the labeled fixtures and prints the same kind of summary and next step an alert would carry. It does not call the API and it does not send mail, chat, or webhooks.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Put the token in .env. Edit watchlist.json: real ASINs, example set to false.
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

If `PANGOLINFO_API_KEY` is empty, `run` exits 0 and does not call the API. Targets with `"example": true` are skipped the same way, so the shipped sample cannot spend credits by accident. `--allow-examples` overrides that and can produce a billed `9204` on a fake ASIN.

Diff two snapshot files you already have:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json
```

Tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Optional install: `pip install -e .` then `amazon-competitor-monitor demo`. Add Apprise only if you want that channel: `pip install -e '.[apprise]'`.

## Watch list

`config/watchlist.example.json` shows the shape. Secrets do not go in that file. The loader rejects `api_key`, `webhook_url`, SMTP passwords, and the chat webhook URLs. Put those in the environment. See `.env.example`.

Each target has `id`, `asin` (10 letters or digits), `site`, optional `zipcode`, optional `our_seller` (matched to `soldBy` and the product-detail seller name), and switches for product detail, follow seller, reviews, keyword, and Best Sellers. Reviews default off. `page_count` is 1 to 10. `filter_by_star` accepts the documented values, including `critical` and `one_star`. Keyword and Best Sellers need `content` or a `url` you supply.

Two thresholds live next to the targets:

- `negative_review_percentage_points` (default 5): a rise in the 1-star or 2-star bucket of `ratingDistribution`.
- `new_critical_reviews` (default 2): that many new review ids whose `star` text parses to 2 or below.

Snapshots land in `data/monitor.sqlite3` and `data/snapshots/`. `data/` is gitignored. The first successful snapshot is the baseline. It does not alert, because there is nothing to compare yet.

## Alerts

A change is a documented field moving between two successful snapshots. The alert names the ASIN you watched, lists the fields that moved, gives a short summary, and adds a suggested next step for that kind of change.

The suggestion is there so you can decide what to look at next: the featured offer you lost, a competitor price drop, a new follow seller, a worse Best Sellers Rank, a jump in low-star reviews, a stock-text change, and the other kinds the diff already emits. It is a first look. It is not an official Amazon rule, and it does not promise that matching a price or answering a review will work.

Nothing is sent when nothing changed. `demo` never sends. Tests use fake transports and labeled fixtures. The GitHub Action does not send unless you add secrets, and it still exits 0 without calling the API when the key or `config/watchlist.json` is missing.

You can turn on one channel or several at once. Secrets stay in the environment or in GitHub Actions secrets, not in the repo.

If `config/notify.json` is absent, a channel turns on when its variables are set. `WEBHOOK_URL` alone still works, same as the earlier single-webhook behavior. Copy `config/notify.example.json` to `config/notify.json` when you want an explicit list. In that file, `enabled: false` stays off even if the environment variable is set. The file names the variables (`url_env`, `password_env`, and the others). It does not hold the secret. The loader rejects a raw URL or password in the file.

| Channel | What you set | What gets sent |
| --- | --- | --- |
| Webhook | `WEBHOOK_URL` | JSON. `text` is plain language, so a Slack incoming webhook can show it. `changes` is the flat field list. `alerts` groups each ASIN with `watched`, `fields`, `summary`, and `suggestions` for a CRM or your own endpoint. |
| Email | `SMTP_HOST`, `SMTP_FROM`, `SMTP_TO`. Usually also `SMTP_USERNAME` and `SMTP_PASSWORD` | The same plain-language alert. Port defaults to 587 with STARTTLS. Set `SMTP_SSL=true` for implicit TLS, often on port 465, and set `SMTP_STARTTLS=false`. A half-set SMTP block stops the run before any fetch. |
| Feishu or Lark | `FEISHU_WEBHOOK_URL` | Custom-bot text. Optional `FEISHU_WEBHOOK_SECRET` when the bot checks a signature. Optional `FEISHU_KEYWORD` when the bot requires a keyword in the text. Feishu and Lark use the same payload. Paste the hook URL the bot gave you. In `notify.json` the type `lark` is an alias of `feishu`, and `wechat_work` is an alias of `wecom`. |
| WeCom (企业微信) | `WECOM_WEBHOOK_URL` | Group-bot text. Optional `WECOM_MENTIONED` is a comma-separated userid list, or `@all`. Leave it empty if you do not want to ping the room. |
| Apprise | `APPRISE_URLS` | Optional escape hatch for Discord, Telegram, Microsoft Teams, PagerDuty, and other URLs Apprise already supports. Install with `pip install 'amazon-competitor-monitor[apprise]'`. Left unset, the default run does not import it. |

Personal WeChat is not a channel in this repo. There is no official personal-WeChat or official-account API implemented here. The realistic options are a WeCom group bot, the generic webhook pointed at a bridge you already run, or an Apprise URL for a notifier you already use.

Chat bodies are shortened if they would blow the bot limit. WeCom text stays within 2048 bytes. The stdout report and the webhook JSON keep the full alert.

If one channel fails, the others are still attempted. The process then exits non-zero. The snapshot is already stored, so that same change is not detected again on the next run. Fix the channel and do not expect an automatic replay.

Add another channel without rewriting the diff. Put a module on `PYTHONPATH` that registers itself, and name it in `NOTIFY_PLUGINS` (comma-separated). The CLI imports those modules before it builds the channel list.

```python
from amazon_competitor_monitor.notify import register_channel

class CrmChannel:
    name = "crm"

    def __init__(self, token: str):
        self.token = token

    def send(self, message):
        body = message.text()
        payload = message.to_payload()
        # POST payload to the CRM you operate. Do not log the token.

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

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) runs the unit tests. It does not call the API and it does not send alerts.

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) is scheduled at 06:00 UTC and can be run by hand. It exits 0 without calling the API when the `PANGOLINFO_API_KEY` secret is missing, and when `config/watchlist.json` is missing. Add the secret, and add a watch list on the runner. The example file in git stays `example: true` and is not the file the Action loads.

Optional secrets, all empty by default: `WEBHOOK_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`, `SMTP_STARTTLS`, `SMTP_SSL`, `FEISHU_WEBHOOK_URL`, `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`, `WECOM_WEBHOOK_URL`, `WECOM_MENTIONED`, `APPRISE_URLS`, `NOTIFY_PLUGINS`. Apprise is installed in the job only when `APPRISE_URLS` is set. An empty secret leaves that channel off.

## Case studies

Every figure below is an **example fixture** in [`examples/fixtures`](examples/fixtures/cases). Seller names and ASINs such as `B0EXAMPLE1` are made up for the diff tests. They are not live listings and not performance claims.

### Featured offer lost to a follow seller

<p align="center">
  <img alt="Before and after diagram for an example US listing. Before, Northline Home is the featured offer at $29.99. After, Harbor Goods is the featured offer at $24.99 while Northline Home remains listed at $29.99. The note says a seller might compare price and delivery with the offer that is now featured, then decide whether to match, change shipping, or leave it. Fixture data, not a live Amazon listing." src="assets/case-featured-offer.png" width="100%">
</p>

**What is watched.** Your seller name on the ASIN, the product-detail `seller` and `price`, and follow-seller rows, especially `isFeatured`, `soldBy`, and `price`.

**API and repos.** Product detail (`amzProductDetail`) and [Follow Seller](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI). Related code: [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) and [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**What the example shows.** On `amz_us`, the featured row moves from Northline Home at $29.99 to Harbor Goods at $24.99. Northline Home is still on the offer list at $29.99. The product-detail seller and price move with the featured offer.

**What a seller might do next.** Compare your price, delivery, and seller record with the row that now has `isFeatured`. Then decide whether to match the price, change shipping, or leave it. Matching does not guarantee the featured offer comes back. There is no separate Buy Box field. `isFeatured` is the flag you can branch on. Set `our_seller` when you want the alert worded as a loss rather than a generic seller change.

### A competitor cuts price

<p align="center">
  <img alt="Before and after diagram for an example UK listing on amz_uk. Thames Lighting stays the featured seller while the price falls from £34.99 to £27.50 and a List Price of £39.99 appears in strikethroughPrice. Fixture data, not a live result." src="assets/case-price-drop.png" width="100%">
</p>

**What is watched.** `price` and `strikethroughPrice` on product detail, plus the same seller's follow-seller row so you can see the offer price move with the listing.

**API and repos.** `amzProductDetail`. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api). [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) if an agent should call the same product-detail parser through MCP.

**What the example shows.** On `amz_uk`, Thames Lighting stays featured. Price falls from £34.99 to £27.50. `strikethroughPrice` goes from empty to `List Price £39.99`. The key `List Price` is the English label in the field description (the docs also name UVP and Statt).

**What a seller might do next.** See whether the drop is the featured offer, a strikethrough change, or one follow-seller row. Decide to hold, match, or wait for the next run. Do not describe the gap as a discount until you have read `strikethroughPrice` beside the current price.

### A new follow seller appears

<p align="center">
  <img alt="Before and after diagram for an example German listing on amz_de. Before, only Beispiel Handel is listed at 24,99€ and is featured. After, Nordlicht Markt appears at 21,99€ with condition New and is not the featured offer. Fixture data." src="assets/case-new-seller.png" width="100%">
</p>

**What is watched.** The set of follow-seller identities (`soldBy`, `options`, `shipsFrom`) and each row's `price`.

**API and repos.** Follow Seller API. [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**What the example shows.** On `amz_de`, Beispiel Handel stays featured at 24,99€. Nordlicht Markt appears at 21,99€, condition New, and is not featured.

**What a seller might do next.** Read that row's price, condition, and shipping. A cheaper offer can sit on the ASIN without taking `isFeatured`. Decide from the row, not just from the fact that a new seller appeared.

### Best Sellers Rank slips

<p align="center">
  <img alt="Before and after diagram for an example Japan listing on amz_jp. bestSellersRankItems moves from #1,240 in Electronics to #4,890 in Electronics. The price stays ￥2,480 and the seller stays the same. The note says a larger rank number is a worse rank. Fixture data." src="assets/case-bsr.png" width="100%">
</p>

**What is watched.** `bestSellersRankItems[].text` (and `bestSellersRank` when the item list is absent). Rank text in a live response is whatever the parser returns for that marketplace. This fixture uses English example wording.

**API and repos.** `amzProductDetail`. Optional `amzBestSellers` if you also want the ASIN's place on one Best Sellers page you name. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api), [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp).

**What the example shows.** On `amz_jp`, the Electronics line moves from #1,240 to #4,890. A larger number is a worse rank. Price and seller are unchanged in the fixture, so the alert is the rank rather than a price cut.

**What a seller might do next.** Confirm the category in `bestSellersRankItems`, then look at price and recent reviews before you change ads. This snapshot does not say why the rank moved. Keep the ZIP code stable across runs you compare, because delivery text is postal-code sensitive.

### Negative reviews jump

<p align="center">
  <img alt="Before and after diagram for an example Spain listing on amz_es. Star moves from 4.5 to 4.2, the 1-star share in ratingDistribution moves from 4 percent to 11 percent, and two example review ids REXAMPLE001 and REXAMPLE002 appear at 1.0 and 2.0 stars. Fixture data, not real reviews." src="assets/case-reviews.png" width="100%">
</p>

**What is watched.** `ratingDistribution` on product detail, the `star` and `rating` strings, and, when reviews are enabled, new `reviewId`s from `amzReviewV2`.

**API and repos.** Product detail for the distribution. [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`) for the review rows. [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) and [voc-insight](https://github.com/pangolinfo/voc-insight) when the next step is voice-of-customer work rather than another price diff.

**What the example shows.** On `amz_es`, the 1-star share rises from 4% to 11% (the default alert is a rise of 5 points or more). Star moves from 4.5 to 4.2. Rating count moves from (320) to (328). Two new fixture reviews, `REXAMPLE001` and `REXAMPLE002`, parse as 1-star and 2-star. Titles in the fixture are placeholders.

**What a seller might do next.** Read the recent 1-star and 2-star reviews before you edit the listing or reply in public. The distribution spike is visible even when the review call is left off. Turning the review call on adds ids, titles, and dates, at the documented review credit cost. The suggestion is not a policy judgment, and it does not mean a review will be removed.

The same five checks use `site` `amz_br` and a ZIP such as `03001-000` when the storefront is amazon.com.br. The field names do not change by marketplace.

## Example output

<p align="center">
  <img alt="Terminal screenshot of python -m amazon_competitor_monitor demo. The report is labeled example fixture data, not a live Amazon result, and lists changes across five example ASINs: a featured offer move on amz_us, a price drop on amz_uk, a new follow seller on amz_de, a worse Best Sellers Rank on amz_jp, and a 1-star review spike on amz_es. Each change has a Next line with a suggested handling step. Nothing was sent." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Summary cards rendered from the same demo command, labeled fixture data. Five example ASINs show a featured-offer move, a UK price drop with a new list price, a new German follow seller, a worse Electronics rank, and a rise in the 1-star share plus two low-star review ids." src="assets/screenshot-report.png" width="100%">
</p>

The text file is [`examples/sample-report.md`](examples/sample-report.md). Regenerating it:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## This repo and AMZ Data Tracker

| | This repository | AMZ Data Tracker |
| --- | --- | --- |
| What it is | Open runner you execute | Hosted product on the Pangolinfo account |
| You get | Watch list, scheduled fetch, snapshots, field diffs, alerts into your own email, chat, or webhook | Watch objects, tracker tasks, history, export |
| Charts and a shared team workspace | Build them on the snapshot files if you need them | Part of the product. The Chinese guide describes Excel and JSON export, and history on the tracker detail page |
| Credits | Scraper API `pointCost` | The Tracker FAQ documents 1.5 credits per page |

Guides that resolved when this file was written:

- [新手指南](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [关注对象](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [任务管理](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [常见问题](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [English plans shared by the API and Tracker](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar skill](https://docs.pangolinfo.com/en-help-center/skills) and the [Chinese skills page](https://docs.pangolinfo.com/cn-help-center/skills)

## FAQ

<details>
<summary>What is Amazon competitor monitoring with Pangolinfo?</summary>

<p>It is a scheduled check of competitor ASINs through structured fields: price, strikethrough price, stock, star rating, seller, Best Sellers Rank, follow-seller offers, and reviews. Pangolinfo returns those fields as JSON from an ASIN. This repository stores them, compares them with the last snapshot, summarizes what moved, sends an alert, and adds a suggested next step.</p>
</details>

<details>
<summary>Why not use changedetection.io or another website change detector?</summary>

<p>Those tools watch a page. Amazon competitor questions are about offers and fields. A page diff mixes layout, ads, and ZIP-specific delivery in with the price, and it does not give you follow-seller rows or <code>isFeatured</code>. You also keep the proxies and the selectors, and the selector can still break. Here the watch list is ASINs, and parsing stays with the API.</p>
</details>

<details>
<summary>Should I paste an Amazon product URL into a page watcher?</summary>

<p>No. Keep Amazon product URLs out of HTML watchers. Put the ASIN and the <code>site</code> code in this watch list. If you already have a product URL, the product-detail API accepts it as the request <code>url</code>. This program still does not download that HTML itself.</p>
</details>

<details>
<summary>How is this different from scraping Amazon HTML myself?</summary>

<p>A do-it-yourself scraper owns proxies, blocking, postal-code sessions, and a parser that breaks when the markup moves. You have to do that work yourself, and it still may not hold. The official client sends a Bearer token to <code>https://scrapeapi.pangolinfo.com</code> and reads documented JSON. The overview states that proxies, page access, postal-code targeting, and parsing are handled on that side.</p>
</details>

<details>
<summary>Which endpoints does this repo call?</summary>

<p><code>POST /api/v1/scrape</code> with <code>amzProductDetail</code>, and optionally <code>amzReviewV2</code>, <code>amzKeyword</code>, and <code>amzBestSellers</code>. Follow sellers use <code>POST /api/v1/scrape/follow-seller</code>. Reviews, keyword, and Best Sellers stay off until you enable them. The reference pages are linked in the endpoints section.</p>
</details>

<details>
<summary>How do alerts get to me?</summary>

<p>Set one or more of webhook, email, Feishu or Lark, WeCom, or an optional Apprise URL. See the Alerts section. The body says what was watched, which fields changed, a short summary, and a suggestion. Nothing goes out when nothing changed, and <code>demo</code> never sends. Put the URLs and passwords in the environment, not in git.</p>
</details>

<details>
<summary>Can this post to personal WeChat?</summary>

<p>Not through an official personal-WeChat or official-account API. This repo can post to a WeCom group bot, to a generic webhook you already run, or to an Apprise URL you configure. Those are the realistic options.</p>
</details>

<details>
<summary>Do the suggestions mean Amazon will do something?</summary>

<p>No. A suggestion is a first look for the person watching the ASIN: compare the featured offer, decide whether to hold or match a price, read the new low-star reviews before you reply. It is not official policy, and it does not promise the outcome.</p>
</details>

<details>
<summary>How does it scale past a handful of ASINs?</summary>

<p>Each extra ASIN is the same request, not a new selector. Credits add up at the documented per-call rates, and <code>pointCost</code> is the charge to reconcile. This runner is synchronous and sequential, which suits a daily Action. The async API is the documented path when you need callbacks and higher concurrency. AMZ Data Tracker is the hosted place for a large shared watch list.</p>
</details>

<details>
<summary>What is the difference between this GitHub repo and AMZ Data Tracker?</summary>

<p>This repo is the open reference runner. Tracker is the product for watch objects, scheduled tracker tasks, history, and export. Use the repo to see the API and the diff, or to run your own job and alert your own inbox or chat. Use Tracker when the team needs the workspace.</p>
</details>

<details>
<summary>How do I run it locally?</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> needs no key and sends nothing. For a live run, copy <code>.env.example</code> and <code>config/watchlist.example.json</code>, set the token, replace the ASINs, and set <code>example</code> to false. Add channel variables only for the alerts you want.</p>
</details>

<details>
<summary>What happens in GitHub Actions if I have not added an API key?</summary>

<p>The monitor workflow prints that the secret is missing and exits 0. It does not call the API and it does not send notifications. The same exit happens when <code>config/watchlist.json</code> is missing. The test workflow does not need a key.</p>
</details>

<details>
<summary>How do I see that the Buy Box moved?</summary>

<p>Watch <code>isFeatured</code> on follow-seller rows, and the product-detail <code>seller</code> beside it. Set <code>our_seller</code> to your seller name when you want the alert worded as a loss of the featured offer. There is no separate buy-box field in the documented response.</p>
</details>

<details>
<summary>Can I monitor amazon.com, amazon.co.uk, and other marketplaces?</summary>

<p>Yes, with the documented <code>site</code> codes: <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code>, <code>amz_br</code>. Pass a ZIP code that matches the marketplace when you need stable delivery text. The storefront host (amazon.com, amazon.co.uk, and the others) is how sellers talk about the market. The request field is <code>site</code>, unless you pass your own <code>url</code>.</p>
</details>

<details>
<summary>Where are historical charts and Excel export?</summary>

<p>In AMZ Data Tracker. This runner keeps SQLite and JSON snapshots for the jobs you run. It does not draw charts and it does not ship a spreadsheet exporter.</p>
</details>

## Related projects

| Project | What it is |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Official examples and the open keyword-page parser beside the hosted scraper API |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Follow-seller API examples |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | MCP server for Amazon review research |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | MCP bridge for Pangolinfo Amazon tools |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Voice-of-customer skill on top of review collection |
| [pangolinfo.com](https://www.pangolinfo.com) | Product site |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | API reference |
| [Docs for agents](https://docs.pangolinfo.com/llms.txt) | Index of the official docs |

## License

[MIT](LICENSE). Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

Example fixtures and screenshots in this repository are generated from those fixtures. They are not live marketplace results.
