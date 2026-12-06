<!--
亚马逊竞品监控, 价格跟踪, 购物车, Buy Box, 跟卖, 类目排名, BSR, 差评, 划线价, 结构化 API, 不要用网页监控盯商品页, 降价提醒, 飞书, 企业微信, Pangolinfo, ASIN 关注列表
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

<p align="center">按 ASIN 用 Pangolinfo 的接口做定时检查。价格、跟卖、排名或评价有变化时，给你一段短摘要，再附上下一步可以怎么看。</p>

<p align="center">
  <a href="#why">为什么不用网页监控</a> ·
  <a href="#scope">这个仓库是什么</a> ·
  <a href="#compare">对比</a> ·
  <a href="#api">接口与字段</a> ·
  <a href="#architecture">结构</a> ·
  <a href="#run">怎么跑</a> ·
  <a href="#alerts">提醒</a> ·
  <a href="#cases">案例</a> ·
  <a href="#tracker">和 Tracker 的差别</a> ·
  <a href="#faq">常见问题</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT 许可证" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub Actions 测试状态" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

做亚马逊的人搜「竞品监控」，问的通常就这几句：对手降价了没有，购物车是不是被抢走了，listing 上是不是多了个跟卖，BSR 掉了没有，差评是不是一下子多了。

把商品链接丢给一个通用的网页监控，并不合适。像 [changedetection.io](https://github.com/dgtlmoon/changedetection.io) 这种工具盯的是 HTML。代理、选择器、反爬都得自己动手，还不一定搞得定。页面一改版，上次能用的选择器就可能废掉。告警也只是说「页面变了」，变的可能是轮播、推荐位，或者另一个邮编下的配送文案。

这个仓库做的是另一件事。它用 [Pangolinfo](https://www.pangolinfo.com/) 的接口，按 ASIN 取价格、划线价、库存、星级、卖家、BSR、跟卖报价和评论。你配好目标之后，它会定期把这些字段拉回来，存下来，跟上一次比。有变化就写一段短摘要，按你打开的渠道发提醒，并给一个初步的处理建议，比如购物车丢了、对手降价、新跟卖、BSR 下滑、差评抬头、库存文案变了。建议只帮你决定下一步看什么，不保证结果，也不替官方政策说话。

它不抓亚马逊页面 HTML。你在自己的机器或 GitHub Actions 上跑。它不是托管产品，也不替代官方的 [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)。

<p align="center">
  <img alt="亚马逊竞品检查示意图。关注列表里是示例 ASIN、站点代码、邮编和卖家名，请求发往 scrapeapi.pangolinfo.com，返回价格、星级、卖家、BSR、跟卖报价和评论等 JSON。程序跟上一次快照对比，写出短摘要，按你打开的渠道发提醒，并附上初步的下一步建议。没有变化就不发送。图注说明不会去抓亚马逊网页 HTML。" src="assets/hero.png" width="100%">
</p>

## 为什么不用网页监控 {#why}

把亚马逊商品链接丢进网页监控，一开始很快，后面会一直修。

商品页不是一份稳定的档案。配送文案跟着邮编走，优惠券和推荐位天天变，你关心的报价可能根本没动。版式一改，选择器就得你自己改，改完也不一定还能用。跟卖是一行一行的报价：成色、价格、配送、发货方、卖家，以及这一行是不是当前购物车。整页 diff 不会把这些行交到你手里。

[接口概览](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview)写的是另一条路：提交 ASIN、关键词或商品 URL，拿回结构化 JSON。同一页说明，代理、页面访问、邮编定位和解析由 Pangolinfo 处理。ASIN 还是你来选，结果还是你来看。页面结构变了，请求仍然是 `amzProductDetail`，跟卖仍然是 follow-seller 那个端点。

卖家关心的三件事，差别就在这里：

- **效率。** 一次检查是文档里的 JSON 请求。商品详情和跟卖的 JSON 都标成 1 个积点。不用把整页 HTML 拉下来再从 CSS 里抠价格。多一个竞品，就是多一个 ASIN，请求样子不变。
- **稳定。** 响应里有 `code`、`message` 和 `pointCost`。`9204` 表示这个 ASIN 在该站点不存在，盲目重试没有用。`9206` 表示 ASIN 发生了跳转，本程序不会自己去跟跳转后的 ASIN。`9200` 是超时，会再试一次。网页监控里一个「页面变了」分不出这些情况，拦截页也会被当成内容变化。
- **铺开。** 商品详情、跟卖、关键词、热卖榜文档列出同一组 13 个站点代码，包括 `amz_us`、`amz_uk`、`amz_jp`、`amz_de`、`amz_es`、`amz_br`。[异步接口](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) 是文档里的回调方式，文档索引把它写成面向高并发，单账号 100 以上并发请求。本仓库跑的是同步请求，适合定时盯一批 ASIN，不是那套托管集群。

<p align="center">
  <img alt="对比图。左边是通用网页监控，盯商品页 URL，对页面标记、横幅和版式变化作出反应，选择器和代理都要自己维护。右边是本仓库加 Pangolinfo，盯 ASIN 加站点代码，对比价格、库存、卖家、BSR 和带 isFeatured 的跟卖行。网页监控如果接了告警，给你的是一个哈希。这边给你的是摘要、变了的字段，以及一条初步建议。图注说明没有速度分数，也没有在线率。" src="assets/comparison.png" width="100%">
</p>

## 这个仓库是什么 {#scope}

这是开源参考实现：关注列表、官方接口、SQLite 和 JSON 快照、字段级 diff、你自己配置的提醒渠道，以及一个 GitHub Action。许可证是 MIT。跑在你自己的机器或 Actions 上。

它不是托管 SaaS，也不替代 AMZ Data Tracker。多人一起用的关注对象、追踪任务、历史记录、图表和导出在 Tracker 里。英文计费文档写明，套餐同时覆盖 Scraper API 和 AMZ Data Tracker。写这份说明时，英文新手指南没有对应页面，下面链的是当时能打开的中文指南。

你需要 Pangolinfo 的令牌。控制台是 [tool.pangolinfo.com](https://tool.pangolinfo.com/)。也可以用 `POST https://scrapeapi.pangolinfo.com/api/v1/auth` 换长期 Bearer 令牌。[计费规则](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)里的免费套餐是 60 积点。商品详情 JSON 和跟卖各 1 积点，所以一对成功请求在可选的评论、关键词、热卖榜之前是 2 积点。以响应里的 `pointCost` 为准。套餐价格以计费页为准，这里不抄一份会过期的价目表。

## 对比 {#compare}

| | 网页变动监控 | 本仓库 |
| --- | --- | --- |
| 你要配置的 | 一个 URL，常常还要 CSS 选择器或浏览器步骤 | 一个 ASIN、文档中的 `site`，以及可选邮编 |
| 告警的含义 | 被盯的 HTML 变了 | 文档字段变了：价格、划线价、库存、星级、评分数、卖家、BSR、跟卖、评论结构 |
| 解析和代理 | 你自己维护，选择器还可能失效 | 按接口概览的说法由 Pangolinfo 处理。目标还是你选，提醒还是你看 |
| 购物车 | 选择器还能对上的那段文字 | 跟卖行上的 `isFeatured`。卖家口头叫购物车或 Buy Box |
| 再加一个竞品 | 再写一套页面适配 | 同一个 `parserName`、同一个端点 |
| 失败时能分支的信号 | 超时或哈希变化，拦截页也算变化 | `9200`、`9204`、`9206` 这类 `code` |
| 有变化之后 | 你自己另接的通知 | 摘要、变了哪些字段、一条初步建议，发到你打开的渠道 |
| 历史、图表、团队导出 | 自己做 | 托管流程用 AMZ Data Tracker。本仓库只保存你这次跑出来的快照 |

## 接口与字段 {#api}

基地址：`https://scrapeapi.pangolinfo.com`。请求头：`Authorization: Bearer <token>` 和 `Content-Type: application/json`。

| 做什么 | 请求 | 解析器 | 文档里的 JSON 积点 |
| --- | --- | --- | --- |
| 商品详情 | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| 跟卖 | `POST /api/v1/scrape/follow-seller` | 响应里的 `parserType` 示例为 `amzFollowSeller` | 1 |
| 评论，默认关 | `POST /api/v1/scrape` | `amzReviewV2` | 概览写 5；评论页还写了设置 `pageCount` 时每页 5 |
| 关键词，默认关 | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| 热卖榜，默认关 | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

商品详情用 `format: "json"`。传 `site` 加 `content`（ASIN），或者传你自己的 `url`。`bizContext.zipcode` 可选，但必须和站点匹配。文档里的示例邮编包括 `10041`（美国）、`W1S 3AS`（英国）、`80331`（德国）、`100-0004`（日本）、`28001`（西班牙）、`03001-000`（巴西）。这些是例子，不是封闭清单。

跟卖传 `bizContext.asin`，再加 `site` 或站点 `url`。本程序默认用 `site`，除非你设置了 `follow_seller_url`。它不会把 `/dp/` 链接发给这个端点。

商品详情、跟卖、关键词、热卖榜文档列出的站点：`amz_us`、`amz_de`、`amz_uk`、`amz_jp`、`amz_fr`、`amz_it`、`amz_es`、`amz_ca`、`amz_au`、`amz_mx`、`amz_sa`、`amz_ae`、`amz_br`。

会存下来的商品详情字段（响应里有才存）：`asin`、`title`、`price`、`strikethroughPrice`（`key`、`value`，可选 `tip`）、`star`、`rating`、`brand`、`seller`（`name`、`id`、`link`、`hasLink`）、`shipper`、`delivery.deliveryTime`、`delivery.fastestDelivery`、`inStock`、`followSeller`、`sales`、`ratingDistribution`（`star`、`percentage`）、`category_name`、`parentAsin`、`bestSellersRank`、`bestSellersRankItems`（`link`、`text`）。`bestSellersRankItems` 出现在官方响应示例里，和 `bestSellersRank` 字符串并列。

跟卖行：`options`、`price`、`delivery`、`shipsFrom`、`soldBy`、`hasSoldByLink`、`isFeatured`。文档说不是购物车行时，`isFeatured` 可能不出现。卖家口头叫购物车或 Buy Box。这个仓库里的字段名保持 `isFeatured`。

评论只存 `reviewId`、`star`、`title`、`date`、`purchased`。正文、作者名和头像故意不进快照。

`9204` 和 `9206` 记下来，不重试。某一段请求失败时，不会被当成「listing 被清空」去 diff。`9200` 和连接中断会再试一次。`1004`（令牌）和 `2001`（积点）以及客户端里其他账号级错误会停掉这次运行。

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

`B0EXAMPLE1` 是本仓库的夹具编号，不是在售 ASIN。商品详情文档自己的 curl 用的是一条像样的 `/dp/` 链接。两种写法文档里都有。关键词和热卖榜：[关键词搜索](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search)、[Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers)。本程序的关键词或热卖榜检查只覆盖这一次调用返回的那一页，不会顺着 `nextPage` 翻下去。

## 结构 {#architecture}

<p align="center">
  <img alt="参考实现的结构图。JSON 关注列表进入运行器，示例目标和缺少 API 密钥的情况会被跳过。客户端用 Bearer 令牌访问 scrapeapi.pangolinfo.com。解析器包括 amzProductDetail、跟卖端点、amzReviewV2、amzKeyword 和 amzBestSellers。快照写入 SQLite 和 JSON。字段对比之后生成文本报告，并通过 webhook、邮件、飞书或企业微信发出提醒，带上摘要和初步建议。" src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="一次定时运行的流程图。加载关注列表并跳过示例目标。没有 API 密钥则退出码 0，不发请求。拉取商品详情和跟卖，评论可选。写入 SQLite 和 JSON。字段有变化时，把摘要和初步建议发到你打开的渠道。附注写明 9204 和 9206 不重试，9200 重试一次，1004 或 2001 会停止运行。" src="assets/flowchart.png" width="100%">
</p>

## 怎么跑 {#run}

Python 3.11 或更新版本。默认路径没有第三方包。只有打开 Apprise 渠道时才会导入它。

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` 对比标好的夹具，打印提醒里会有的那种摘要和下一步建议。它不调用接口，也不发邮件、群消息或 webhook。

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# 把令牌写进 .env。改 watchlist.json：换成真实 ASIN，并把 example 设为 false。
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

`PANGOLINFO_API_KEY` 为空时，`run` 以退出码 0 结束，不会调用接口。`"example": true` 的目标同样会被跳过，所以仓库里的示例不会意外扣积点。`--allow-examples` 会放开这个限制，假 ASIN 可能产生要计费的 `9204`。

对比你已经有的两份快照：

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json
```

测试：

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

可选安装：`pip install -e .`，然后 `amazon-competitor-monitor demo`。要用 Apprise 再装：`pip install -e '.[apprise]'`。

## 关注列表

形状见 `config/watchlist.example.json`。密钥不要写进这个文件。加载器会拒绝 `api_key`、`webhook_url`、SMTP 密码和聊天机器人的 URL。这些放环境变量，看 `.env.example`。

每个目标有 `id`、`asin`（10 位字母或数字）、`site`、可选 `zipcode`、可选 `our_seller`（用来对 `soldBy` 和商品详情里的卖家名），以及商品详情、跟卖、评论、关键词、热卖榜的开关。评论默认关。`page_count` 是 1 到 10。`filter_by_star` 接受文档里的值，包括 `critical` 和 `one_star`。关键词和热卖榜在打开时需要 `content` 或你提供的 `url`。

两个阈值写在目标旁边：

- `negative_review_percentage_points`（默认 5）：`ratingDistribution` 里 1 星或 2 星占比上升这么多才提醒。
- `new_critical_reviews`（默认 2）：新出现的、星级能解析到 2 及以下的评论 id，达到这个条数才提醒。

快照在 `data/monitor.sqlite3` 和 `data/snapshots/`。`data/` 已被 git 忽略。第一次成功的快照只是基线，没有上一次可比较，所以不会发提醒。

## 提醒 {#alerts}

一次变化，是两个都成功的快照之间，某个文档字段变了。提醒里会写你盯的是哪个 ASIN、哪些字段变了、一段短摘要，以及按变化类型给的初步建议。

建议是帮你决定下一步看什么：购物车丢了、对手降价、新跟卖、BSR 变差、差评占比抬头、库存文案变了，以及 diff 里已经会发出的其他类型。这是第一步判断。它不是亚马逊的政策结论，也不保证你去跟价或去回评就一定有用。

没有变化就不发送。`demo` 从不发送。测试只用假传输和标好的夹具。GitHub Action 在你没加密钥时不会发送；缺少 `PANGOLINFO_API_KEY` 或 `config/watchlist.json` 时仍然退出码 0，并且不调用接口。

可以只开一个渠道，也可以几个一起开。密钥放环境变量或 GitHub Actions secrets，不要放进仓库。

没有 `config/notify.json` 时，哪个渠道的变量配齐了，就打开哪个。只设 `WEBHOOK_URL` 仍然可用，和以前只有一条 webhook 时一样。想明确列出渠道时，把 `config/notify.example.json` 复制成 `config/notify.json`。文件里 `enabled: false` 的渠道，即使环境变量有值也不会发。文件里写的是变量名（`url_env`、`password_env` 这些），不是密钥本身。把 URL 或密码直接写进文件会被拒绝。

| 渠道 | 你要设置的 | 发出去的内容 |
| --- | --- | --- |
| Webhook | `WEBHOOK_URL` | JSON。`text` 是可读的一段话，Slack incoming webhook 可以直接显示。`changes` 是摊平的字段列表。`alerts` 按 ASIN 分组，带 `watched`、`fields`、`summary`、`suggestions`，方便 CRM 或你自己的接口收下。 |
| 邮件 | `SMTP_HOST`、`SMTP_FROM`、`SMTP_TO`。通常还要 `SMTP_USERNAME` 和 `SMTP_PASSWORD` | 同一段可读提醒。端口默认 587，走 STARTTLS。隐式 TLS（常见是 465）设 `SMTP_SSL=true`，并把 `SMTP_STARTTLS=false`。SMTP 只配了一半，会在任何拉取之前停掉这次运行。 |
| 飞书或 Lark | `FEISHU_WEBHOOK_URL` | 自定义机器人的文本消息。机器人开了签名校验时再设 `FEISHU_WEBHOOK_SECRET`。机器人要求正文带关键词时再设 `FEISHU_KEYWORD`。飞书和 Lark 用同一份消息体。把机器人给你的 hook 地址贴进去。在 `notify.json` 里，类型 `lark` 是 `feishu` 的别名，`wechat_work` 是 `wecom` 的别名。 |
| 企业微信 | `WECOM_WEBHOOK_URL` | 群机器人文本。可选的 `WECOM_MENTIONED` 是逗号分隔的 userid，或 `@all`。不想打扰群里的人就留空。 |
| Apprise | `APPRISE_URLS` | 可选的出口，用来接 Discord、Telegram、Microsoft Teams、PagerDuty，以及 Apprise 已经支持的其他 URL。安装：`pip install 'amazon-competitor-monitor[apprise]'`。不设置的话，默认运行不会导入它。 |

个人微信不是这个仓库里的一个渠道。这里没有实现官方的个人微信接口，也没有实现公众号接口。实际能用的是这几条：企业微信群机器人、把通用 webhook 指到你已经在跑的桥，或者你自己配一条 Apprise URL。

聊天渠道的正文如果会超出机器人限制，会被截短。企业微信文本保持在 2048 字节以内。标准输出里的报告和 webhook JSON 保留全文。

某一个渠道失败时，其他渠道仍会尝试。然后进程以非零退出。快照已经写好了，所以同一次变化下次运行不会再被发现。把渠道修好，不要指望它自动补发。

加新渠道不用改 diff。在 `PYTHONPATH` 上放一个会自己注册的模块，用逗号分隔写进 `NOTIFY_PLUGINS`。CLI 会先导入这些模块，再组装渠道列表。

```python
from amazon_competitor_monitor.notify import register_channel

class CrmChannel:
    name = "crm"

    def __init__(self, token: str):
        self.token = token

    def send(self, message):
        body = message.text()
        payload = message.to_payload()
        # 把 payload 发到你自己的 CRM。不要把 token 打进日志。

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

提醒正文是英文，和命令行报告一致。各语言 README 解释怎么用，不把同一段话再译六遍塞进每条消息。

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) 跑单元测试。它不调用接口，也不发提醒。

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) 每天 06:00 UTC 跑，也可以手动触发。没有 `PANGOLINFO_API_KEY` 这个 secret，或者没有 `config/watchlist.json` 时，退出码 0，不调用接口。加上 secret，并在 runner 上放真正的关注列表。仓库里的示例文件保持 `example: true`，Action 不会去加载它。

可选 secret，默认都是空的：`WEBHOOK_URL`、`SMTP_HOST`、`SMTP_PORT`、`SMTP_USERNAME`、`SMTP_PASSWORD`、`SMTP_FROM`、`SMTP_TO`、`SMTP_STARTTLS`、`SMTP_SSL`、`FEISHU_WEBHOOK_URL`、`FEISHU_WEBHOOK_SECRET`、`FEISHU_KEYWORD`、`WECOM_WEBHOOK_URL`、`WECOM_MENTIONED`、`APPRISE_URLS`、`NOTIFY_PLUGINS`。只有设置了 `APPRISE_URLS` 时，这次 job 才会安装 Apprise。空的 secret 表示这个渠道关闭。

## 案例 {#cases}

下面每张图都是 [`examples/fixtures`](examples/fixtures/cases) 里的**示例夹具**。`B0EXAMPLE1` 这类 ASIN 和卖家名是为 diff 测试编的。不是在售 listing，也不是业绩数据。

### 购物车被跟卖拿走

<p align="center">
  <img alt="示例美国站的前后对比。之前 Northline Home 以 29.99 美元占据购物车。之后 Harbor Goods 以 24.99 美元成为 featured offer，Northline Home 仍以 29.99 美元挂在列表上。图注说明卖家可以拿自己的价格和配送去对现在的购物车行，再决定跟价、改配送，还是先不动。夹具数据，不是真实 listing。" src="assets/case-featured-offer.png" width="100%">
</p>

**盯的是什么。** ASIN 上你的卖家名、商品详情的 `seller` 和 `price`，以及跟卖行，尤其是 `isFeatured`、`soldBy` 和 `price`。

**接口和仓库。** 商品详情（`amzProductDetail`）和[跟卖](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI)。相关代码：[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)、[amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api)。

**示例里发生了什么。** `amz_us` 上，featured 行从 Northline Home 的 29.99 美元变成 Harbor Goods 的 24.99 美元。Northline Home 还在报价列表里，价格仍是 29.99 美元。商品详情里的卖家和价格跟着 featured offer 一起变。

**卖家下一步可以看什么。** 用你的价格、配送和卖家记录，去对现在带 `isFeatured` 的那一行。再决定跟价、改配送，还是先放着。跟价不保证购物车会回来。文档里的响应没有单独的 Buy Box 字段，能分支的是 `isFeatured`。把 `our_seller` 设成你的卖家名之后，提醒会写成「featured offer 从你这里移走」，而不是一句泛泛的卖家变化。

### 对手降价

<p align="center">
  <img alt="示例英国站 amz_uk 的前后对比。Thames Lighting 仍是 featured 卖家，价格从 34.99 英镑降到 27.50 英镑，strikethroughPrice 里出现 List Price 39.99 英镑。夹具数据，不是真实结果。" src="assets/case-price-drop.png" width="100%">
</p>

**盯的是什么。** 商品详情的 `price` 和 `strikethroughPrice`，再加上同一个卖家的跟卖行，好看到报价是不是跟着 listing 一起动。

**接口和仓库。** `amzProductDetail`。[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)。如果要让 agent 通过 MCP 调同一个商品详情解析器，看 [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp)。

**示例里发生了什么。** `amz_uk` 上 Thames Lighting 仍然 featured。价格从 34.99 英镑降到 27.50 英镑。`strikethroughPrice` 从空变成 `List Price £39.99`。`List Price` 是字段说明里的英文标签，文档里还提到 UVP 和 Statt。

**卖家下一步可以看什么。** 先看这次降的是购物车价、划线价，还是某一条跟卖。再决定守着、跟价，还是等下一次快照。没把 `strikethroughPrice` 和现价放在一起看之前，不要把这个价差说成你该对外宣传的折扣。

### 出现一个新跟卖

<p align="center">
  <img alt="示例德国站 amz_de 的前后对比。之前只有 Beispiel Handel，24,99 欧元，并且是 featured。之后 Nordlicht Markt 以 21,99 欧元、成色 New 出现，但不是 featured。夹具数据。" src="assets/case-new-seller.png" width="100%">
</p>

**盯的是什么。** 跟卖身份（`soldBy`、`options`、`shipsFrom`）以及每一行的 `price`。

**接口和仓库。** Follow Seller API。[amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api)。

**示例里发生了什么。** `amz_de` 上 Beispiel Handel 仍以 24,99 欧元占据 featured。Nordlicht Markt 以 21,99 欧元、成色 New 出现，并且不是 featured。

**卖家下一步可以看什么。** 看这一行的价格、成色和配送。更便宜的报价可以挂在 ASIN 上，同时拿不到 `isFeatured`。按这一行来决定要不要反应，而不是看见多了一个卖家就动手。

### BSR 变差

<p align="center">
  <img alt="示例日本站 amz_jp 的前后对比。bestSellersRankItems 从 Electronics 第 1,240 名变成第 4,890 名。价格仍是 2480 日元，卖家没变。图注说明数字变大就是排名变差。夹具数据。" src="assets/case-bsr.png" width="100%">
</p>

**盯的是什么。** `bestSellersRankItems[].text`（没有条目列表时看 `bestSellersRank`）。真实响应里的排名文案是解析器按站点返回的。这份夹具用的是英文示例措辞。

**接口和仓库。** `amzProductDetail`。如果你还想看这个 ASIN 在你指定的某一页热卖榜上的位置，可以打开 `amzBestSellers`。[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)、[amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp)。

**示例里发生了什么。** `amz_jp` 上 Electronics 这一行从 #1,240 变成 #4,890。数字变大就是排名变差。夹具里价格和卖家没变，所以提醒来自排名，不是降价。

**卖家下一步可以看什么。** 先在 `bestSellersRankItems` 里确认类目，再看价格和近期评论，然后再决定要不要改广告。这份快照解释不了排名为什么动。拿来对比的几次运行，邮编要保持一致，因为配送文案跟邮编走。

### 差评抬头

<p align="center">
  <img alt="示例西班牙站 amz_es 的前后对比。星级从 4.5 降到 4.2，ratingDistribution 里 1 星占比从 4% 升到 11%，并出现两条示例评论 REXAMPLE001 和 REXAMPLE002，星级分别是 1.0 和 2.0。夹具数据，不是真实评论。" src="assets/case-reviews.png" width="100%">
</p>

**盯的是什么。** 商品详情的 `ratingDistribution`、`star` 和 `rating` 字符串；打开评论之后，还有 `amzReviewV2` 里新出现的 `reviewId`。

**接口和仓库。** 分布来自商品详情。评论行来自 [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI)（`amzReviewV2`）。下一步如果是做 VOC 而不是再比一次价格，看 [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) 和 [voc-insight](https://github.com/pangolinfo/voc-insight)。

**示例里发生了什么。** `amz_es` 上 1 星占比从 4% 升到 11%（默认阈值是上升 5 个百分点或更多）。星级从 4.5 到 4.2。评分数从 (320) 到 (328)。两条新的夹具评论 `REXAMPLE001` 和 `REXAMPLE002` 解析为 1 星和 2 星。标题是占位文字。

**卖家下一步可以看什么。** 先读这些 1 星和 2 星，再决定改不改 listing、要不要公开回复。评论接口关掉时，分布的抬头仍然能被看见。打开评论接口才会带上 id、标题和日期，并按文档里的评论积点计费。这条建议不是政策判断，也不表示评论会被删掉。

店面是 amazon.com.br 时，同样这五项检查用 `site` `amz_br`，邮编例如 `03001-000`。字段名不随站点改变。

## 示例输出

<p align="center">
  <img alt="命令 python -m amazon_competitor_monitor demo 的终端截图。报告标明这是示例夹具，不是真实亚马逊结果。五个示例 ASIN 上分别有：amz_us 的购物车变动、amz_uk 的降价、amz_de 的新跟卖、amz_jp 变差的 BSR，以及 amz_es 的 1 星占比上升。每条变化下面有一行 Next，是初步处理建议。没有发送任何提醒。" src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="同一条 demo 命令渲染出的摘要卡片，标明是夹具数据。五个示例 ASIN 分别显示购物车变动、英国站降价并出现标价、德国站新跟卖、Electronics 排名变差，以及 1 星占比上升和两条低星评论 id。" src="assets/screenshot-report.png" width="100%">
</p>

文本在 [`examples/sample-report.md`](examples/sample-report.md)。重新生成：

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## 和 AMZ Data Tracker 的差别 {#tracker}

| | 本仓库 | AMZ Data Tracker |
| --- | --- | --- |
| 它是什么 | 你自己执行的开源运行器 | Pangolinfo 账号上的托管产品 |
| 你得到的 | 关注列表、定时拉取、快照、字段 diff、发到你自己邮箱、群或 webhook 的提醒 | 关注对象、追踪任务、历史、导出 |
| 图表和团队工作区 | 需要的话在快照文件上自己做 | 产品的一部分。中文指南写了 Excel 和 JSON 导出，以及追踪详情页上的历史 |
| 积点 | Scraper API 的 `pointCost` | Tracker 常见问题里写的是每页 1.5 积点 |

写这份文件时能打开的指南：

- [新手指南](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [关注对象](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [任务管理](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [常见问题](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [API 与 Tracker 共用的英文套餐说明](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) 和[中文技能页](https://docs.pangolinfo.com/cn-help-center/skills)

## 常见问题 {#faq}

<details>
<summary>用 Pangolinfo 做亚马逊竞品监控，指的是什么？</summary>

<p>就是按 ASIN 定时看这些结构化字段：价格、划线价、库存、星级、卖家、BSR、跟卖报价和评论。Pangolinfo 按 ASIN 把它们以 JSON 返回。这个仓库存下来，跟上一次比，写出变了什么，发出提醒，并附上一条初步建议。</p>
</details>

<details>
<summary>为什么不用 changedetection.io 或其他网页变动工具？</summary>

<p>那些工具盯的是页面。竞品问题问的是报价和字段。整页 diff 会把版式、广告和某个邮编的配送文案混进价格里，也给不出跟卖行和 <code>isFeatured</code>。代理和选择器还得你自己动手改，而且不一定改得住。这里的关注列表是 ASIN，解析留在接口那一侧。</p>
</details>

<details>
<summary>可以把亚马逊商品链接贴进网页监控吗？</summary>

<p>不要。别用 HTML 监控去盯亚马逊商品页。把 ASIN 和 <code>site</code> 写进这个关注列表。如果你手头已经有商品 URL，商品详情接口可以把它当作请求里的 <code>url</code>。这个程序自己仍然不会去下载那份 HTML。</p>
</details>

<details>
<summary>这和我自己抓亚马逊 HTML 有什么不同？</summary>

<p>自己抓的话，代理、拦截、邮编会话，还有版式一变就坏的解析器，都是你的。这些都得自己动手，还不一定搞得定。官方客户端把 Bearer 令牌发到 <code>https://scrapeapi.pangolinfo.com</code>，读的是文档里的 JSON。概览写明，代理、页面访问、邮编定位和解析在那一侧处理。</p>
</details>

<details>
<summary>这个仓库会调哪些端点？</summary>

<p><code>POST /api/v1/scrape</code>，解析器是 <code>amzProductDetail</code>，可选 <code>amzReviewV2</code>、<code>amzKeyword</code>、<code>amzBestSellers</code>。跟卖是 <code>POST /api/v1/scrape/follow-seller</code>。评论、关键词和热卖榜默认关闭，你打开才调用。参考页在上面的接口一节。</p>
</details>

<details>
<summary>提醒会发到哪里？</summary>

<p>可以开 webhook、邮件、飞书或 Lark、企业微信，或者一条可选的 Apprise URL。见上面的「提醒」。正文会写盯的是谁、哪些字段变了、短摘要和建议。没有变化不发，<code>demo</code> 也不发。URL 和密码放环境变量，不要放进 git。</p>
</details>

<details>
<summary>能发到个人微信吗？</summary>

<p>不能走官方的个人微信或公众号接口。这个仓库可以发到企业微信群机器人、你已经在跑的通用 webhook，或者你自己配的 Apprise URL。现实里就是这几条路。</p>
</details>

<details>
<summary>这些建议是不是代表亚马逊会怎么处理？</summary>

<p>不是。建议是给盯着这个 ASIN 的人先看一眼：去对购物车那一行，决定守价还是跟价，公开回复之前先把新的低星评论读完。它不是官方政策，也不保证结果。</p>
</details>

<details>
<summary>ASIN 一多，怎么撑？</summary>

<p>多一个 ASIN 还是同一种请求，不是再写一套选择器。积点按文档里的单次费率累加，以 <code>pointCost</code> 为准。这个运行器是同步、逐个请求的，适合每天一次的 Action。需要回调和更高并发时，文档里的路是异步接口。人多、列表大、要共享工作区，用 AMZ Data Tracker。</p>
</details>

<details>
<summary>这个 GitHub 仓库和 AMZ Data Tracker 有什么差别？</summary>

<p>这个仓库是开源参考运行器。Tracker 是用来管关注对象、定时追踪任务、历史和导出的产品。想看清接口和 diff，或者自己跑任务、提醒发到自己的邮箱或群，用这个仓库。团队要的是那套工作区，用 Tracker。</p>
</details>

<details>
<summary>本地怎么跑？</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> 不需要密钥，也不会发送。真跑的话，复制 <code>.env.example</code> 和 <code>config/watchlist.example.json</code>，填上令牌，换成真实 ASIN，把 <code>example</code> 设为 false。只给想用的提醒渠道加变量。</p>
</details>

<details>
<summary>GitHub Actions 里还没加 API 密钥会怎样？</summary>

<p>监控工作流会打印密钥缺失，然后以退出码 0 结束。它不调用接口，也不发通知。缺少 <code>config/watchlist.json</code> 时也一样。测试工作流不需要密钥。</p>
</details>

<details>
<summary>怎么知道购物车变了？</summary>

<p>看跟卖行的 <code>isFeatured</code>，并对照商品详情的 <code>seller</code>。把 <code>our_seller</code> 设成你的卖家名后，提醒会写成 featured offer 从你这里移走。文档里的响应没有单独的 buy box 字段。</p>
</details>

<details>
<summary>amazon.com、amazon.co.uk 和其他站点都能盯吗？</summary>

<p>可以，用文档里的 <code>site</code>：<code>amz_us</code>、<code>amz_uk</code>、<code>amz_de</code>、<code>amz_jp</code>、<code>amz_fr</code>、<code>amz_it</code>、<code>amz_es</code>、<code>amz_ca</code>、<code>amz_au</code>、<code>amz_mx</code>、<code>amz_sa</code>、<code>amz_ae</code>、<code>amz_br</code>。需要稳定的配送文案时，传一个和站点匹配的邮编。卖家口头说的是 amazon.com、amazon.co.uk 这些店面。请求字段是 <code>site</code>，除非你自己传 <code>url</code>。</p>
</details>

<details>
<summary>历史图表和 Excel 导出在哪？</summary>

<p>在 AMZ Data Tracker。这个运行器只保留你跑出来的 SQLite 和 JSON 快照。它不画图，也不带表格导出。</p>
</details>

## 相关项目

| 项目 | 是什么 |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | 官方示例，以及托管采集接口旁边的开源关键词页解析器 |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | 跟卖接口示例 |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | 做亚马逊评论研究的 MCP 服务 |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | 接到 Pangolinfo 亚马逊工具的 MCP |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | 建在评论采集之上的 VOC 技能 |
| [pangolinfo.com](https://www.pangolinfo.com) | 产品站 |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | 接口文档 |
| [给 agent 的文档索引](https://docs.pangolinfo.com/llms.txt) | 官方文档索引 |

## 许可证

[MIT](LICENSE)。Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

本仓库里的示例夹具和截图都由这些夹具生成。不是站点上的实时结果。
