<!--
亚马逊竞品监控, 价格跟踪, 购物车, Buy Box, 跟卖, 类目排名, BSR, 差评, 划线价, 结构化 API, 不要用网页监控盯商品页, Pangolinfo, ASIN 关注列表
-->

<p align="center">
  <a href="README.md">English</a> ·
  <b>简体中文</b> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">亚马逊竞品监控</h1>

<p align="center">按 ASIN 盯价格、购物车、跟卖、排名和评价。数据来自 Pangolinfo 的官方结构化接口，而不是整页 HTML。</p>

<p align="center">
  <a href="#why">为什么不用网页监控</a> ·
  <a href="#scope">这个仓库是什么</a> ·
  <a href="#compare">对比</a> ·
  <a href="#api">接口与字段</a> ·
  <a href="#architecture">结构</a> ·
  <a href="#run">怎么跑</a> ·
  <a href="#cases">案例</a> ·
  <a href="#tracker">和 Tracker 的差别</a> ·
  <a href="#faq">常见问题</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT 许可证" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub Actions 测试状态" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

做亚马逊的人搜「竞品监控」，嘴里问的其实是这几句：对手降价了没有，购物车被跟卖拿走了没有，listing 上是不是多了一个卖家，类目排名掉了没有，差评是不是突然挤上来了。

