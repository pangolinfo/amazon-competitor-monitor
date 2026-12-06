<p align="center">
  <a href="README.md">English</a> ·
  <b>简体中文</b> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">亚马逊竞品监控</h1>

<p align="center">开源的 Python 和 GitHub Actions 工具，用 Pangolinfo 的结构化 ASIN 接口盯价格、Buy Box、跟卖、BSR 和差评。</p>

<p align="center">
  <a href="#quick-start">快速开始</a> ·
  <a href="#why-structured-asin-apis-beat-html-watchers">为什么用接口</a> ·
  <a href="#what-it-detects">五种变化</a> ·
  <a href="#alerts--channels">告警</a> ·
  <a href="#api-endpoints--architecture">接口与架构</a> ·
  <a href="#self-hosted-repo-vs-amz-data-tracker">Tracker</a> ·
  <a href="#faq">常见问题</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT 许可证" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub Actions 测试状态" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

做亚马逊的人，要的答案通常就五句。对手降价了没有？购物车（Buy Box，接口里的 featured offer）是不是丢了？listing 上是不是多了个跟卖（hijacker，接口叫 follow seller）？BSR 掉了没有？一星、两星是不是突然多了？

把商品链接丢给 [changedetection.io](https://github.com/dgtlmoon/changedetection.io) 这种网页监控，往往撑不久。代理、选择器、反爬都得自己动手，还不一定搞得定。轮播一换、邮编一变，告警就响，跟价格没关系。

这个仓库走结构化接口。它按计划请求 [Pangolinfo 的 Scraper API](https://www.pangolinfo.com/)，把快照存进 SQLite 和 JSON，只对比要紧的字段，再把提醒发到 Slack/webhook、邮件、飞书、企业微信或 Apprise。不抓亚马逊 HTML，默认也不装第三方包，许可证是 MIT。

<p align="center">
  <img alt="亚马逊竞品检查示意图。关注列表里是 ASIN、站点代码、邮编和卖家名，请求发到 scrapeapi.pangolinfo.com。结构化接口返回价格、星级、卖家、BSR、跟卖报价和评论的 JSON。程序跟上一次快照对比，写出短摘要，按打开的渠道发提醒，并附上一条下一步建议。没有变化就不发送。图中是示例标签，程序不会去抓亚马逊 HTML。" src="assets/hero.png" width="100%">
</p>

---

## 快速开始 {#quick-start}

需要 **Python 3.11+**。默认路径不装第三方包（Apprise 是可选的）。

### 1. 先跑离线演示

用本地夹具数据看 diff 和告警长什么样。不调接口，也不发通知：

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

### 2. 跑一次真实检查

令牌在 [tool.pangolinfo.com](https://tool.pangolinfo.com/) 拿，也可以 `POST https://scrapeapi.pangolinfo.com/api/v1/auth`。[免费套餐](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)文档写的是 60 积点。每次扣多少，以响应里的 `pointCost` 为准。

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# 把 PANGOLINFO_API_KEY 写进 .env
# 改 config/watchlist.json：换成真实 ASIN，并把 "example" 设为 false
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

> **默认很保守：** `PANGOLINFO_API_KEY` 是空的话，`run` 直接以 `0` 退出，不会打接口。`"example": true` 的目标会被跳过，仓库里的样例不会扣积点（要用 `--allow-examples` 才覆盖）。第一次成功的快照只当基线，不会告警。

### 3. 对比快照，或跑测试

```bash
# 对比两份本地快照
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json

# 跑单元测试
PYTHONPATH=src python -m unittest discover -s tests -v
```

想装成命令的话：`pip install -e .`。要用 Apprise 再加 `pip install -e '.[apprise]'`。

### 4. 用 GitHub Actions 定时跑

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) 每天 `06:00 UTC` 跑一次，也可以手动触发。在仓库设置里加上 `PANGOLINFO_API_KEY` 和要用的通知密钥。任务读的是 `config/watchlist.json`。这个路径写在 `.gitignore` 里，仓库里提交的样例一直是 `"example": true`，并不是 Action 会去跑的那份文件。密钥或 `config/watchlist.json` 缺了，工作流就以 `0` 退出，不会打接口。只有设置了 `APPRISE_URLS`，任务里才会安装 Apprise。

可选的 Actions 密钥：`WEBHOOK_URL`、`SMTP_HOST`、`SMTP_PORT`、`SMTP_USERNAME`、`SMTP_PASSWORD`、`SMTP_FROM`、`SMTP_TO`、`SMTP_STARTTLS`、`SMTP_SSL`、`FEISHU_WEBHOOK_URL`、`FEISHU_WEBHOOK_SECRET`、`FEISHU_KEYWORD`、`WECOM_WEBHOOK_URL`、`WECOM_MENTIONED`、`APPRISE_URLS`、`NOTIFY_PLUGINS`。

---

## 为什么结构化 ASIN 接口比盯 HTML 更合适 {#why-structured-asin-apis-beat-html-watchers}

亚马逊商品页是一块会动的店面，不是一份稳定档案。配送文案跟着邮编走，轮播一直在转。跟卖是一行一行的报价（`condition`、`price`、`shipsFrom`、`soldBy`、`isFeatured`），整页 HTML diff 拆不出这些行。

用 Pangolinfo 的 [Amazon Scraper API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview)，代理、反爬、邮编和页面解析都在接口那一侧。你交 ASIN 和站点代码，拿回来的是同一套 JSON。

<p align="center">
  <img alt="通用 HTML 网页监控和这个 ASIN 监控的对比。" src="assets/comparison.png" width="100%">
</p>

| | 通用 HTML 监控（例如 changedetection.io） | 本仓库 |
| --- | --- | --- |
| **怎么配** | 商品 URL，再加容易碎的 CSS 选择器或浏览器步骤 | ASIN、`site`（如 `amz_us`），邮编可选 |
| **告警在说什么** | 页面标记变了（常常是广告、横幅或版式） | 某个字段变了：价格、划线价、库存、Buy Box、跟卖 / hijacker、BSR、评论 |
| **代理和解析** | 自己维护，亚马逊一改版就断 | 由 Pangolinfo 的接口处理 |
| **Buy Box** | 选择器还能匹配到的那段文字 | 跟卖行上的 `isFeatured`。没有单独的 Buy Box 字段 |
| **能分支处理的失败** | 超时，或者一个可能算上拦截页的哈希 | `9200` 超时、`9204` 找不到、`9206` 跳转 |
| **再加一个 ASIN** | 再写一套页面适配，代理也更重 | 13 个亚马逊站点共用同一种 JSON 请求 |
| **变化之后** | 一份原始 diff 或一个哈希 | 短摘要、变了的字段，以及一条下一步建议 |

---

## 它盯的五件事：价格、Buy Box、跟卖、BSR、差评 {#what-it-detects}

下面的图和例子都来自 [`examples/fixtures/cases`](examples/fixtures/cases) 里的本地夹具（例如 `B0EXAMPLE1`），不是正在卖的 listing。下一步建议只是帮你分诊，不是亚马逊官方政策。

### 1. 购物车（featured offer）被跟卖抢走

<p align="center">
  <img alt="前后对比：amz_us 上 Northline Home 以 $29.99 丢掉 featured offer，Harbor Goods 以 $24.99 拿走。" src="assets/case-featured-offer.png" width="100%">
</p>

- **盯什么：** `amzProductDetail` 和 [Follow Seller API](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI) 里的 `seller`、`price`，以及跟卖行（`isFeatured`、`soldBy`、`price`）。
- **发生了什么：** `amz_us` 上 Harbor Goods 以 `$24.99` 拿到 `isFeatured`，Northline Home 仍以 `$29.99` 挂在列表里。
- **下一步：** 先拿你的价格、配送速度和卖家指标去对那一行，再决定跟还是不跟。想让告警明确写成购物车丢了，就填 `our_seller`。

### 2. 对手降价，划线价出现

<p align="center">
  <img alt="前后对比：amz_uk 上 Thames Lighting 从 £34.99 降到 £27.50，并出现 List Price £39.99。" src="assets/case-price-drop.png" width="100%">
</p>

- **盯什么：** `amzProductDetail` 的 `price` 和 `strikethroughPrice`（`List Price`、`UVP`、`Statt`）。
- **发生了什么：** `amz_uk` 上 Thames Lighting 还是 featured，价格从 `£34.99` 落到 `£27.50`，同时出现 `List Price £39.99`。
- **下一步：** 先看降的是 featured offer 还是某一行跟卖，读过 `strikethroughPrice` 再判断这是不是一次会留住的降价。

### 3. 新的跟卖 / hijacker 出现

<p align="center">
  <img alt="前后对比：amz_de 上 Nordlicht Markt 以 21,99€ 出现，成色 New，不是 featured offer。" src="assets/case-new-seller.png" width="100%">
</p>

- **盯什么：** 跟卖身份（`soldBy`、`options`、`shipsFrom`）和每一行的价格。
- **发生了什么：** `amz_de` 上 Nordlicht Markt 以 `21,99€`（New）上架，比 Beispiel Handel 的 `24,99€` 更低，但没有拿走 `isFeatured`。
- **下一步：** 先看成色、配送和履约，再决定动不动。更便宜的报价不一定拿得到 Buy Box。

### 4. BSR 下滑

<p align="center">
  <img alt="前后对比：amz_jp 上 Electronics 的 BSR 从 #1,240 滑到 #4,890。" src="assets/case-bsr.png" width="100%">
</p>

- **盯什么：** `bestSellersRankItems[].text`，没有这条时退回 `bestSellersRank`。
- **发生了什么：** `amz_jp` 上 Electronics 排名从 `#1,240` 变成 `#4,890`（数字越大排名越差），价格和卖家没动。
- **下一步：** 先确认类目，再看近期评论，然后才考虑改广告。对比时把 `zipcode` 固定住，配送文案才可比。

### 5. 差评抬头

<p align="center">
  <img alt="前后对比：amz_es 上一星占比从 4% 升到 11%，并出现两条新的低星评论 ID。" src="assets/case-reviews.png" width="100%">
</p>

- **盯什么：** `ratingDistribution`、`star`、`rating`；打开评论接口时，再加上 [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI)（`amzReviewV2`）里新的 `reviewId`。
- **发生了什么：** `amz_es` 上一星占比从 `4%` 升到 `11%`（默认阈值是上升 `5` 个百分点），星级 `4.5 → 4.2`，并出现两条低星评论。
- **下一步：** 先读新的一星和两星，再改 listing 或公开回复。就算关着 `amzReviewV2`，占比抬头也能看见。打开之后才会多出评论 id、标题和日期。

### 命令行和报告长什么样

<p align="center">
  <img alt="python -m amazon_competitor_monitor demo 的终端输出。" src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="同一条 demo 命令生成的摘要卡片。" src="assets/screenshot-report.png" width="100%">
</p>

全文在 [`examples/sample-report.md`](examples/sample-report.md)。重新生成：`PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md`。

---

## 关注列表怎么配 {#watchlist-configuration}

格式看 `config/watchlist.example.json`。关注列表里不要放密钥。加载器会拒绝写在这份 JSON 里的 API key、令牌、webhook 地址和密码，飞书、企业微信、Apprise 的值也一样。放到 `.env` 或 GitHub Actions 的 secrets 里。

每个目标有 `id`、`asin`（10 位字母或数字）、`site`、可选的 `zipcode`，以及可选的 `our_seller`（用来对 `soldBy` 和商品详情里的 `seller`）。开关包括商品详情、跟卖、评论、关键词和热卖榜。评论默认关着（`page_count` 为 1–10，`filter_by_star` 例如 `critical` 或 `one_star`）。关键词和热卖榜默认也关着，打开之后必须提供 `content` 或 `url`。

阈值跟目标放在一起：`negative_review_percentage_points`（默认 `5`）和 `new_critical_reviews`（默认 `2`）。

快照写到 `data/monitor.sqlite3` 和 `data/snapshots/`（都在 gitignore 里）。

---

## 告警和渠道 {#alerts--channels}

没有变化就不发。可以只开一个渠道，也可以几个一起开。没有 `config/notify.json` 时，某个渠道的环境变量齐了就会打开。想自己列清单，就把 `config/notify.example.json` 复制成 `config/notify.json`。这份文件里 `enabled: false` 就是关，环境变量设了也不发。文件里写变量名，例如 `url_env`、`password_env`。加载器会拒绝把原始 URL 或密码直接写进去。

告警正文是英文，和命令行报告用的是同一套说法。

| 渠道 | 环境变量 | 发什么 |
| --- | --- | --- |
| **Webhook / Slack** | `WEBHOOK_URL` | JSON。`text` 是可读的句子，Slack incoming webhook 能直接显示。`changes` 是摊平的字段列表。`alerts` 按 ASIN 分组，带 `watched`、`fields`、`summary`、`suggestions`。 |
| **邮件（SMTP）** | `SMTP_HOST`、`SMTP_FROM`、`SMTP_TO`（通常还有 `SMTP_USERNAME`、`SMTP_PASSWORD`） | 同一段可读告警。端口默认 `587`，走 STARTTLS。隐式 TLS 一般用 `465`，设 `SMTP_SSL=true` 并且 `SMTP_STARTTLS=false`。SMTP 只配了一半时，程序会在发起任何接口请求之前停下来。 |
| **飞书 / Lark** | `FEISHU_WEBHOOK_URL`（可选 `FEISHU_WEBHOOK_SECRET`、`FEISHU_KEYWORD`） | 自定义机器人文本。`notify.json` 里 `lark` 是 `feishu` 的别名。本仓库把飞书正文限制在 15,000 字节，这是仓库自己的安全上限，不是飞书官方限制。完整内容仍在标准输出和 webhook JSON 里。 |
| **企业微信** | `WECOM_WEBHOOK_URL`（可选 `WECOM_MENTIONED`，userid 或 `@all`） | 群机器人文本，控制在 2048 字节以内。`notify.json` 里 `wechat_work` 是 `wecom` 的别名。 |
| **Apprise** | `APPRISE_URLS` | 可选桥，用来接 Discord、Telegram、Teams、PagerDuty 等 Apprise 已经支持的地址。安装：`pip install -e '.[apprise]'`。 |

个人微信这里接不了。没有官方的个人微信接口。现实的做法是企业微信群机器人、你自己已经在跑的 webhook 桥，或者 Apprise。

某个渠道失败时，其余渠道仍会尝试，然后进程以非零退出。快照已经写好了，同一次变化下次不会再报出来。

### 自己加一个通知插件

不用改 diff。把模块放到 `PYTHONPATH`，再写进 `NOTIFY_PLUGINS`（逗号分隔）：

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

## 接口、积分和架构 {#api-endpoints--architecture}

<p align="center">
  <img alt="这个参考监控的架构图。" src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="一次定时检查的流程图。" src="assets/flowchart.png" width="100%">
</p>

**Base URL：** `https://scrapeapi.pangolinfo.com` · **请求头：** `Authorization: Bearer <token>`

| 任务 | 端点 | 解析器 | 文档中的 JSON 积点 |
| --- | --- | --- | --- |
| 商品详情 | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| 跟卖 | `POST /api/v1/scrape/follow-seller` | 响应里的 `parserType` `amzFollowSeller` | 1 |
| 评论（可选） | `POST /api/v1/scrape` | `amzReviewV2` | 概览里是 5；设置了 `pageCount` 时按每页 5 |
| 关键词（可选） | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| 热卖榜（可选） | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

跟卖请求不传 `parserName`。它传 `bizContext.asin` 加 `site`；你如果给了站点 URL，就用 `follow_seller_url`。它不会把 `/dp/` 商品链接发到这个端点。商品详情会传 `parserName` `amzProductDetail` 和 `format: "json"`，用 `site` 加 `content` 里的 ASIN，或者你自己提供的 `url`。

每次扣点以响应里的 `pointCost` 为准。套餐价格以[计费页](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)为准。

**13 个站点：** `amz_us`、`amz_uk`、`amz_de`、`amz_jp`、`amz_fr`、`amz_it`、`amz_es`、`amz_ca`、`amz_au`、`amz_mx`、`amz_sa`、`amz_ae`、`amz_br`。文档里的邮编示例，不是封闭清单：`10041`（美国）、`W1S 3AS`（英国）、`80331`（德国）、`100-0004`（日本）、`28001`（西班牙）、`03001-000`（巴西）。

**错误码：** `9204`（该站点没有这个 ASIN）和 `9206`（跳转）会记下来，不重试。失败的那一段不会被当成 listing 被清空来做 diff。`9200`（超时）和连接中断会再试一次。`1004`（令牌无效）和 `2001`（积点用完），以及客户端里的其他账号级错误码，会停掉这一轮。

**会存下来的字段：** 商品详情有 `asin`、`title`、`price`、`strikethroughPrice`、`star`、`rating`、`brand`、`seller`、`shipper`、`delivery`、`inStock`、`followSeller`、`sales`、`ratingDistribution`、`category_name`、`parentAsin`、`bestSellersRank`、`bestSellersRankItems`。跟卖行有 `options`、`price`、`delivery`、`shipsFrom`、`soldBy`、`hasSoldByLink`、`isFeatured`（不是 featured 时，`isFeatured` 可能不出现）。评论有 `reviewId`、`star`、`title`、`date`、`purchased`。评论正文和作者故意不存。

这个程序发的是同步请求，适合定时盯一批 ASIN。100 以上并发时，Pangolinfo 文档里有 [Async API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI)。关键词和热卖榜只取这一次调用返回的那一页，不会顺着 `nextPage` 翻页。文档：[关键词搜索](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search)、[热卖榜](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers)。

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

`B0EXAMPLE1` 是本仓库的夹具编号，不是在售 ASIN。

---

## 自托管仓库和 AMZ Data Tracker {#self-hosted-repo-vs-amz-data-tracker}

这个仓库是你自己跑的开源程序。团队如果要托管的工作台、历史、图表、共享关注列表，以及 Excel 或 JSON 导出，用的是 **AMZ Data Tracker**。它和 Scraper API 共用计费套餐。

| | 本仓库 | AMZ Data Tracker |
| --- | --- | --- |
| **跑在哪** | 你的机器或 GitHub Actions | Pangolinfo 上的托管产品 |
| **你得到什么** | 关注列表、定时拉取、SQLite/JSON diff、发到你自己的渠道 | 关注对象、定时任务、历史、团队导出 |
| **图表和 Excel** | 需要的话在快照文件上自己做 | 产品里自带 |
| **积点** | Scraper API 的 `pointCost`（商品详情和跟卖文档各标 1 积点） | Tracker FAQ 写的是每页 1.5 积点 |

**Tracker 和技能文档：** [新手指南](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) · [关注对象](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement) · [任务管理](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement) · [常见问题](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq) · [共用套餐（英文）](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) · [Daily Competitor Radar（英文）](https://docs.pangolinfo.com/en-help-center/skills) · [技能（中文）](https://docs.pangolinfo.com/cn-help-center/skills)

---

## 常见问题 {#faq}

<details>
<summary>为什么不用 changedetection.io 这类网页监控来盯亚马逊价格？</summary>
<p>网页监控比的是页面标记。广告、轮播、跟着邮编变的配送文案，会和价格混在同一条告警里。它也给不出跟卖行和 <code>isFeatured</code>，代理和选择器还得自己守。这个程序把 ASIN 和 <code>site</code> 交给 Pangolinfo，读回来的是 JSON。</p>
</details>

<details>
<summary>怎么盯亚马逊购物车（Buy Box）和跟卖（hijacker）？</summary>
<p>在 <code>config/watchlist.json</code> 里打开 follow seller，并把 <code>our_seller</code> 写成你的店铺名。程序会把跟卖行上的 <code>isFeatured</code> 和商品详情里的 <code>seller</code> 放在一起看。别的卖家拿走 featured offer，或者 ASIN 上新出现一个 hijacker（follow seller），都会告警。</p>
</details>

<details>
<summary>支持哪些亚马逊站点？</summary>
<p>这几类请求文档里的 13 个代码：<code>amz_us</code>、<code>amz_uk</code>、<code>amz_de</code>、<code>amz_jp</code>、<code>amz_fr</code>、<code>amz_it</code>、<code>amz_es</code>、<code>amz_ca</code>、<code>amz_au</code>、<code>amz_mx</code>、<code>amz_sa</code>、<code>amz_ae</code>、<code>amz_br</code>。希望配送文案稳定时，传一个和站点匹配的 <code>zipcode</code>。</p>
</details>

<details>
<summary>每次定时检查要花多少积点？</summary>
<p>商品详情和跟卖的 JSON 文档各标 1 积点，所以一对成功请求在可选调用之前是每个 ASIN 2 积点。评论在接口概览里是 5，设置了 <code>pageCount</code> 时按每页 5。关键词和热卖榜各 1。实际扣点看响应里的 <code>pointCost</code>。免费套餐文档写的是 60 积点。</p>
</details>

<details>
<summary>能发到 Slack、飞书、企业微信或个人微信吗？</summary>
<p>Slack 走 <code>WEBHOOK_URL</code>。邮件、飞书 / Lark、企业微信群机器人，以及 Apprise（Discord、Telegram、Teams 等）是另外几条现成的路。个人微信没有官方接口。用企业微信群机器人、你自己已经在跑的 webhook 桥，或者 Apprise。</p>
</details>

<details>
<summary>用这个 GitHub 仓库，还是用 AMZ Data Tracker？</summary>
<p>你想自己定计划、快照落在磁盘上、提醒进自己的邮箱或群，就用这个仓库。团队要托管工作台、历史、图表，以及 Excel 或 JSON 导出，就用 AMZ Data Tracker。</p>
</details>

---

## 相关项目 {#related-projects}

| 项目 | 是什么 |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | 官方 Scraper API 示例，以及开放的关键词页解析器 |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | 跟卖接口示例 |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | 做亚马逊评论研究的 MCP 服务 |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Pangolinfo 亚马逊工具的 MCP 桥 |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | 建在评论采集上的买家之声技能 |
| [pangolinfo.com](https://www.pangolinfo.com) · [接口文档](https://docs.pangolinfo.com) · [llms.txt](https://docs.pangolinfo.com/llms.txt) | 官网、API 参考，以及给 agent 用的文档索引 |

## 许可证 {#license}

[MIT](LICENSE) © 2026 PANGOLIN INFO TECH PTE. LTD.
