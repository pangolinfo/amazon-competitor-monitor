<!--
Amazon 競合監視, 価格追跡, カート, Buy Box, 相乗り, ランキング, 低評価レビュー, 構造化API, HTML監視との違い, Pangolinfo, ASINウォッチリスト, Amazon.co.jp
-->

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <b>日本語</b> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">Amazon 競合モニター</h1>

<p align="center">ASIN の価格・カート・相乗り・ランキング・レビューを、Pangolinfo の公式な構造化 API で追う。</p>

<p align="center">
  <a href="#why">なぜページ監視では足りないか</a> ·
  <a href="#scope">このリポジトリ</a> ·
  <a href="#compare">比較</a> ·
  <a href="#api">API とフィールド</a> ·
  <a href="#architecture">構成</a> ·
  <a href="#run">実行</a> ·
  <a href="#cases">事例</a> ·
  <a href="#tracker">Data Tracker との違い</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT ライセンス" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub Actions のテスト状態" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Amazon の競合監視で売り手が知りたいのは、だいたい次の五点です。競合が値下げしたか。カートが相乗りに移ったか。同じ ASIN に新しい出品者が現れたか。ランキングが落ちたか。星1・星2のレビューが増えたか。

[changedetection.io](https://github.com/dgtlmoon/changedetection.io) のようなページ変化検知は、URL の HTML を見ます。プロキシもセレクタも自分持ちで、通知の意味は「ページが変わった」です。変わった中身はカルーセルかもしれないし、別の郵便番号の配送文かもしれません。[Pangolinfo](https://www.pangolinfo.com) の API は ASIN に対して価格、参考価格、在庫、評価、出品者、BSR、相乗りオファー、レビューを JSON で返します。このリポジトリはそのフィールドを保存して差分を出します。

<p align="center">
  <img alt="Amazon 競合監視の図。ASIN とサイトコードのウォッチリストを scrapeapi.pangolinfo.com に送り、価格・星評価・出品者・BSR・相乗りオファーなどの JSON を受け取り、スナップショットを比較して webhook に渡す。Amazon の HTML は取得しない、と図中に書いてある。" src="assets/hero.png" width="100%">
</p>

## なぜページ監視では足りないか {#why}

商品 URL をページ監視に入れるのは最初だけ簡単で、その後の保守が重くなります。

商品ページは安定した台帳ではありません。配送文は郵便番号で変わり、クーポンやレコメンドは毎日動きます。HTML の並びが変わるとセレクタの修正は利用者側です。相乗りは行の一覧です。コンディション、価格、配送、出荷元、販売元、そしてその行がカート（注目オファー）かどうか。ページ全体の差分は、この行を渡しません。

[API 概要](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview)は別の形です。ASIN、キーワード、または商品 URL を送ると構造化 JSON が返ります。同じページには、プロキシ、ページアクセス、郵便番号、解析を Pangolinfo が扱うとあります。レイアウトが変わってもリクエストの `parserName` は `amzProductDetail` のまま、相乗りは follow-seller のエンドポイントのままです。

売り手が気にする三点は、こう分かれます。

- **効率。** 1 回の確認はドキュメントされた JSON 呼び出しです。商品詳細と相乗りの JSON は、それぞれ 1 クレジットと書かれています。ページ全体を落として CSS から価格を拾い直す必要はありません。競合を足すのは、同じ形のリクエストにもう一つ ASIN を足すことです。
- **確実さ。** 応答には `code`、`message`、`pointCost` があります。`9204` はそのマーケットに ASIN が無いという意味で、むやみに再試行しません。`9206` はリダイレクトで、このランナーは行き先の ASIN を自動では取りにいきません。`9200` はタイムアウトです。ページ監視の「変わった」には、この区別がありません。ブロックページも変化に見えます。
- **件数。** 商品詳細、相乗り、キーワード、ベストセラーのドキュメントは同じ 13 のサイトコードを列挙しています。`amz_jp` のほか `amz_us`、`amz_uk`、`amz_de`、`amz_es`、`amz_br` を含みます。[非同期 API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) はコールバック用の経路で、ドキュメント索引はアカウントあたり 100 超の同時リクエスト向けと説明しています。このリポジトリが実行するのは同期呼び出しで、決まった時刻にリストを見るサイズです。

<p align="center">
  <img alt="汎用の HTML ページ監視と、Pangolinfo の構造化 ASIN 監視の比較図。左は商品 URL、マークアップの変化、ページごとのセレクタ、自前のプロキシ。右は ASIN とサイトコードを見て、価格・在庫・出品者・BSR・isFeatured 付きの相乗り行を比較する。速度スコアや稼働率の数字は載せていない。" src="assets/comparison.png" width="100%">
</p>

## このリポジトリ {#scope}

オープンなリファレンス実装です。ウォッチリスト、公式 API、SQLite と JSON のスナップショット、フィールド差分、webhook、GitHub Action。ライセンスは MIT。動く場所は自分のマシンか Actions です。

ホストされた SaaS ではなく、[AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) の置き換えでもありません。共有の監視対象、タスク履歴、チャート、書き出しは Tracker 側です。英語の料金ページは、プランが Scraper API と AMZ Data Tracker で共通だと説明しています。英語の Tracker 入門はこの README を書いた時点では無く、下にリンクした中国語ガイドが開いたページです。

必要なのは Pangolinfo のトークンです。コンソールは [tool.pangolinfo.com](https://tool.pangolinfo.com/)。`POST https://scrapeapi.pangolinfo.com/api/v1/auth` でも長期の Bearer トークンを取得できます。[料金](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)の Free プランは 60 クレジットです。商品詳細の JSON と相乗りは各 1 クレジットなので、レビュー・キーワード・ベストセラーを足す前の成功した組は 2 クレジットです。突合は応答の `pointCost` で行ってください。プラン価格は料金ページを見てください。ここには写しません。

Amazon.co.jp を見るときは `site` を `amz_jp` にします。ドキュメントの郵便番号例は `100-0004` です。

## 比較 {#compare}

| | HTML のページ監視 | このモニター |
| --- | --- | --- |
| 設定するもの | URL。多くの場合 CSS セレクタやブラウザ手順 | ASIN、ドキュメントの `site`、任意の郵便番号 |
| 通知の意味 | 監視した HTML が変わった | ドキュメントのフィールドが変わった。価格、参考価格、在庫、星、レビュー数、出品者、BSR、相乗り、レビュー構成 |
| 解析とプロキシ | 自分で追う | API 概要の記述どおり Pangolinfo 側 |
| カート | セレクタがまだ拾える文字列 | 相乗り行の `isFeatured`。売り手の会話ではカート、または Buy Box |
| 次の ASIN | 別のページ向けアダプタ | 同じ `parserName` と同じエンドポイント |
| 分岐できる失敗 | タイムアウトやハッシュ変化。ブロックページも含む | `9200`、`9204`、`9206` などの `code` |
| 履歴、チャート、チームの書き出し | 自分で作る | ホストされた流れは AMZ Data Tracker。このリポジトリは実行した回のスナップショットを残す |

## API とフィールド {#api}

ベース URL は `https://scrapeapi.pangolinfo.com`。ヘッダは `Authorization: Bearer <token>` と `Content-Type: application/json`。

| 用途 | リクエスト | パーサ | ドキュメント上の JSON クレジット |
| --- | --- | --- | --- |
| 商品詳細 | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| 相乗り | `POST /api/v1/scrape/follow-seller` | 応答例の `parserType` は `amzFollowSeller` | 1 |
| レビュー（任意） | `POST /api/v1/scrape` | `amzReviewV2` | 概要は 5。レビューページは `pageCount` をページあたり 5 とも書く |
| キーワード（任意） | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| ベストセラー（任意） | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

商品詳細は `format: "json"` です。`site` と `content`（ASIN）を渡すか、自分で用意した `url` を渡します。`bizContext.zipcode` は任意で、マーケットと一致させます。例としてドキュメントにあるのは `10041`（米国）、`W1S 3AS`（英国）、`80331`（ドイツ）、`100-0004`（日本）、`28001`（スペイン）、`03001-000`（ブラジル）です。閉じた一覧ではありません。

相乗りは `bizContext.asin` と、`site` またはサイトの `url` を送ります。このランナーは `follow_seller_url` が無い限り `site` を送ります。`/dp/` の URL は相乗りエンドポイントには渡しません。

商品詳細・相乗り・キーワード・ベストセラーでドキュメントされているサイトコードは `amz_us`、`amz_de`、`amz_uk`、`amz_jp`、`amz_fr`、`amz_it`、`amz_es`、`amz_ca`、`amz_au`、`amz_mx`、`amz_sa`、`amz_ae`、`amz_br` です。

商品詳細からスナップショットに残すフィールド（応答にあれば）: `asin`、`title`、`price`、`strikethroughPrice`（`key`、`value`、任意の `tip`）、`star`、`rating`、`brand`、`seller`（`name`、`id`、`link`、`hasLink`）、`shipper`、`delivery.deliveryTime`、`delivery.fastestDelivery`、`inStock`、`followSeller`、`sales`、`ratingDistribution`（`star`、`percentage`）、`category_name`、`parentAsin`、`bestSellersRank`、`bestSellersRankItems`（`link`、`text`）。`bestSellersRankItems` は公式レスポンス例に、文字列の `bestSellersRank` と並んで出ます。

相乗りの行: `options`、`price`、`delivery`、`shipsFrom`、`soldBy`、`hasSoldByLink`、`isFeatured`。ドキュメントでは、注目オファーでない行は `isFeatured` を省略することがあります。売り手がカートと呼ぶものが、このフィールドです。

レビューのスナップショットに残すのは `reviewId`、`star`、`title`、`date`、`purchased` だけです。本文、投稿者名、アバターは入れません。

`9204` と `9206` は記録しますが再試行しません。失敗したセクションを「出品が空になった」とは扱いません。`9200` と接続断は 1 回だけ再試行します。トークン無効（`1004`）やクレジット不足（`2001`）は実行を止めます。

```bash
curl -X POST "https://scrapeapi.pangolinfo.com/api/v1/scrape" \
  -H "Authorization: Bearer $PANGOLINFO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "site": "amz_jp",
    "content": "B0EXAMPLE4",
    "parserName": "amzProductDetail",
    "format": "json",
    "bizContext": {"zipcode": "100-0004"}
  }'
```

`B0EXAMPLE4` はこのリポジトリのフィクスチャ用 ID で、実在の出品ではありません。商品詳細ドキュメントの curl は `/dp/` URL も示していて、どちらもドキュメントされた形です。キーワードとベストセラーは [keyword search](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search) と [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers) です。このランナーが見るのは 1 リクエストで返った 1 ページだけで、`nextPage` は辿りません。

ライブのランキング文は、そのマーケットのパーサが返した文字列です。フィクスチャの英文は例です。

## 構成 {#architecture}

<p align="center">
  <img alt="リファレンス実装の構成図。JSON のウォッチリストがランナーに入り、example の対象と API キー無しはスキップされる。クライアントは Bearer トークンで scrapeapi.pangolinfo.com を呼ぶ。パーサは amzProductDetail、相乗りエンドポイント、amzReviewV2、amzKeyword、amzBestSellers。スナップショットは SQLite と JSON。差分のあとテキストレポートと webhook を出す。" src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="1 回の定期実行の流れ。ウォッチリストを読み example を飛ばす。API キーが無ければ終了コード 0。商品詳細と相乗りを取り、レビューは任意。SQLite と JSON に保存し、フィールドが変わったときだけ webhook を送る。9204 と 9206 は再試行せず、9200 は 1 回、1004 と 2001 は実行を止める、と注記がある。" src="assets/flowchart.png" width="100%">
</p>

## 実行 {#run}

Python 3.11 以上。外部パッケージはありません。

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` はラベル付きフィクスチャの差分だけで、API は呼びません。レポートの数字は例です。

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# .env にトークンを入れる。watchlist.json の ASIN を本物に替え、example を false にする。
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

`PANGOLINFO_API_KEY` が空なら `run` は終了コード 0 で、リクエストしません。`"example": true` の対象も同じように飛ばすので、同梱サンプルがクレジットを使いません。`--allow-examples` はこれを外します。架空の ASIN は課金される `9204` になり得ます。

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/04-bsr-decline/before.json \
  --after examples/fixtures/cases/04-bsr-decline/after.json
```

テスト:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

`pip install -e .` のあと `amazon-competitor-monitor demo` でも動きます。

## ウォッチリスト

形は `config/watchlist.example.json` です。秘密情報はファイルに書きません。ローダーは `api_key` と `webhook_url` を拒否します。トークンは `PANGOLINFO_API_KEY`、通知は `WEBHOOK_URL` です。

各対象は `id`、`asin`（英数字 10 文字）、`site`、任意の `zipcode`、任意の `our_seller`（`soldBy` と商品詳細の出品者名に突き合わせる）、そして商品詳細・相乗り・レビュー・キーワード・ベストセラーのスイッチです。レビューは既定でオフです。`page_count` は 1 から 10。`filter_by_star` はドキュメントの値で、`critical` と `one_star` を含みます。キーワードとベストセラーを有効にするときは `content` か、自分で用意した `url` が必要です。

アラート:

- `negative_review_percentage_points`（既定 5）: `ratingDistribution` の星1または星2の割合が、このポイント以上上がったとき。
- `new_critical_reviews`（既定 2）: `star` のテキストが 2 以下に読める、新しい review id の件数。

Webhook は JSON の HTTP POST です。本文に `text`（Slack の incoming webhook が表示できる）、`changes`、`example`、`change_count` があります。変化が無ければ送りません。メール送信はありません。

スナップショットは `data/monitor.sqlite3` と `data/snapshots/` です。`data/` は gitignore です。

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) がユニットテストです。

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) は毎日 UTC 06:00 と、手動実行です。secret `PANGOLINFO_API_KEY` が無いとき、または `config/watchlist.json` が無いときは、終了コード 0 で API を呼びません。リポジトリ内の例は `example: true` のままです。Action が読むのは別ファイルの `config/watchlist.json` です。任意の secret は `WEBHOOK_URL` です。

