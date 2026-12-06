<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <b>日本語</b> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">Amazon 競合モニター</h1>

<p align="center">Amazon の価格、Buy Box、ハイジャッカー、BSR、低評価を、Pangolinfo の構造化 ASIN API で追うオープンソースの Python / GitHub Actions ツールです。</p>

<p align="center">
  <a href="#quick-start">クイックスタート</a> ·
  <a href="#why-structured-asin-apis-beat-html-watchers">なぜ API か</a> ·
  <a href="#what-it-detects">検知する変化</a> ·
  <a href="#alerts--channels">通知</a> ·
  <a href="#api-endpoints--architecture">API と構成</a> ·
  <a href="#self-hosted-repo-vs-amz-data-tracker">Tracker</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT ライセンス" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub Actions のテスト状態" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Amazon 出品者が知りたいのは、たいてい次の五つです。競合は値下げしたか。カート（Buy Box、API では featured offer）を失ったか。出品に新しいハイジャッカー（hijacker / follow seller、相乗り）が乗ったか。BSR は悪化したか。星1と星2が増えたか。

[changedetection.io](https://github.com/dgtlmoon/changedetection.io) のような汎用 HTML 監視に商品 URL を向けるやり方は、長くもちません。プロキシ、セレクタ、対ボット対策を自分で抱え、それでも次のレイアウト変更で落ちます。カルーセルや郵便番号ごとの配送文が動いただけでも通知が来ます。

このリポジトリは構造化データで追います。[Pangolinfo の Scraper API](https://www.pangolinfo.com/) を定期的に呼び、SQLite と JSON にスナップショットを残し、必要な項目だけを比較して、Slack / webhook、メール、Feishu / Lark、WeCom、Apprise に通知します。Amazon の HTML は取りません。既定の経路にサードパーティのパッケージはなく、ライセンスは MIT です。

<p align="center">
  <img alt="Amazon 競合チェックの図。ASIN、サイトコード、郵便番号、セラー名のウォッチリストを scrapeapi.pangolinfo.com の Pangolinfo に送る。構造化 API は価格、星、セラー、BSR、相乗りオファー、レビューの JSON を返す。モニターは前回のスナップショットと比べ、短い要約を書き、有効なチャネルに通知し、次に見るポイントを添える。変化がなければ送らない。ラベルは例で、Amazon の HTML は取得しない。" src="assets/hero.png" width="100%">
</p>

---

## クイックスタート {#quick-start}

**Python 3.11 以上**が必要です。既定の構成にサードパーティのパッケージはありません（Apprise は任意です）。

### 1. オフラインのデモを動かす

ローカルのフィクスチャで差分と通知文を見ます。API は呼ばず、通知も送りません。

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

### 2. 本番のチェックを1回走らせる

トークンは [tool.pangolinfo.com](https://tool.pangolinfo.com/) か、`POST https://scrapeapi.pangolinfo.com/api/v1/auth` で取ります。[Free プラン](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)は 60 クレジットです。実際の消費はレスポンスの `pointCost` で照合してください。

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# .env に PANGOLINFO_API_KEY を書く
# config/watchlist.json の ASIN を本物にし、"example" を false にする
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

> **安全側の既定：** `PANGOLINFO_API_KEY` が空なら、`run` は API を呼ばずに終了コード `0` で終わります。`"example": true` の対象はスキップされるので、同梱サンプルでクレジットは減りません（上書きは `--allow-examples`）。最初に成功したスナップショットは基準線で、通知は出ません。

### 3. スナップショットを比べるか、テストを走らせる

```bash
# 手元のスナップショットを2つ比べる
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json

# ユニットテスト
PYTHONPATH=src python -m unittest discover -s tests -v
```

編集可能インストールは `pip install -e .` です。Apprise を使うなら `pip install -e '.[apprise]'`。

### 4. GitHub Actions で定期実行する

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) は毎日 `06:00 UTC` に動き、手動実行もできます。リポジトリの設定に `PANGOLINFO_API_KEY` と、使う通知のシークレットを追加します。ジョブが読むのは `config/watchlist.json` です。このパスは `.gitignore` に入っていて、コミット済みの例は `"example": true` のままなので、Action が読むファイルではありません。キーか `config/watchlist.json` が無いときは、ワークフローは `0` で終了し、API を呼びません。Apprise がジョブに入るのは `APPRISE_URLS` があるときだけです。

任意の Actions シークレット：`WEBHOOK_URL`、`SMTP_HOST`、`SMTP_PORT`、`SMTP_USERNAME`、`SMTP_PASSWORD`、`SMTP_FROM`、`SMTP_TO`、`SMTP_STARTTLS`、`SMTP_SSL`、`FEISHU_WEBHOOK_URL`、`FEISHU_WEBHOOK_SECRET`、`FEISHU_KEYWORD`、`WECOM_WEBHOOK_URL`、`WECOM_MENTIONED`、`APPRISE_URLS`、`NOTIFY_PLUGINS`。

---

## 構造化 ASIN API が HTML 監視より向いている理由 {#why-structured-asin-apis-beat-html-watchers}

Amazon の商品ページは、安定した台帳ではなく動く店頭です。配送予定は郵便番号で変わり、カルーセルは回り続けます。相乗りオファーは行です（`condition`、`price`、`shipsFrom`、`soldBy`、`isFeatured`）。ページ全体の HTML 差分では、その行をきれいに取り出せません。

Pangolinfo の [Amazon Scraper API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) では、プロキシ、対ボット、郵便番号、レイアウトの解析は API 側に残ります。送るのは ASIN とマーケットプレイスのコードで、返る JSON の形は揃います。

<p align="center">
  <img alt="汎用の HTML ページ監視と、この ASIN モニターの比較。" src="assets/comparison.png" width="100%">
</p>

| | 汎用 HTML 監視（例: changedetection.io） | このモニター |
| --- | --- | --- |
| **設定するもの** | 商品 URL と、壊れやすい CSS セレクタやブラウザ手順 | ASIN、`site`（例: `amz_us`）、任意の郵便番号 |
| **通知の意味** | マークアップが変わった（広告、バナー、レイアウトが多い） | 項目が動いた：価格、打ち消し線価格、在庫、Buy Box、ハイジャッカー / follow seller、BSR、レビュー |
| **プロキシと解析** | 自分で維持する。HTML が変わると壊れる | Pangolinfo の API が担う |
| **Buy Box** | セレクタがまだ拾える文字列 | 相乗り行の `isFeatured`。Buy Box 専用の項目はない |
| **分岐できる失敗** | タイムアウト、またはブロックページを含みうるハッシュ | `9200` タイムアウト、`9204` 見つからない、`9206` リダイレクト |
| **ASIN を増やす** | ページアダプタとプロキシがもう一段増える | 13 の Amazon マーケットプレイスで同じ JSON リクエスト |
| **変化のあと** | 生の差分かハッシュ | 短い要約、動いた項目、次に見るポイント |

---

## 検知できること：価格、Buy Box、ハイジャッカー、BSR、低評価 {#what-it-detects}

図と例は [`examples/fixtures/cases`](examples/fixtures/cases) のローカルフィクスチャです（`B0EXAMPLE1` など）。実在の出品ではありません。次に見るポイントは切り分けの手がかりであり、Amazon の公式ポリシーではありません。

### 1. カート（featured offer）をハイジャッカーに渡した

<p align="center">
  <img alt="前後の図。amz_us で Northline Home が $29.99 の featured offer を失い、Harbor Goods が $24.99 で取得する。" src="assets/case-featured-offer.png" width="100%">
</p>

- **見ているもの：** `amzProductDetail` と [Follow Seller API](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI) の `seller`、`price`、相乗り行（`isFeatured`、`soldBy`、`price`）。
- **起きたこと：** `amz_us` で Harbor Goods が `$24.99` で `isFeatured` を取り、Northline Home は `$29.99` のまま残る。
- **次に見ること：** 価格、配送速度、セラー指標を新しい featured 行と突き合わせてから、合わせるか据え置くかを決める。Buy Box を失ったと書きたいときは `our_seller` を設定する。

### 2. 競合の値下げと打ち消し線価格

<p align="center">
  <img alt="前後の図。amz_uk で Thames Lighting が £34.99 から £27.50 に下がり、List Price £39.99 が付く。" src="assets/case-price-drop.png" width="100%">
</p>

- **見ているもの：** `amzProductDetail` の `price` と `strikethroughPrice`（`List Price`、`UVP`、`Statt`）。
- **起きたこと：** `amz_uk` で Thames Lighting は featured のまま、価格が `£34.99` から `£27.50` になり、`List Price £39.99` が現れる。
- **次に見ること：** 下がったのが featured offer か相乗りの1行かを確認し、恒久的な値下げとみなす前に `strikethroughPrice` を読む。

### 3. 新しいハイジャッカー / follow seller が現れる

<p align="center">
  <img alt="前後の図。amz_de に Nordlicht Markt が 21,99€ の New で現れ、featured ではない。" src="assets/case-new-seller.png" width="100%">
</p>

- **見ているもの：** 相乗りの識別子（`soldBy`、`options`、`shipsFrom`）と各行の価格。
- **起きたこと：** `amz_de` で Nordlicht Markt が `21,99€`（New）で乗り、Beispiel Handel の `24,99€` を下回るが `isFeatured` は取らない。
- **次に見ること：** 動く前に状態、配送、フルフィルメントを読む。安いオファーが必ず Buy Box を取るわけではない。

### 4. BSR が下がる

<p align="center">
  <img alt="前後の図。amz_jp の Electronics BSR が #1,240 から #4,890 に下がる。" src="assets/case-bsr.png" width="100%">
</p>

- **見ているもの：** `bestSellersRankItems[].text`。無いときは `bestSellersRank`。
- **起きたこと：** `amz_jp` の Electronics が `#1,240` から `#4,890` になる（数字が大きいほど順位は悪い）。価格とセラーは動かない。
- **次に見ること：** カテゴリを確認し、最近のレビューを見てから広告を変える。配送文を比べるなら、実行間で `zipcode` を固定する。

### 5. 低評価が増える

<p align="center">
  <img alt="前後の図。amz_es で星1の割合が 4% から 11% になり、低評価のレビュー ID が2件増える。" src="assets/case-reviews.png" width="100%">
</p>

- **見ているもの：** `ratingDistribution`、`star`、`rating`。レビュー取得を有効にしたときは [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI)（`amzReviewV2`）の新しい `reviewId`。
- **起きたこと：** `amz_es` で星1の割合が `4%` から `11%` になる（既定のしきい値は `+5` ポイント）。星は `4.5 → 4.2`。低評価が2件現れる。
- **次に見ること：** 出品を直したり公開返信したりする前に、新しい星1と星2を読む。割合の跳ねは `amzReviewV2` を切っていても見える。有効にすると id、タイトル、日付が加わる。

### CLI とレポートの例

<p align="center">
  <img alt="python -m amazon_competitor_monitor demo のターミナル出力。" src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="同じ demo コマンドから描いた要約カード。" src="assets/screenshot-report.png" width="100%">
</p>

全文は [`examples/sample-report.md`](examples/sample-report.md) です。再生成は `PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md`。

---

## ウォッチリストの設定 {#watchlist-configuration}

形は `config/watchlist.example.json` にあります。シークレットはウォッチリストに置かないでください。ローダーは、その JSON に書かれた API キー、トークン、webhook URL、パスワードを拒否します。Feishu、WeCom、Apprise の値も同じです。`.env` か GitHub Actions のシークレットに置きます。

各対象には `id`、`asin`（英数字 10 文字）、`site`、任意の `zipcode`、任意の `our_seller`（`soldBy` と商品詳細の `seller` に突き合わせる）があります。スイッチは商品詳細、相乗り、レビュー、キーワード、ベストセラーです。レビューは既定でオフです（`page_count` は 1–10、`filter_by_star` は `critical` や `one_star` など）。キーワードとベストセラーも、有効にするまではオフで、有効にしたら `content` か `url` が必要です。

しきい値は対象の横にあります。`negative_review_percentage_points`（既定 `5`）と `new_critical_reviews`（既定 `2`）です。

スナップショットは `data/monitor.sqlite3` と `data/snapshots/` に落ちます（どちらも gitignore 対象です）。

---

## 通知チャネル {#alerts--channels}

変化がなければ何も送りません。チャネルは一つでも複数でも有効にできます。`config/notify.json` が無いときは、そのチャネルの環境変数が揃うと有効になります。明示的な一覧が要るときは `config/notify.example.json` を `config/notify.json` にコピーします。そのファイルで `enabled: false` なら、環境変数があってもオフのままです。ファイルに書くのは `url_env` や `password_env` のような変数名です。生の URL やパスワードはローダーが拒否します。

通知本文は英語です。CLI のレポートと同じ文言です。

| チャネル | 環境変数 | 送られるもの |
| --- | --- | --- |
| **Webhook / Slack** | `WEBHOOK_URL` | JSON。`text` は文章なので Slack の incoming webhook でそのまま読める。`changes` はフラットな項目一覧。`alerts` は ASIN ごとに `watched`、`fields`、`summary`、`suggestions` を持つ。 |
| **メール（SMTP）** | `SMTP_HOST`、`SMTP_FROM`、`SMTP_TO`（通常は `SMTP_USERNAME` と `SMTP_PASSWORD` も） | 同じ文章の通知。ポートは既定 `587` で STARTTLS。暗黙の TLS（多くは `465`）は `SMTP_SSL=true` かつ `SMTP_STARTTLS=false`。SMTP が中途半端だと、API を呼ぶ前に止まります。 |
| **Feishu / Lark** | `FEISHU_WEBHOOK_URL`（任意で `FEISHU_WEBHOOK_SECRET`、`FEISHU_KEYWORD`） | カスタムボットのテキスト。`notify.json` の `lark` は `feishu` の別名。本文は 15,000 バイトで切る。これはこのリポジトリの安全上限で、Feishu の公式上限ではない。全文は標準出力と webhook JSON に残る。 |
| **WeCom（企业微信）** | `WECOM_WEBHOOK_URL`（任意で `WECOM_MENTIONED` の userid または `@all`） | グループボットのテキスト。2048 バイト以内に収める。`notify.json` の `wechat_work` は `wecom` の別名。 |
| **Apprise** | `APPRISE_URLS` | Discord、Telegram、Teams、PagerDuty など、Apprise が既に対応する URL への任意の橋。`pip install -e '.[apprise]'` で入れる。 |

個人 WeChat はこのリポジトリのチャネルではありません。公式の個人 WeChat API はありません。使うなら WeCom のグループボット、すでに動かしている webhook ブリッジ、または Apprise です。

一つのチャネルが失敗しても、残りは試します。そのあとプロセスは非ゼロで終了します。スナップショットは保存済みなので、同じ変化は次回には検出されません。

### 通知プラグインを足す

差分エンジンには触りません。モジュールを `PYTHONPATH` に置き、`NOTIFY_PLUGINS`（カンマ区切り）に名前を書きます。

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

## API エンドポイントと構成 {#api-endpoints--architecture}

<p align="center">
  <img alt="リファレンスモニターの構成図。" src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="定期実行 1 回のフローチャート。" src="assets/flowchart.png" width="100%">
</p>

**ベース URL：** `https://scrapeapi.pangolinfo.com` · **認証ヘッダー：** `Authorization: Bearer <token>`

| ジョブ | エンドポイント | パーサー | ドキュメント上の JSON クレジット |
| --- | --- | --- | --- |
| 商品詳細 | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| 相乗り | `POST /api/v1/scrape/follow-seller` | レスポンスの `parserType` `amzFollowSeller` | 1 |
| レビュー（任意） | `POST /api/v1/scrape` | `amzReviewV2` | 概要では 5。`pageCount` があるときは 1 ページあたり 5 |
| キーワード（任意） | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| ベストセラー（任意） | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

相乗りリクエストは `parserName` を送りません。送るのは `bizContext.asin` と `site`、サイト URL を置くときは `follow_seller_url` です。`/dp/` の商品 URL はこのエンドポイントに送りません。商品詳細は `parserName` `amzProductDetail` と `format: "json"` を送り、`site` と `content` の ASIN、または自分で渡す `url` を使います。

課金はレスポンスの `pointCost` と照合してください。プラン料金は[料金ページ](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)にあります。

**マーケットプレイス（13）：** `amz_us`、`amz_uk`、`amz_de`、`amz_jp`、`amz_fr`、`amz_it`、`amz_es`、`amz_ca`、`amz_au`、`amz_mx`、`amz_sa`、`amz_ae`、`amz_br`。ドキュメントの郵便番号の例であり、閉じた一覧ではありません。`10041`（米国）、`W1S 3AS`（英国）、`80331`（ドイツ）、`100-0004`（日本）、`28001`（スペイン）、`03001-000`（ブラジル）。

**エラー：** `9204`（そのマーケットプレイスに ASIN が無い）と `9206`（リダイレクト）は記録し、再試行しません。失敗したセクションは、出品が空になったようには比較しません。`9200`（タイムアウト）と切れた接続は 1 回再試行します。`1004`（トークンが無効）と `2001`（クレジット不足）、およびクライアントがアカウントレベルとして扱う他のコードは、実行を止めます。

**保存する項目：** 商品詳細は `asin`、`title`、`price`、`strikethroughPrice`、`star`、`rating`、`brand`、`seller`、`shipper`、`delivery`、`inStock`、`followSeller`、`sales`、`ratingDistribution`、`category_name`、`parentAsin`、`bestSellersRank`、`bestSellersRankItems`。相乗り行は `options`、`price`、`delivery`、`shipsFrom`、`soldBy`、`hasSoldByLink`、`isFeatured`（featured でない行では `isFeatured` が省略されることがあります）。レビューは `reviewId`、`star`、`title`、`date`、`purchased`。本文と著者は意図的に残しません。

このランナーの呼び出しは同期で、定期のウォッチリストに向いています。100 件を超える同時リクエストは、Pangolinfo の [Async API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) がドキュメント上の経路です。キーワードとベストセラーは、1 回の呼び出しが返す 1 ページだけを見ます。`nextPage` はたどりません。[キーワード検索](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search)と[ベストセラー](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers)を参照してください。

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

`B0EXAMPLE1` はこのリポジトリのフィクスチャ ID であり、実在の ASIN ではありません。

---

## 自前のリポジトリと AMZ Data Tracker {#self-hosted-repo-vs-amz-data-tracker}

このリポジトリは、自分で動かすオープンソースのランナーです。履歴、チャート、共有ウォッチリスト、Excel または JSON の書き出しがあるホストされた作業場が要るときは **AMZ Data Tracker** を使います。課金プランは Scraper API と共通です。

| | このリポジトリ | AMZ Data Tracker |
| --- | --- | --- |
| **動く場所** | 自分のマシンか GitHub Actions | Pangolinfo 上のホストされた製品 |
| **得られるもの** | ウォッチリスト、定期取得、SQLite/JSON の差分、自分のチャネルへの通知 | ウォッチ対象、定期タスク、履歴、チームの書き出し |
| **チャートと Excel** | 必要ならスナップショットの上に作る | 製品に含まれる |
| **クレジット** | Scraper API の `pointCost`（商品詳細と相乗りはドキュメント上それぞれ 1 クレジット） | Tracker の FAQ では 1 ページあたり 1.5 クレジット |

**Tracker とスキル：** [入門（中国語）](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) · [ウォッチリスト（中国語）](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement) · [タスク（中国語）](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement) · [FAQ（中国語）](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq) · [共通プラン（英語）](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) · [Daily Competitor Radar（英語）](https://docs.pangolinfo.com/en-help-center/skills) · [スキル（中国語）](https://docs.pangolinfo.com/cn-help-center/skills)

---

## FAQ {#faq}

<details>
<summary>Amazon の価格追跡に changedetection.io などの HTML 監視を使わないのはなぜですか？</summary>
<p>HTML 監視はページのマークアップを比べるので、広告、カルーセル、郵便番号ごとの配送文が価格と同じ通知に混ざります。相乗り行も <code>isFeatured</code> も返りません。プロキシとセレクタも自分のままです。このモニターは ASIN と <code>site</code> を Pangolinfo に送り、JSON を読みます。</p>
</details>

<details>
<summary>Amazon の Buy Box と出品ハイジャッカーはどう監視しますか？</summary>
<p><code>config/watchlist.json</code> で follow seller を有効にし、<code>our_seller</code> にストア名を入れます。モニターは相乗り行の <code>isFeatured</code> を商品詳細の <code>seller</code> と並べて見ます。別のセラーが featured offer を取ったとき、または新しいハイジャッカー（follow seller）が ASIN に現れたときに通知します。</p>
</details>

<details>
<summary>どの Amazon マーケットプレイスに対応していますか？</summary>
<p>これらの呼び出しのドキュメントにある 13 コードです。<code>amz_us</code>、<code>amz_uk</code>、<code>amz_de</code>、<code>amz_jp</code>、<code>amz_fr</code>、<code>amz_it</code>、<code>amz_es</code>、<code>amz_ca</code>、<code>amz_au</code>、<code>amz_mx</code>、<code>amz_sa</code>、<code>amz_ae</code>、<code>amz_br</code>。配送文を安定させたいときは、マーケットプレイスに合う <code>zipcode</code> を渡します。</p>
</details>

<details>
<summary>定期チェック 1 回の API クレジットはいくらですか？</summary>
<p>商品詳細と相乗りの JSON はドキュメント上それぞれ 1 クレジットなので、成功した組は任意の呼び出しの前に ASIN あたり 2 クレジットです。レビューは API 概要で 5、<code>pageCount</code> があるときは 1 ページあたり 5 です。キーワードとベストセラーはそれぞれ 1 です。請求はレスポンスの <code>pointCost</code> と照合してください。Free プランは 60 クレジットとドキュメントにあります。</p>
</details>

<details>
<summary>Slack、Feishu、WeCom、個人 WeChat に通知できますか？</summary>
<p>Slack は <code>WEBHOOK_URL</code> です。メール、Feishu / Lark、WeCom のグループボット、Apprise（Discord、Telegram、Teams など）がほかの組み込み経路です。個人 WeChat に公式 API はありません。WeCom のグループボット、すでに動かしている webhook ブリッジ、または Apprise を使います。</p>
</details>

<details>
<summary>この GitHub リポジトリと AMZ Data Tracker のどちらを使えばよいですか？</summary>
<p>自分のスケジュールで Python を動かし、スナップショットをディスクに置き、自分の受信箱やチャットに通知するならこのリポジトリです。ホストされた作業場、履歴、チャート、Excel または JSON の書き出しが要るなら AMZ Data Tracker です。</p>
</details>

---

## 関連プロジェクト {#related-projects}

| プロジェクト | 内容 |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | 公式 Scraper API の例と、公開されているキーワードページのパーサー |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Follow Seller API の例 |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Amazon レビュー調査用の MCP サーバー |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Pangolinfo の Amazon ツールへの MCP ブリッジ |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | レビュー収集の上に載るボイス・オブ・カスタマーのスキル |
| [pangolinfo.com](https://www.pangolinfo.com) · [API ドキュメント](https://docs.pangolinfo.com) · [llms.txt](https://docs.pangolinfo.com/llms.txt) | 公式サイト、API リファレンス、エージェント向けドキュメント索引 |

## ライセンス {#license}

[MIT](LICENSE) © 2026 PANGOLIN INFO TECH PTE. LTD.