网页变动工具（比如 [changedetection.io](https://github.com/dgtlmoon/changedetection.io)）盯的是一个 URL 的 HTML。代理、选择器、反爬都得自己扛，告警的意思只是「页面变了」。变的可能是轮播、推荐模块，也可能是另一个邮编下的到货时间。[Pangolinfo](https://www.pangolinfo.com) 的接口按 ASIN 返回价格、划线价、库存、星级、卖家、BSR、跟卖报价和评论。这个仓库把这些字段存下来，再做字段级对比。

<p align="center">
  <img alt="亚马逊竞品监控示意图：关注列表里是 ASIN 和站点代码，请求发往 scrapeapi.pangolinfo.com，返回价格、星级、卖家、BSR 和跟卖报价等 JSON 字段，再做快照对比并通知 webhook。图注说明本监控不会去抓亚马逊网页 HTML。" src="assets/hero.png" width="100%">
</p>

## 为什么不用网页监控 {#why}

把亚马逊商品链接丢进网页监控，一开始很快，后面会一直修。

商品页不是一份稳定的档案。配送文案跟着邮编走，优惠券和推荐位天天变，版式一改，选择器就得你自己改。跟卖是一行一行的报价：成色、价格、配送、发货方、卖家，以及这一行是不是当前购物车。整页 diff 不会把这些行交到你手里。

[接口概览](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview)写的是另一条路：提交 ASIN、关键词或商品 URL，拿回结构化 JSON。同一页说明，代理、页面访问、邮编定位和解析由 Pangolinfo 处理。页面结构变了，你的请求仍然是 `amzProductDetail`，跟卖仍然是 follow-seller 那个端点。

卖家关心的三件事，差别就在这里：

- **效率。** 一次检查是文档里的 JSON 请求。商品详情和跟卖的 JSON 都标成 1 个积点。不用把整页 HTML 拉下来再从 CSS 里抠价格。多一个竞品，就是多一个 ASIN，请求样子不变。
- **稳定。** 响应里有 `code`、`message` 和 `pointCost`。`9204` 表示这个 ASIN 在该站点不存在，不要盲目重试。`9206` 表示 ASIN 发生了跳转，本程序不会自动去抓跳转后的 ASIN。`9200` 是超时。网页监控里一个「页面变了」分不出这些情况，拦截页也会被当成内容变化。
- **铺开。** 商品详情、跟卖、关键词、热卖榜文档列出同一组 13 个站点代码，包括 `amz_us`、`amz_uk`、`amz_jp`、`amz_de`、`amz_es`、`amz_br`。[异步接口](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) 是文档中的回调方式；文档索引把它描述为面向高并发，单账号 100 以上并发请求。本仓库跑的是同步请求，适合定时盯一批 ASIN，不是那套托管集群。

<p align="center">
  <img alt="对比图：左边是通用网页监控，盯商品页 URL、页面标记变化、每个页面自己的选择器，以及你自己维护的代理。右边是 Pangolinfo 结构化监控，盯 ASIN 加站点代码，对比价格、库存、卖家、BSR 和带 isFeatured 的跟卖行。图注说明这里没有速度分数，也没有在线率，差别在于变化本身是什么。" src="assets/comparison.png" width="100%">
</p>

## 这个仓库是什么 {#scope}

这是开源参考实现：关注列表、官方接口、SQLite 和 JSON 快照、字段级 diff、webhook，以及一个 GitHub Action。许可证是 MIT。跑在你自己的机器或 Actions 上。

它不是托管 SaaS，也不替代 [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)。多人协作的关注对象、追踪任务、历史记录、图表和导出在 Tracker 里。英文计费文档写明，套餐同时覆盖 Scraper API 和 AMZ Data Tracker。写这份说明时，英文新手指南没有对应页面，下面链的是当时能打开的中文指南。

你需要 Pangolinfo 的令牌。控制台是 [tool.pangolinfo.com](https://tool.pangolinfo.com/)。也可以用 `POST https://scrapeapi.pangolinfo.com/api/v1/auth` 换长期 Bearer 令牌。[计费规则](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)里的免费套餐是 60 积点。商品详情 JSON 和跟卖各 1 积点，所以一对成功请求在可选的评论、关键词、热卖榜之前是 2 积点。以响应里的 `pointCost` 为准。套餐价格以计费页为准，这里不抄一份会过期的价目表。

## 对比 {#compare}

| | 网页变动监控 | 本仓库 |
| --- | --- | --- |
| 你要配置的 | 一个 URL，常常还要 CSS 选择器或浏览器步骤 | 一个 ASIN、文档中的 `site`，以及可选邮编 |
| 告警的含义 | 被盯的 HTML 变了 | 文档字段变了：价格、划线价、库存、星级、评分数、卖家、BSR、跟卖、评论结构 |
| 解析和代理 | 你自己维护 | 按接口概览的说法，由 Pangolinfo 维护 |
| 购物车 | 选择器还能对上的那段文字 | 跟卖行上的 `isFeatured`。卖家口头叫购物车或 Buy Box |
| 再加一个竞品 | 再写一套页面适配 | 同一个 `parserName`、同一个端点 |
| 失败时能分支的信号 | 超时或哈希变化，拦截页也算变化 | `9200`、`9204`、`9206` 这类 `code` |
| 历史、图表、团队导出 | 自己做 | 托管流程用 AMZ Data Tracker。本仓库只保存你这次跑出来的快照 |

## 接口与字段 {#api}

基址：`https://scrapeapi.pangolinfo.com`。请求头：`Authorization: Bearer <token>`，`Content-Type: application/json`。

| 任务 | 请求 | 解析器 | 文档中的 JSON 积点 |
| --- | --- | --- | --- |
| 商品详情 | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| 跟卖 | `POST /api/v1/scrape/follow-seller` | 返回示例里的 `parserType` 为 `amzFollowSeller` | 1 |
| 评论（可选） | `POST /api/v1/scrape` | `amzReviewV2` | 概览写 5；评论页又写 `pageCount` 按页 5 积点 |
| 关键词（可选） | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| 热卖榜（可选） | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

商品详情使用 `format: "json"`。可以传 `site` 加 `content`（ASIN），也可以传你自己的 `url`。`bizContext.zipcode` 可选，但必须和站点匹配。文档里的示例邮编包括 `10041`（美国）、`W1S 3AS`（英国）、`80331`（德国）、`100-0004`（日本）、`28001`（西班牙）、`03001-000`（巴西）。这是示例，不是完整清单。

跟卖把 ASIN 放在 `bizContext.asin`，再带 `site` 或站点 `url`。本程序默认带 `site`，只有你设置了 `follow_seller_url` 才改用 URL。它不会把 `/dp/` 商品链接发给跟卖端点。

商品详情、跟卖、关键词、热卖榜文档中的站点：`amz_us`、`amz_de`、`amz_uk`、`amz_jp`、`amz_fr`、`amz_it`、`amz_es`、`amz_ca`、`amz_au`、`amz_mx`、`amz_sa`、`amz_ae`、`amz_br`。

会写入快照的商品详情字段（响应里有才存）：`asin`、`title`、`price`、`strikethroughPrice`（`key`、`value`，以及可选的 `tip`）、`star`、`rating`、`brand`、`seller`（`name`、`id`、`link`、`hasLink`）、`shipper`、`delivery.deliveryTime`、`delivery.fastestDelivery`、`inStock`、`followSeller`、`sales`、`ratingDistribution`（`star`、`percentage`）、`category_name`、`parentAsin`、`bestSellersRank`、`bestSellersRankItems`（`link`、`text`）。`bestSellersRankItems` 出现在官方响应示例里，和字符串 `bestSellersRank` 一起返回。

跟卖行：`options`、`price`、`delivery`、`shipsFrom`、`soldBy`、`hasSoldByLink`、`isFeatured`。文档说明，不是购物车的那一行可以不返回 `isFeatured`。卖家把带 `isFeatured` 的报价叫购物车。本仓库的字段名保持 `isFeatured`。

评论快照只留 `reviewId`、`star`、`title`、`date`、`purchased`。评论正文、作者名和头像故意不入库。

`9204` 和 `9206` 会记下来，但不自动重试。某一段请求失败时，不会把它当成「商品被清空」去 diff。`9200` 和连接中断会再试一次。令牌无效（`1004`）或积点不足（`2001`）会停掉整次运行。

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

`B0EXAMPLE1` 是本仓库夹具里的编号，不是在售 ASIN。商品详情文档自己的 curl 用的是 `/dp/` URL，两种写法文档都支持。关键词和热卖榜：[关键词](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search)、[热卖榜](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers)。这里的关键词和热卖榜只覆盖这一次请求返回的那一页，不会顺着 `nextPage` 翻页。

## 结构 {#architecture}

<p align="center">
  <img alt="参考实现的结构图。JSON 关注列表进入运行器，示例目标和缺少 API 密钥的情况会被跳过。客户端用 Bearer 令牌访问 scrapeapi.pangolinfo.com。解析器包括 amzProductDetail、跟卖端点、amzReviewV2、amzKeyword 和 amzBestSellers。快照写入 SQLite 和 JSON，字段对比之后生成文本报告和 webhook。" src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="一次定时运行的流程图：加载关注列表并跳过示例目标；没有 API 密钥则退出码 0；拉取商品详情和跟卖，评论可选；写入 SQLite 和 JSON；有字段变化才发 webhook。附注写明 9204 和 9206 不重试，9200 重试一次，1004 或 2001 会停止运行。" src="assets/flowchart.png" width="100%">
</p>

## 怎么跑 {#run}

Python 3.11 及以上。没有第三方依赖。

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` 只对比标注过的夹具，不访问接口。报告里的数字都是示例。

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# 把令牌写进 .env。改 watchlist.json：换成真实 ASIN，并把 example 设为 false。
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

`PANGOLINFO_API_KEY` 为空时，`run` 以退出码 0 结束，不会发请求。`"example": true` 的目标同样会被跳过，避免仓库自带的样例把积点打出去。`--allow-examples` 可以强制请求，假 ASIN 可能得到会计费的 `9204`。

对比两份已经落盘的快照：

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json
```

测试：

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

也可以 `pip install -e .`，然后执行 `amazon-competitor-monitor demo`。

## 关注列表

形状见 `config/watchlist.example.json`。密钥不要写进这个文件。加载器会拒绝 `api_key` 和 `webhook_url`。令牌用环境变量 `PANGOLINFO_API_KEY`，通知用 `WEBHOOK_URL`。

每个目标包含 `id`、`asin`（10 位字母或数字）、`site`、可选 `zipcode`、可选 `our_seller`（用来和 `soldBy`、商品详情里的卖家名对照），以及商品详情、跟卖、评论、关键词、热卖榜的开关。评论默认关闭。`page_count` 取 1 到 10。`filter_by_star` 用文档里的值，包括 `critical` 和 `one_star`。关键词和热卖榜在打开时需要 `content` 或你提供的 `url`。

告警：

- `negative_review_percentage_points`（默认 5）：`ratingDistribution` 里 1 星或 2 星占比上升达到这个百分点。
- `new_critical_reviews`（默认 2）：新出现的、`star` 文本能解析成 2 及以下的评论条数。

Webhook 是一次 HTTP POST，正文是 JSON。里面有 `text`（Slack incoming webhook 可以直接显示）、`changes`、`example` 和 `change_count`。没有变化就不会发送。本仓库不发邮件。

快照在 `data/monitor.sqlite3` 和 `data/snapshots/`。`data/` 已加入 gitignore。

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) 跑单元测试。

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) 每天 UTC 06:00 跑一次，也可以手动触发。没有 secret `PANGOLINFO_API_KEY`，或者没有 `config/watchlist.json` 时，以退出码 0 结束，不调用接口。仓库里的示例文件保持 `example: true`，Action 读的是另一份 `config/watchlist.json`。可选 secret：`WEBHOOK_URL`。