## 事例 {#cases}

以下の数字はすべて [`examples/fixtures`](examples/fixtures/cases) の**例示フィクスチャ**です。`B0EXAMPLE1` のような ASIN と出品者名は差分テスト用で、実売の出品でも実績でもありません。

### カートが相乗りに移った

<p align="center">
  <img alt="米国サイトの例。前は Northline Home が 29.99 ドルで isFeatured。後は Harbor Goods が 24.99 ドルで注目オファーになり、Northline Home は 29.99 ドルのまま一覧に残る。今の注目オファーと価格と配送を比べる、と注記がある。フィクスチャでありライブ出品ではない。" src="assets/case-featured-offer.png" width="100%">
</p>

**見るもの。** 自分の出品者名、商品詳細の `seller` と `price`、相乗り行の `isFeatured`、`soldBy`、`price`。

**API とリポジトリ。** 商品詳細（`amzProductDetail`）と[相乗り API](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI)。関連: [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)、[amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api)。

**例が示していること。** `amz_us` で注目行が Northline Home の $29.99 から Harbor Goods の $24.99 に移ります。Northline Home は $29.99 のまま残ります。商品詳細の出品者と価格も注目オファーに追随します。

**次に見ること。** 価格を動かす前に、今 `isFeatured` の行と自分の価格・配送・出荷元を比べます。カートの話で分岐できるフィールド名は `isFeatured` です。