## 案例 {#cases}

下面的数字全部来自 [`examples/fixtures`](examples/fixtures/cases) 里的**示例夹具**。`B0EXAMPLE1` 这类 ASIN 和卖家名是为了测试 diff 编的，不是在售商品，也不是经营成绩。

### 购物车被跟卖掉了

<p align="center">
  <img alt="美国站示例的前后对比。之前 Northline Home 以 29.99 美元占据 isFeatured。之后 Harbor Goods 以 24.99 美元成为 featured offer，Northline Home 仍以 29.99 美元挂在跟卖列表里。图注建议先拿自己的价格和配送去对现在这条购物车。夹具数据，不是实时链接。" src="assets/case-featured-offer.png" width="100%">
</p>

**盯什么。** 你的卖家名、商品详情里的 `seller` 和 `price`，以及跟卖行，重点是 `isFeatured`、`soldBy`、`price`。

**接口和仓库。** 商品详情（`amzProductDetail`）和[跟卖接口](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI)。相关仓库：[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)、[amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api)。

**示例里发生了什么。** `amz_us` 上，featured 行从 Northline Home 的 $29.99 变成 Harbor Goods 的 $24.99。Northline Home 还在列表里，价格仍是 $29.99。商品详情上的卖家和价格跟着这条 featured 报价一起变。

**卖家接下来可以做什么。** 先对价格、配送和发货方，再决定要不要改价。口头说的购物车，在接口里能分支的字段是 `isFeatured`。

### 竞品降价

<p align="center">
  <img alt="英国站 amz_uk 的示例。卖家 Thames Lighting 仍是 featured，价格从 34.99 英镑降到 27.50 英镑，划线价出现 List Price 39.99 英镑。夹具数据。" src="assets/case-price-drop.png" width="100%">
</p>

**盯什么。** 商品详情的 `price` 和 `strikethroughPrice`，以及同一个卖家的跟卖报价，用来确认 offer 价格是否跟着 listing 走。

**接口和仓库。** `amzProductDetail`。[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)。如果要让智能体通过 MCP 调同一个解析器，用 [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp)。

**示例里发生了什么。** `amz_uk` 上 Thames Lighting 仍是 featured。价格从 £34.99 降到 £27.50。`strikethroughPrice` 从空变成 `List Price £39.99`。`List Price` 是字段说明里的英文标签，文档里还提到 UVP 和 Statt。

**卖家接下来可以做什么。** 把现价和划线价放在一起看，再决定要不要跟价。划线价出现，不等于你该对外宣传的折扣。

### 多了一个跟卖

<p align="center">
  <img alt="德国站 amz_de 的示例。之前只有 Beispiel Handel，价格 24,99 欧元且为 featured。之后多了 Nordlicht Markt，价格 21,99 欧元，成色 New，但不是 featured。夹具数据。" src="assets/case-new-seller.png" width="100%">
</p>

**盯什么。** 跟卖身份（`soldBy`、`options`、`shipsFrom`）以及每一行的 `price`。

**接口和仓库。** 跟卖接口。[amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api)。

**示例里发生了什么。** `amz_de` 上 Beispiel Handel 仍以 24,99€ 占据 featured。Nordlicht Markt 以 21,99€、成色 New 出现，并且不是 featured。

**卖家接下来可以做什么。** 先看这条新报价的价格、成色和配送，不要一出现跟卖就当成丢了购物车。更低的价格可以挂在 ASIN 上，同时 `isFeatured` 还在你这边。

### 类目排名变差

<p align="center">
  <img alt="日本站 amz_jp 的示例。bestSellersRankItems 从 Electronics 第 1240 名变成第 4890 名。价格仍是 2480 日元，卖家不变。图注说明排名数字变大表示名次变差。夹具数据。" src="assets/case-bsr.png" width="100%">
</p>

**盯什么。** `bestSellersRankItems[].text`（没有条目列表时看 `bestSellersRank`）。真实返回的排名文本以该站点解析结果为准。这份夹具用的是英文示例句子。

**接口和仓库。** `amzProductDetail`。如果你还要看某一个热卖榜页面上的名次，再打开 `amzBestSellers`。[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)、[amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp)。

**示例里发生了什么。** `amz_jp` 上 Electronics 这一行从 #1,240 变成 #4,890。数字变大就是排名变差。夹具里价格和卖家没变，所以告警来自排名，不是降价。