### 競合が値下げした

<p align="center">
  <img alt="英国 amz_uk の例。Thames Lighting は注目オファーのまま、価格が 34.99 ポンドから 27.50 ポンドに下がり、strikethroughPrice に List Price 39.99 ポンドが出る。フィクスチャ。" src="assets/case-price-drop.png" width="100%">
</p>

**見るもの。** 商品詳細の `price` と `strikethroughPrice`。同じ出品者の相乗り行で、オファー価格が一緒に動いたかも見ます。

**API とリポジトリ。** `amzProductDetail`。[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)。エージェントから同じパーサを呼ぶなら [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp)。

**例が示していること。** `amz_uk` で Thames Lighting は注目のままです。価格は £34.99 から £27.50。`strikethroughPrice` は空から `List Price £39.99` になります。`List Price` はフィールド説明にある英語ラベルで、ドキュメントは UVP と Statt も挙げています。

**次に見ること。** 追随する前に、現在価格と参考価格をセットで読みます。参考価格が出たこと自体は、広告に書いてよい割引額ではありません。

### 新しい相乗りが出た

<p align="center">
  <img alt="ドイツ amz_de の例。前は Beispiel Handel の 24,99 ユーロだけが注目オファー。後は Nordlicht Markt が 21,99 ユーロ、コンディション New で追加されるが注目ではない。フィクスチャ。" src="assets/case-new-seller.png" width="100%">
</p>

**見るもの。** 相乗りの同一性（`soldBy`、`options`、`shipsFrom`）と各行の `price`。

**API とリポジトリ。** 相乗り API。[amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api)。

**例が示していること。** `amz_de` で Beispiel Handel は 24,99€ の注目のままです。Nordlicht Markt が 21,99€、New で現れ、注目ではありません。

**次に見ること。** 新しい行の価格、コンディション、配送を読んでから反応します。安いオファーが ASIN に乗っても、`isFeatured` は別です。

### ランキングが落ちた

<p align="center">
  <img alt="日本 amz_jp の例。bestSellersRankItems が Electronics の 1,240 位から 4,890 位になる。価格は 2,480 円のまま、出品者も同じ。数字が大きいほど順位は悪い、と注記がある。フィクスチャ。" src="assets/case-bsr.png" width="100%">
</p>

**見るもの。** `bestSellersRankItems[].text`（リストが無いときは `bestSellersRank`）。ライブの文言はそのマーケットのパーサが返した文字列です。フィクスチャは英語の例文です。

**API とリポジトリ。** `amzProductDetail`。指定したベストセラーページ上の順位も見るなら `amzBestSellers`。[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)、[amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp)。

**例が示していること。** `amz_jp` の Electronics が #1,240 から #4,890 になります。数字が大きいほど順位は悪いです。フィクスチャでは価格と出品者は変わらないので、通知の理由はランキングです。