**卖家接下来可以做什么。** 先确认排名文本里的类目，再看价格和近期评论，然后才动广告。邮编会影响配送文案，用来对比的几次运行应使用同一个邮编。

### 差评突然变多

<p align="center">
  <img alt="西班牙站 amz_es 的示例。星级从 4.5 降到 4.2，ratingDistribution 里 1 星占比从 4% 升到 11%，并出现两条示例评论 REXAMPLE001 和 REXAMPLE002，星级分别是 1.0 和 2.0。夹具数据，不是真实买家评论。" src="assets/case-reviews.png" width="100%">
</p>

**盯什么。** 商品详情里的 `ratingDistribution`、`star`、`rating`；打开评论接口后，还有 `amzReviewV2` 里新增的 `reviewId`。

**接口和仓库。** 分布用商品详情。评论行用[评论接口](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI)（`amzReviewV2`）。下一步如果是用户之声而不是再比一次价格，看 [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) 和 [voc-insight](https://github.com/pangolinfo/voc-insight)。

**示例里发生了什么。** `amz_es` 上 1 星占比从 4% 升到 11%（默认阈值是上升至少 5 个点）。星级从 4.5 到 4.2。评分数从 (320) 到 (328)。两条夹具评论 `REXAMPLE001`、`REXAMPLE002` 解析为 1 星和 2 星。标题是占位文字。

**卖家接下来可以做什么。** 先读这些 1 星和 2 星，再改 listing 或公开回复。评论接口关掉时，分布变化仍然能报出来。评论接口补上的是 id、标题和日期，并按文档中的评论积点计费。

巴西站用同样的五个检查，把 `site` 设为 `amz_br`，邮编例如 `03001-000`。字段名不随站点改变。

## 示例输出

<p align="center">
  <img alt="终端截图，命令是 python -m amazon_competitor_monitor demo。报告标明这是夹具而不是亚马逊实时结果，共 14 条变化、五个示例 ASIN：美国站购物车转移、英国站降价、德国站新跟卖、日本站 BSR 变差、西班牙站 1 星占比上升。" src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="同一条 demo 命令渲染出的五张摘要卡片，标明是夹具。内容包括购物车转移、英国站降价并出现划线价、德国站新跟卖、Electronics 排名变差，以及 1 星占比上升和两条低星评论 id。" src="assets/screenshot-report.png" width="100%">
</p>

文本在 [`examples/sample-report.md`](examples/sample-report.md)。重新生成：

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## 和 AMZ Data Tracker 的差别 {#tracker}

| | 本仓库 | AMZ Data Tracker |
| --- | --- | --- |
| 它是什么 | 你自己执行的开源运行器 | Pangolinfo 账号里的托管产品 |
| 你得到的 | 关注列表、定时拉取、快照、字段 diff、webhook | 关注对象、追踪任务、历史、导出 |
| 图表和团队空间 | 需要的话在快照文件上自己做 | 产品的一部分。中文指南写了 Excel 和 JSON 导出，以及任务详情里的历史 |
| 积点 | Scraper API 的 `pointCost` | Tracker 常见问题写的是 1.5 积点 / 页 |

写这份说明时能打开的指南：

- [新手指南](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [关注对象](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [任务管理](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [常见问题](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [英文套餐说明（API 与 Tracker 共用）](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [日常竞品巡航 Skill](https://docs.pangolinfo.com/en-help-center/skills) 与[中文 Skills 页](https://docs.pangolinfo.com/cn-help-center/skills)

## 常见问题 {#faq}

<details>
<summary>Pangolinfo 的亚马逊竞品监控是在盯什么？</summary>

<p>按计划去看竞品 ASIN 的结构化字段：价格、划线价、库存、星级、评分数、卖家、BSR、跟卖报价和评论。Pangolinfo 用 JSON 返回这些字段。本仓库负责存下来，并告诉你哪一项变了。</p>
</details>

<details>
<summary>为什么不直接用 changedetection.io 这种网页监控？</summary>

<p>那些工具盯的是页面。竞品问题问的是报价和字段。整页 diff 会把版式、广告、某个邮编的配送文案和价格混在一起，也给不出跟卖行和 <code>isFeatured</code>。代理和选择器还是你的。这里的关注列表是 ASIN，解析留在接口一侧。</p>
</details>

<details>
<summary>可以把亚马逊商品链接丢给网页监控吗？</summary>

<p>不要。商品页不要交给 HTML 监控。把 ASIN 和 <code>site</code> 写进这个关注列表。如果你手头已经有商品 URL，商品详情接口可以把它当作请求里的 <code>url</code>。本程序自己不会去下载那份 HTML。</p>
</details>

<details>
<summary>这和自己爬亚马逊 HTML 有什么差别？</summary>

<p>自己爬就要自己管代理、拦截、邮编会话，以及版式一变就坏的解析。官方调用是带着 Bearer 令牌请求 <code>https://scrapeapi.pangolinfo.com</code>，读文档里的 JSON。概览写明代理、页面访问、邮编和解析在那一侧处理。</p>
</details>

<details>
<summary>这个仓库会调用哪些接口？</summary>

<p><code>POST /api/v1/scrape</code>，解析器 <code>amzProductDetail</code>，可选 <code>amzReviewV2</code>、<code>amzKeyword</code>、<code>amzBestSellers</code>。跟卖是 <code>POST /api/v1/scrape/follow-seller</code>。文档链接在「接口与字段」一节。</p>
</details>

<details>
<summary>ASIN 一多，这套怎么撑？</summary>

<p>多一个 ASIN 还是同一种请求，不是多一套选择器。积点按文档里的单次消耗累加，对账看 <code>pointCost</code>。这个运行器是同步、逐个请求的，适合每天一次的 Action。需要回调和更高并发时，用文档中的异步接口。团队要共享的大列表，用 AMZ Data Tracker。</p>
</details>

<details>
<summary>这个 GitHub 仓库和 AMZ Data Tracker 怎么选？</summary>

<p>仓库是开源参考运行器。Tracker 是关注对象、定时任务、历史和导出的产品。想看清接口和 diff 逻辑，或自己跑任务，用仓库。团队要工作台，用 Tracker。</p>
</details>

<details>
<summary>本地怎么跑起来？</summary>

<p>不需要密钥：<code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code>。真跑的话，复制 <code>.env.example</code> 和 <code>config/watchlist.example.json</code>，填令牌，换 ASIN，把 <code>example</code> 改成 false。</p>
</details>

<details>
<summary>GitHub Actions 里没配 API 密钥会怎样？</summary>

<p>monitor 工作流会写明 secret 缺失，然后以退出码 0 结束，不会调用接口。测试工作流不需要密钥。</p>
</details>

<details>
<summary>怎么判断购物车丢了？</summary>

<p>看跟卖行的 <code>isFeatured</code>，并对照商品详情的 <code>seller</code>。把 <code>our_seller</code> 设成你的卖家名后，告警会写成「featured offer 从你这里移走」。文档里的响应没有单独的 buy box 字段。</p>
</details>

<details>
<summary>美国站、日本站、欧洲站都能盯吗？</summary>

<p>可以，用文档中的 <code>site</code>：<code>amz_us</code>、<code>amz_uk</code>、<code>amz_de</code>、<code>amz_jp</code>、<code>amz_fr</code>、<code>amz_it</code>、<code>amz_es</code>、<code>amz_ca</code>、<code>amz_au</code>、<code>amz_mx</code>、<code>amz_sa</code>、<code>amz_ae</code>、<code>amz_br</code>。需要稳定的配送文案时，邮编要和站点匹配。卖家口头说的 amazon.com、amazon.co.jp 是站点；请求字段是 <code>site</code>，除非你自己传入 <code>url</code>。</p>
</details>

<details>
<summary>历史曲线和 Excel 导出在哪里？</summary>

<p>在 AMZ Data Tracker。这个运行器为你执行的任务保留 SQLite 和 JSON 快照。它不画曲线，也不带表格导出。</p>
</details>

## 相关项目

| 项目 | 是什么 |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | 官方示例，以及托管采集接口旁边的开源关键词页解析 |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | 跟卖接口示例 |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | 亚马逊评论研究的 MCP 服务 |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Pangolinfo 亚马逊工具的 MCP 桥 |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | 基于评论采集的用户之声 Skill |
| [pangolinfo.com](https://www.pangolinfo.com) | 产品网站 |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | 接口文档 |
| [给智能体的文档索引](https://docs.pangolinfo.com/llms.txt) | 官方文档目录 |

## 许可证

[MIT](LICENSE)。Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

本仓库里的夹具和截图都由这些夹具生成，不是站点上的实时结果。