**次に見ること。** 順位文のカテゴリを確認し、価格と直近レビューを見てから広告を変えます。配送文は郵便番号に依存するので、比べる実行は同じ郵便番号に揃えます。

### 低評価が増えた

<p align="center">
  <img alt="スペイン amz_es の例。星が 4.5 から 4.2 になり、ratingDistribution の星1が 4% から 11% になる。例示レビュー REXAMPLE001 と REXAMPLE002 が星 1.0 と 2.0 で追加される。フィクスチャであり実在のレビューではない。" src="assets/case-reviews.png" width="100%">
</p>

**見るもの。** 商品詳細の `ratingDistribution`、`star`、`rating`。レビュー取得を有効にしたときは `amzReviewV2` の新しい `reviewId`。

**API とリポジトリ。** 分布は商品詳細。行は[レビュー API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI)（`amzReviewV2`）。次が価格比較ではなく VOC なら [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) と [voc-insight](https://github.com/pangolinfo/voc-insight)。

**例が示していること。** `amz_es` で星1の割合が 4% から 11% に上がります（既定のしきい値は 5 ポイント以上）。星は 4.5 から 4.2。レビュー数は (320) から (328)。フィクスチャの `REXAMPLE001` と `REXAMPLE002` は星1と星2として読めます。タイトルはプレースホルダです。

**次に見ること。** リスティングや公開返信の前に、その星1・星2を読みます。レビュー API を切っていても分布の急増は通知できます。API を足すと id、タイトル、日付が付き、ドキュメントのレビュークレジットがかかります。

同じ五つの確認は、`site` を `amz_jp`、郵便番号を `100-0004` にした Amazon.co.jp の ASIN でもフィールド名は同じです。

## 出力例

<p align="center">
  <img alt="python -m amazon_competitor_monitor demo の端末スクリーンショット。フィクスチャでありライブ結果ではないと明記され、5 つの例示 ASIN で 14 件の変化がある。米国のカート移動、英国の値下げ、ドイツの新しい相乗り、日本の BSR 悪化、スペインの星1増加。" src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="同じ demo コマンドから描いた 5 枚のカード。フィクスチャと明記。カートの移動、英国の値下げと参考価格、ドイツの新しい相乗り、Electronics の順位悪化、星1の増加と星の低いレビュー id 二つ。" src="assets/screenshot-report.png" width="100%">
</p>

テキストは [`examples/sample-report.md`](examples/sample-report.md) です。

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## Data Tracker との違い {#tracker}

| | このリポジトリ | AMZ Data Tracker |
| --- | --- | --- |
| 何か | 自分で実行するオープンなランナー | Pangolinfo アカウント上の製品 |
| 得られるもの | ウォッチリスト、定期取得、スナップショット、フィールド差分、webhook | 監視対象、トラッカータスク、履歴、書き出し |
| チャートと共有ワークスペース | 必要ならスナップショットの上に自分で作る | 製品の一部。中国語ガイドは Excel と JSON の書き出し、タスク詳細の履歴に触れている |
| クレジット | Scraper API の `pointCost` | Tracker の FAQ は 1 ページ 1.5 クレジットと書く |

このファイルを書いた時点で開けたガイド:

- [入門（中国語）](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [ウォッチ対象](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [タスク](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [FAQ](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [API と Tracker 共通の英語プラン](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) と[中国語 Skills](https://docs.pangolinfo.com/cn-help-center/skills)

## FAQ {#faq}

<details>
<summary>Pangolinfo の Amazon 競合監視とは何を見ていますか。</summary>

<p>競合 ASIN の構造化フィールドを定期的に見ます。価格、参考価格、在庫、星、レビュー数、出品者、BSR、相乗りオファー、レビューです。Pangolinfo はそれを JSON で返します。このリポジトリは保存して、何が変わったかを出します。</p>
</details>

<details>
<summary>changedetection.io のようなページ変化検知ではだめですか。</summary>

<p>あの種のツールが見るのはページです。競合の質問はオファーとフィールドです。ページ差分はレイアウト、広告、郵便番号ごとの配送文を価格と混ぜ、<code>isFeatured</code> の行も渡しません。プロキシとセレクタも自分持ちです。ここでのリストは ASIN で、解析は API 側に残します。</p>
</details>

<details>
<summary>Amazon の商品 URL をページ監視に入れればよいですか。</summary>

<p>入れないでください。商品ページは HTML 監視に渡さず、ASIN と <code>site</code> をこのウォッチリストに書きます。商品 URL がすでにある場合、商品詳細 API はそれをリクエストの <code>url</code> として受けます。このプログラム自身はその HTML をダウンロードしません。</p>
</details>

<details>
<summary>自分で Amazon の HTML を取るのと何が違いますか。</summary>

<p>自前のスクレイパはプロキシ、ブロック、郵便番号セッション、レイアウトが変わると壊れるパーサを抱えます。公式の呼び出しは Bearer トークンで <code>https://scrapeapi.pangolinfo.com</code> に送り、ドキュメントされた JSON を読みます。概要は、プロキシ、ページアクセス、郵便番号、解析をそちらで扱うと書いています。</p>
</details>

<details>
<summary>このリポジトリはどのエンドポイントを呼びますか。</summary>

<p><code>POST /api/v1/scrape</code> に <code>amzProductDetail</code>。任意で <code>amzReviewV2</code>、<code>amzKeyword</code>、<code>amzBestSellers</code>。相乗りは <code>POST /api/v1/scrape/follow-seller</code>。参照ページは上の節にあります。</p>
</details>

<details>
<summary>ASIN が増えたとき、どこまで広がりますか。</summary>

<p>増える ASIN も同じリクエストで、新しいセレクタではありません。クレジットはドキュメントの単価で積み上がり、突合は <code>pointCost</code> です。このランナーは同期で順番に呼びます。毎日の Action 向けのサイズです。コールバックと高い同時実行は非同期 API がドキュメントされた経路です。共有の大きいリストは AMZ Data Tracker です。</p>
</details>

<details>
<summary>この GitHub と AMZ Data Tracker の違いは何ですか。</summary>

<p>GitHub はオープンなリファレンスランナーです。Tracker は監視対象、定期タスク、履歴、書き出しの製品です。API と差分の動きを見る、または自分のジョブを回すならリポジトリです。チームの作業場所が要るなら Tracker です。</p>
</details>

<details>
<summary>手元でどう実行しますか。</summary>

<p>キー無しで <code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code>。<code>.env.example</code> と <code>config/watchlist.example.json</code> をコピーし、トークンを入れ、ASIN を替え、<code>example</code> を false にするとライブ実行です。</p>
</details>

<details>
<summary>GitHub Actions に API キーを入れていなかったらどうなりますか。</summary>

<p>monitor ワークフローは secret が無いと書いて終了コード 0 で終わり、API を呼びません。テスト用ワークフローにキーは要りません。</p>
</details>

<details>
<summary>カートが移ったことはどう分かりますか。</summary>

<p>相乗り行の <code>isFeatured</code> と、商品詳細の <code>seller</code> を見ます。<code>our_seller</code> に自分の出品者名を入れると、注目オファーを失った文言になります。ドキュメントされた応答に、別の buy box フィールドはありません。</p>
</details>

<details>
<summary>Amazon.co.jp や他のマーケットも見られますか。</summary>

<p>ドキュメントの <code>site</code> で見られます。<code>amz_jp</code>、<code>amz_us</code>、<code>amz_uk</code>、<code>amz_de</code>、<code>amz_fr</code>、<code>amz_it</code>、<code>amz_es</code>、<code>amz_ca</code>、<code>amz_au</code>、<code>amz_mx</code>、<code>amz_sa</code>、<code>amz_ae</code>、<code>amz_br</code>。配送文を安定させるなら、マーケットに合う郵便番号を渡します。Amazon.co.jp は売り手の呼び方で、リクエストのフィールドは <code>site</code> です。自分の <code>url</code> を渡す場合を除きます。</p>
</details>

<details>
<summary>推移のチャートや Excel 書き出しはどこにありますか。</summary>

<p>AMZ Data Tracker です。このランナーは実行したジョブの SQLite と JSON を残します。チャートも表計算の書き出しも同梱していません。</p>
</details>

## 関連プロジェクト

| プロジェクト | 内容 |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | 公式の例と、ホストされた API の横にあるオープンなキーワードページパーサ |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | 相乗り API の例 |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Amazon レビュー調査の MCP サーバ |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Pangolinfo の Amazon ツールへの MCP ブリッジ |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | レビュー収集の上の VOC スキル |
| [pangolinfo.com](https://www.pangolinfo.com) | 製品サイト |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | API リファレンス |
| [エージェント向け索引](https://docs.pangolinfo.com/llms.txt) | 公式ドキュメントの目次 |

## ライセンス

[MIT](LICENSE)。Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

このリポジトリのフィクスチャとスクリーンショットは、そのフィクスチャから作っています。ライブのマーケット結果ではありません。
