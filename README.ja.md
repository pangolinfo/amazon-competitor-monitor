<!--
Amazon 競合監視, 価格追跡, カート, Buy Box, 相乗り, ベストセラーランキング, BSR, 低評価レビュー, 参考価格, 構造化 API, 商品ページの HTML 監視は向かない, 価格変動の通知, Pangolinfo, ASIN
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

<p align="center">Pangolinfo の API で ASIN を定期的に見ます。価格、相乗り、順位、レビューのフィールドが動いたら、短い要約と次に見るポイントを付けて知らせます。</p>

<p align="center">
  <a href="#why">なぜページ監視では足りないか</a> ·
  <a href="#scope">このリポジトリ</a> ·
  <a href="#compare">比較</a> ·
  <a href="#api">API とフィールド</a> ·
  <a href="#architecture">構成</a> ·
  <a href="#run">実行</a> ·
  <a href="#alerts">通知</a> ·
  <a href="#cases">事例</a> ·
  <a href="#tracker">Data Tracker</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT ライセンス" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub Actions のテスト状態" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Amazon の競合監視で売り手が知りたいことは、だいたい決まっています。値下げされたか。カート（おすすめ出品、Buy Box）を取られたか。相乗りが増えたか。BSR が落ちたか。星1・星2のレビューが急に増えたか。

汎用のページ変化検知を商品 URL に向けるのは、この用途には合いません。[changedetection.io](https://github.com/dgtlmoon/changedetection.io) のようなツールが見ているのは HTML です。プロキシもセレクタもブロック対策も自分でやることになり、それでも次の改修で壊れることがあります。通知が言うのは「ページが変わった」だけで、中身はカルーセルやレコメンド、別の郵便番号の配送文かもしれません。

このリポジトリは別のやり方です。[Pangolinfo](https://www.pangolinfo.com/) の API に ASIN を渡し、価格、取り消し線の参考価格、在庫、星評価、出品者、BSR、相乗りオファー、レビューを受け取ります。設定した対象を定期的に取得し、保存し、前回のスナップショットと比べます。フィールドが変わったら短い要約を書き、有効にしたチャネルへ通知し、その変化の種類に合わせた次の一手を添えます。Amazon の HTML は取りません。動かすのは自分のマシンか GitHub Actions です。代わりに運用してくれるサービスではなく、公式の [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) の代わりでもありません。

<p align="center">
  <img alt="Amazon 競合チェックの図。例示の ASIN、サイトコード、郵便番号、出品者名を scrapeapi.pangolinfo.com に送る。構造化 API は価格、星、出品者、BSR、相乗り、レビューを JSON で返す。前回と比べ、短い要約を書き、有効にしたチャネルへ通知し、次の一手を添える。変化がなければ送らない。Amazon の HTML は取得しない、と図の下に書いてある。" src="assets/hero.png" width="100%">
</p>

## なぜページ監視では足りないか {#why}

商品 URL をページ監視に入れるのは最初は速いです。正直に保つのが面倒です。

商品ページは安定した台帳ではありません。配送文は郵便番号で変わります。クーポンやカルーセルやレコメンドは、見たいオファーが動いていなくても変わります。マークアップが組み替わるとセレクタは自分で直すことになり、直しても次でまた崩れることがあります。相乗りは行です。状態、価格、配送、出荷元、販売元、そしてその行がカートかどうか。ページ全体の差分は、その行を渡してくれません。

[API 概要](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview)は別の形です。ASIN、キーワード、または商品 URL を送ると構造化 JSON が返ります。同じページには、プロキシ、ページアクセス、郵便番号、解析は Pangolinfo 側だとあります。ASIN を選んで結果を読むのは自分です。HTML が動いてもリクエストは `amzProductDetail` のまま、相乗りは follow-seller のエンドポイントのままです。

売り手が聞く三つの点で、違いはここにあります。

- **手間。** 1 回の確認はドキュメントどおりの JSON です。商品詳細と相乗りは JSON で各 1 クレジットと書かれています。商品ページを全部落として CSS から価格を拾い直す必要はありません。競合を足すのは、同じ形のリクエストにもう一つの ASIN を足すことです。
- **切れ方。** 応答には `code`、`message`、`pointCost` があります。`9204` はそのマーケットプレイスに ASIN が無いので、闇雲に再試行しても戻りません。`9206` はリダイレクトです。このランナーは行き先を自分では追いません。`9200` はタイムアウトで、1 回だけ再試行します。「ページが変わった」にはこの区別が無く、ブロックページも変化に見えます。
- **広げ方。** 商品詳細、相乗り、キーワード、ベストセラーのドキュメントは同じ 13 のサイトコードです。`amz_us` と `amz_uk` から `amz_jp`、`amz_de`、`amz_es`、`amz_br` まで。[非同期 API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) は高並行のコールバック経路で、ドキュメントの索引はアカウントあたり 100 超の同時リクエスト向けと書いています。このリポジトリが回すのは同期呼び出しで、決まった時刻のウォッチリスト向きです。あの大規模な非同期の仕組みではありません。

<p align="center">
  <img alt="汎用の HTML 監視と、この ASIN モニターの比較。HTML 側は商品ページ URL を見て、マークアップやバナーやレイアウトの変化に反応する。セレクタとプロキシは自分持ち。API 側は ASIN とサイトコードを見て、価格、在庫、出品者、BSR、isFeatured を含む相乗り行を比べる。変化のあと、HTML 側は通知を自分で繋いだときのハッシュ。こちらは要約と、動いたフィールドと、次の一手。速度スコアも稼働率も書いていない。" src="assets/comparison.png" width="100%">
</p>

## このリポジトリ {#scope}

オープンなリファレンス実装です。ウォッチリスト、公式 API、SQLite と JSON のスナップショット、フィールド差分、自分で開いた通知チャネル、GitHub Action。ライセンスは MIT。動く場所は自分のマシンか Actions です。

代わりに運用してくれるサービスではなく、AMZ Data Tracker の代わりでもありません。共有の監視対象、タスク履歴、グラフ、Excel や JSON の書き出しは Tracker 側です。英語の課金ドキュメントは、プランを Scraper API と AMZ Data Tracker で共有すると書いています。この README を書いた時点で、Tracker の英語入門は見当たりませんでした。下にリンクしているのは、そのとき開けた中国語ガイドです。

Pangolinfo のトークンが必要です。コンソールは [tool.pangolinfo.com](https://tool.pangolinfo.com/) です。`POST https://scrapeapi.pangolinfo.com/api/v1/auth` でも長期の Bearer を取れます。認証ガイドは長期の Bearer 資格情報だと説明しています。[課金ルール](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)の Free は 60 クレジットです。商品詳細の JSON と相乗りはリクエストあたり 1 クレジットと書かれているので、レビューやキーワードやベストセラーを足す前の成功した一組は 2 クレジットです。応答の `pointCost` と突き合わせてください。プラン価格はこの README に写しません。課金ページが正です。

## 比較 {#compare}

| | HTML のページ監視 | このモニター |
| --- | --- | --- |
| 設定するもの | URL。しばしば CSS セレクタやブラウザ手順 | ASIN、ドキュメントの `site`、任意の郵便番号 |
| 通知の意味 | 見た HTML が変わった | ドキュメントのフィールドが変わった。価格、参考価格、在庫、星、レビュー数、出品者、BSR、相乗り、レビュー構成 |
| 解析とプロキシ | 自分で維持する。セレクタはまだ壊れる | API 概要のとおり Pangolinfo 側。対象を選び、通知を読むのは自分 |
| カート | セレクタがまだ当たっている文字列 | 相乗り行の `isFeatured`。売り手はカートや Buy Box と呼ぶ |
| 次の ASIN | もう一セットのページ対応 | 同じ `parserName` と同じエンドポイント |
| 分岐できる失敗 | タイムアウトかハッシュ変化。ブロックページも含む | `9200`、`9204`、`9206` のような `code` |
| 変化のあと | 自分で足した通知 | 要約、動いたフィールド、次の一手。有効にしたチャネルへ |
| 履歴、グラフ、チームの書き出し | 自分で作る | ホスティングされた作業は AMZ Data Tracker。このリポジトリは実行した回のスナップショットを保存する |

## API とフィールド {#api}

ベース URL は `https://scrapeapi.pangolinfo.com`。ヘッダは `Authorization: Bearer <token>` と `Content-Type: application/json`。

| 作業 | リクエスト | パーサ | ドキュメント上の JSON クレジット |
| --- | --- | --- | --- |
| 商品詳細 | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| 相乗り | `POST /api/v1/scrape/follow-seller` | 応答の `parserType` 例は `amzFollowSeller` | 1 |
| レビュー、既定ではオフ | `POST /api/v1/scrape` | `amzReviewV2` | 概要は 5。レビューページは `pageCount` があるとき 1 ページ 5 とも書く |
| キーワード、既定ではオフ | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| ベストセラー、既定ではオフ | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

商品詳細は `format: "json"` です。`site` と `content`（ASIN）を渡すか、自分の `url` を渡します。`bizContext.zipcode` は任意で、マーケットプレイスに合わせます。参考の郵便番号には `10041`（米国）、`W1S 3AS`（英国）、`80331`（ドイツ）、`100-0004`（日本）、`28001`（スペイン）、`03001-000`（ブラジル）があります。ドキュメントの例であり、閉じた一覧ではありません。

相乗りは `bizContext.asin` と、`site` かサイトの `url` です。このランナーは `follow_seller_url` を置かない限り `site` を使います。そのエンドポイントに `/dp/` の URL は送りません。

商品詳細、相乗り、キーワード、ベストセラーに書かれているサイトコード: `amz_us`、`amz_de`、`amz_uk`、`amz_jp`、`amz_fr`、`amz_it`、`amz_es`、`amz_ca`、`amz_au`、`amz_mx`、`amz_sa`、`amz_ae`、`amz_br`。

商品詳細から保存するフィールド（応答にあるもの）: `asin`、`title`、`price`、`strikethroughPrice`（`key`、`value`、任意の `tip`）、`star`、`rating`、`brand`、`seller`（`name`、`id`、`link`、`hasLink`）、`shipper`、`delivery.deliveryTime`、`delivery.fastestDelivery`、`inStock`、`followSeller`、`sales`、`ratingDistribution`（`star`、`percentage`）、`category_name`、`parentAsin`、`bestSellersRank`、`bestSellersRankItems`（`link`、`text`）。`bestSellersRankItems` は公式の応答例で `bestSellersRank` の横にあります。

相乗りの行: `options`、`price`、`delivery`、`shipsFrom`、`soldBy`、`hasSoldByLink`、`isFeatured`。ドキュメントは、カート行でないとき `isFeatured` が省略されることがあると書いています。売り手はその行をカートや Buy Box と呼びます。このリポジトリのフィールド名は `isFeatured` のままです。

レビューで保存するのは `reviewId`、`star`、`title`、`date`、`purchased` です。本文、著者名、アバターは意図的に入れません。

`9204` と `9206` は記録して再試行しません。失敗したセクションを「出品が空になった」とは扱いません。`9200` と接続断は 1 回再試行します。`1004`（トークン）と `2001`（クレジット）、およびクライアントにある他のアカウント級コードは実行を止めます。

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

`B0EXAMPLE1` はこのリポジトリのフィクスチャ ID で、実在の ASIN ではありません。商品詳細ガイド自身の curl は `/dp/` 形の URL を使います。両方ともドキュメントにあります。キーワードとベストセラー: [キーワード検索](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search)、[Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers)。このランナーのキーワードまたはベストセラー確認は、1 回の呼び出しが返した 1 ページだけです。`nextPage` は歩きません。

## 構成 {#architecture}

<p align="center">
  <img alt="リファレンス実装の構成。JSON のウォッチリストがランナーに入り、example の対象と API キー無しはスキップされる。クライアントは Bearer で scrapeapi.pangolinfo.com を呼ぶ。パーサは amzProductDetail、相乗りエンドポイント、amzReviewV2、amzKeyword、amzBestSellers。スナップショットは SQLite と JSON。差分のあと、テキストのレポートと、webhook、メール、Feishu、WeCom への通知が出る。要約と次の一手が付く。" src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="1 回の定期実行。ウォッチリストを読み example を飛ばす。API キーが無ければ終了コード 0 で、リクエストは出さない。商品詳細と相乗りを取り、レビューは任意。SQLite と JSON に保存する。フィールドが変わったときだけ、要約と次の一手を有効なチャネルへ送る。9204 と 9206 は再試行せず、9200 は 1 回、1004 と 2001 は実行を止める。" src="assets/flowchart.png" width="100%">
</p>

## 実行 {#run}

Python 3.11 以降。既定の経路にサードパーティのパッケージはありません。Apprise は、そのチャネルを開いたときだけ読み込みます。

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` はラベル付きフィクスチャを差分し、通知が載せる種類の要約と次の一手を表示します。API は呼ばず、メールもチャットも webhook も送りません。

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# .env にトークンを入れる。watchlist.json の ASIN を本物に替え、example を false にする。
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

`PANGOLINFO_API_KEY` が空なら `run` は終了コード 0 で、API を呼びません。`"example": true` の対象も同じように飛ばすので、同梱サンプルが誤ってクレジットを使いません。`--allow-examples` はそれを外します。偽の ASIN で課金される `9204` が出ることがあります。

手元のスナップショット二つを比べるとき:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json
```

テスト:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

任意のインストール: `pip install -e .` のあと `amazon-competitor-monitor demo`。Apprise を使うときだけ `pip install -e '.[apprise]'`。

## ウォッチリスト

形は `config/watchlist.example.json` です。秘密はファイルに書きません。ローダーは `api_key`、`webhook_url`、SMTP のパスワード、チャットの webhook URL を拒否します。環境変数に置きます。`.env.example` を見てください。

各対象には `id`、`asin`（英数字 10 文字）、`site`、任意の `zipcode`、任意の `our_seller`（`soldBy` と商品詳細の出品者名に合わせる）、商品詳細・相乗り・レビュー・キーワード・ベストセラーのスイッチがあります。レビューは既定でオフです。`page_count` は 1 から 10。`filter_by_star` はドキュメントの値で、`critical` と `one_star` を含みます。キーワードとベストセラーは、有効にするなら `content` か自分で渡す `url` が必要です。

しきい値は対象の横に二つあります。

- `negative_review_percentage_points`（既定 5）: `ratingDistribution` の星1または星2の割合が、これ以上上がったとき。
- `new_critical_reviews`（既定 2）: 星のテキストが 2 以下に読める、新しいレビュー id がこの件数に達したとき。

スナップショットは `data/monitor.sqlite3` と `data/snapshots/` です。`data/` は gitignore されています。最初の成功したスナップショットは基準で、比べる相手が無いので通知しません。

## 通知 {#alerts}

変化とは、両方成功したスナップショットのあいだで、ドキュメントのフィールドが動いたことです。通知には、見ていた ASIN、動いたフィールド、短い要約、その種類向けの初期の提案が入ります。

提案は、次に何を見るかを決めるためです。失ったカート、競合の値下げ、新しい相乗り、悪化した BSR、低評価の増加、在庫文の変化、そして差分がすでに出す他の種類。最初の見当です。Amazon のポリシー判断ではなく、価格を合わせたりレビューに返信したりすれば必ず効く、とも言いません。

変化が無ければ送りません。`demo` は決して送りません。テストは偽のトランスポートとラベル付きフィクスチャだけを使います。GitHub Action はシークレットを足すまで送りません。`PANGOLINFO_API_KEY` か `config/watchlist.json` が無いときは終了コード 0 で、API も呼びません。

チャネルは一つでも複数でも同時に開けます。秘密は環境変数か GitHub Actions のシークレットに置き、リポジトリには入れません。

`config/notify.json` が無いとき、変数が揃ったチャネルが開きます。`WEBHOOK_URL` だけでも動きます。以前の単一 webhook と同じです。一覧を明示したいときは `config/notify.example.json` を `config/notify.json` にコピーします。ファイルで `enabled: false` のチャネルは、環境変数があっても止まります。ファイルに書くのは変数名（`url_env` や `password_env`）で、秘密そのものではありません。URL やパスワードをファイルに直書きすると拒否されます。

| チャネル | 設定 | 送るもの |
| --- | --- | --- |
| Webhook | `WEBHOOK_URL` | JSON。`text` は文章なので、Slack の incoming webhook でも表示できます。`changes` はフラットなフィールド一覧。`alerts` は ASIN ごとに `watched`、`fields`、`summary`、`suggestions` をまとめ、CRM や自前のエンドポイントが受け取れます。 |
| メール | `SMTP_HOST`、`SMTP_FROM`、`SMTP_TO`。ふつうは `SMTP_USERNAME` と `SMTP_PASSWORD` も | 同じ文章。ポートは既定 587 で STARTTLS。暗黙の TLS（よくあるのは 465）は `SMTP_SSL=true` と `SMTP_STARTTLS=false`。SMTP が中途半端だと、取得の前に実行が止まります。 |
| Feishu または Lark | `FEISHU_WEBHOOK_URL` | カスタムボットのテキスト。署名チェックがあるボットだけ `FEISHU_WEBHOOK_SECRET`。本文にキーワードが要るボットだけ `FEISHU_KEYWORD`。Feishu と Lark は同じペイロードです。ボットが渡した hook URL を貼ります。`notify.json` の type `lark` は `feishu` の別名、`wechat_work` は `wecom` の別名です。 |
| WeCom（企业微信） | `WECOM_WEBHOOK_URL` | グループボットのテキスト。任意の `WECOM_MENTIONED` はカンマ区切りの userid、または `@all`。部屋を鳴らしたくなければ空のまま。 |
| Apprise | `APPRISE_URLS` | Discord、Telegram、Microsoft Teams、PagerDuty など、Apprise がすでに受ける URL への任意の出口。`pip install 'amazon-competitor-monitor[apprise]'`。未設定なら既定の実行は Apprise を読み込みません。 |

個人 WeChat はこのリポジトリのチャネルではありません。公式の個人 WeChat API も公式アカウント API も実装していません。現実的な道は、WeCom のグループボット、すでに動かしている webhook、自分で設定した Apprise URL です。

チャット本文はボットの上限を超えそうなら短くします。WeCom のテキストは 2048 バイト以内です。標準出力のレポートと webhook の JSON は全文を残します。

一つのチャネルが失敗しても、他は試します。そのあとプロセスは非ゼロで終わります。スナップショットはすでに保存されているので、同じ変化は次回には検出されません。チャネルを直しても、自動では再送されません。

差分を書き換えずにチャネルを足せます。`register_channel` を呼ぶモジュールを `PYTHONPATH` に置き、カンマ区切りで `NOTIFY_PLUGINS` に名前を書きます。CLI はチャネル一覧を組む前にそのモジュールを読み込みます。

```python
from amazon_competitor_monitor.notify import register_channel

class CrmChannel:
    name = "crm"

    def __init__(self, token: str):
        self.token = token

    def send(self, message):
        body = message.text()
        payload = message.to_payload()
        # 自分が運用する CRM に payload を POST する。トークンはログに出さない。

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

通知本文は英語です。コマンドのレポートと同じです。各言語の README は使い方を説明し、メッセージを六言語に訳して載せません。

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) はユニットテストを実行します。API は呼ばず、通知も送りません。

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) は毎日 06:00 UTC で、手動でも実行できます。シークレット `PANGOLINFO_API_KEY` が無いとき、または `config/watchlist.json` が無いときは終了コード 0 で、API を呼びません。シークレットを足し、ランナーに本物のウォッチリストを置きます。git 上の例は `example: true` のままで、Action が読むファイルではありません。

任意のシークレットは既定で空です。`WEBHOOK_URL`、`SMTP_HOST`、`SMTP_PORT`、`SMTP_USERNAME`、`SMTP_PASSWORD`、`SMTP_FROM`、`SMTP_TO`、`SMTP_STARTTLS`、`SMTP_SSL`、`FEISHU_WEBHOOK_URL`、`FEISHU_WEBHOOK_SECRET`、`FEISHU_KEYWORD`、`WECOM_WEBHOOK_URL`、`WECOM_MENTIONED`、`APPRISE_URLS`、`NOTIFY_PLUGINS`。Apprise をジョブに入れるのは `APPRISE_URLS` があるときだけです。空のシークレットはそのチャネルをオフのままにします。

## 事例 {#cases}

下の図はすべて [`examples/fixtures`](examples/fixtures/cases) の**例示フィクスチャ**です。`B0EXAMPLE1` のような ASIN と出品者名は差分テスト用の作り物です。実在の出品でも、実績の数字でもありません。

### カートを相乗りに取られる

<p align="center">
  <img alt="例示の米国リスティング。前は Northline Home が 29.99 ドルでカート。後は Harbor Goods が 24.99 ドルでカートになり、Northline Home は 29.99 ドルのまま一覧に残る。価格と配送を今のカート行と比べ、合わせるか配送を変えるか置いておくかを決める、と注記がある。フィクスチャであり実在の出品ではない。" src="assets/case-featured-offer.png" width="100%">
</p>

**見ているもの。** ASIN 上の自分の出品者名、商品詳細の `seller` と `price`、相乗り行。とくに `isFeatured`、`soldBy`、`price`。

**API とリポジトリ。** 商品詳細（`amzProductDetail`）と[相乗り](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI)。関連コードは [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) と [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api)。

**例が示していること。** `amz_us` で、カート行が Northline Home の 29.99 ドルから Harbor Goods の 24.99 ドルへ移ります。Northline Home は 29.99 ドルのままオファー一覧に残ります。商品詳細の出品者と価格はカートと一緒に動きます。

**次に見ること。** 自分の価格、配送、出品者の記録を、今 `isFeatured` が付いている行と比べます。それから価格を合わせるか、配送を変えるか、置いておくかを決めます。合わせてもカートが戻る保証はありません。別の Buy Box フィールドは無く、分岐できるのは `isFeatured` です。`our_seller` に自分の出品者名を入れると、通知は「汎用の出品者変更」ではなく「カートを失った」という書き方になります。

### 競合が価格を下げる

<p align="center">
  <img alt="例示の英国リスティング amz_uk。Thames Lighting はカートのまま、価格が 34.99 ポンドから 27.50 ポンドへ下がり、strikethroughPrice に List Price 39.99 ポンドが出る。フィクスチャであり実測ではない。" src="assets/case-price-drop.png" width="100%">
</p>

**見ているもの。** 商品詳細の `price` と `strikethroughPrice`。同じ出品者の相乗り行も見て、オファー価格がリスティングと一緒に動いたかを見ます。

**API とリポジトリ。** `amzProductDetail`。[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)。エージェントが同じ商品詳細パーサを MCP から呼ぶなら [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp)。

**例が示していること。** `amz_uk` で Thames Lighting はカートのままです。価格は 34.99 ポンドから 27.50 ポンドへ下がります。`strikethroughPrice` は空から `List Price £39.99` になります。`List Price` はフィールド説明の英語ラベルで、ドキュメントは UVP と Statt も挙げています。

**次に見ること。** 下がったのがカート価格か、取り消し線の変化か、相乗りの一行かを見ます。維持するか、合わせるか、次の実行を待つかを決めます。現在価格の横の `strikethroughPrice` を読む前に、その差を割引として外に出さないでください。

### 新しい相乗りが出る

<p align="center">
  <img alt="例示のドイツのリスティング amz_de。前は Beispiel Handel が 24,99 ユーロでカートのみ。後は Nordlicht Markt が 21,99 ユーロ、状態 New で現れ、カートではない。フィクスチャ。" src="assets/case-new-seller.png" width="100%">
</p>

**見ているもの。** 相乗りの識別（`soldBy`、`options`、`shipsFrom`）と各行の `price`。

**API とリポジトリ。** Follow Seller API。[amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api)。

**例が示していること。** `amz_de` で Beispiel Handel は 24,99 ユーロのカートのままです。Nordlicht Markt が 21,99 ユーロ、状態 New で現れ、カートではありません。

**次に見ること。** その行の価格、状態、配送を読みます。安いオファーは `isFeatured` を取らずに ASIN 上に居座れます。売り手が増えたという事実だけで動かず、行を見て決めます。

### BSR が悪化する

<p align="center">
  <img alt="例示の日本のリスティング amz_jp。bestSellersRankItems が Electronics の 1,240 位から 4,890 位へ動く。価格は 2,480 円のまま、出品者も同じ。数字が大きいほど順位は悪い、と注記がある。フィクスチャ。" src="assets/case-bsr.png" width="100%">
</p>

**見ているもの。** `bestSellersRankItems[].text`（項目リストが無いときは `bestSellersRank`）。ライブ応答の順位文は、そのマーケットプレイスでパーサが返したものです。このフィクスチャは英語の例文です。

**API とリポジトリ。** `amzProductDetail`。指定したベストセラーページ上の位置も見るなら任意の `amzBestSellers`。[amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api)、[amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp)。

**例が示していること。** `amz_jp` の Electronics が #1,240 から #4,890 になります。数字が大きいほど順位は悪いです。フィクスチャでは価格と出品者は変わらないので、通知の理由はランキングです。

**次に見ること。** `bestSellersRankItems` でカテゴリを確認し、広告を変える前に価格と最近のレビューを見ます。このスナップショットは、順位が動いた理由を言いません。比べる実行では郵便番号を固定してください。配送文は郵便番号で変わります。

### 低評価が増える

<p align="center">
  <img alt="例示のスペインのリスティング amz_es。星が 4.5 から 4.2 へ、ratingDistribution の星1シェアが 4% から 11% へ。例示のレビュー id REXAMPLE001 と REXAMPLE002 が星 1.0 と 2.0 で現れる。フィクスチャであり実在のレビューではない。" src="assets/case-reviews.png" width="100%">
</p>

**見ているもの。** 商品詳細の `ratingDistribution`、`star` と `rating` の文字列。レビューを有効にしたときは `amzReviewV2` の新しい `reviewId`。

**API とリポジトリ。** 分布は商品詳細。[Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI)（`amzReviewV2`）がレビュー行です。次が価格差分ではなく VOC なら [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) と [voc-insight](https://github.com/pangolinfo/voc-insight)。

**例が示していること。** `amz_es` で星1の割合が 4% から 11% に上がります（既定の通知は 5 ポイント以上の上昇）。星は 4.5 から 4.2。レビュー数は (320) から (328)。新しいフィクスチャのレビュー `REXAMPLE001` と `REXAMPLE002` は星1と星2として読めます。タイトルは仮の文言です。

**次に見ること。** リスティングを直したり公開で返信したりする前に、その星1と星2を読みます。レビュー API を切っていても分布の急増は見えます。API を足すと id、タイトル、日付が付き、ドキュメントのレビュークレジットがかかります。提案はポリシー判断ではなく、レビューが削除されるとも言いません。

店頭が amazon.com.br のときは、同じ五つの確認に `site` `amz_br` と、たとえば `03001-000` のような郵便番号を使います。フィールド名はマーケットプレイスでは変わりません。

## 出力例

<p align="center">
  <img alt="python -m amazon_competitor_monitor demo の端末。レポートは例示フィクスチャであり実在の Amazon 結果ではない、と書いてある。五つの例示 ASIN で、amz_us のカート移動、amz_uk の値下げ、amz_de の新しい相乗り、amz_jp の悪化した BSR、amz_es の星1増加が出る。各変化に Next 行で次の一手がある。何も送信していない。" src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="同じ demo から描いた要約カード。フィクスチャだと書いてある。五つの例示 ASIN は、カートの移動、英国の値下げと新しい定価、ドイツの新しい相乗り、Electronics の順位悪化、星1シェアの上昇と二つの低評価 id を示す。" src="assets/screenshot-report.png" width="100%">
</p>

テキストは [`examples/sample-report.md`](examples/sample-report.md) です。再生成:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## Data Tracker との違い {#tracker}

| | このリポジトリ | AMZ Data Tracker |
| --- | --- | --- |
| 何か | 自分で実行するオープンなランナー | Pangolinfo アカウント上のホスティング製品 |
| 得られるもの | ウォッチリスト、定期取得、スナップショット、フィールド差分、自分のメール・チャット・webhook への通知 | 監視対象、トラッカータスク、履歴、書き出し |
| グラフと共有の作業場所 | 必要ならスナップショットの上に自分で作る | 製品の一部。中国語ガイドは Excel と JSON の書き出し、および詳細ページの履歴を説明している |
| クレジット | Scraper API の `pointCost` | Tracker の FAQ は 1 ページ 1.5 クレジットと書いている |

このファイルを書いたときに開けたガイド:

- [入門（中国語）](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [監視対象](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [タスク](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [FAQ](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [API と Tracker で共有される英語のプラン](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) と[中国語のスキルページ](https://docs.pangolinfo.com/cn-help-center/skills)

## FAQ {#faq}

<details>
<summary>Pangolinfo でいう Amazon 競合監視とは何ですか。</summary>

<p>競合 ASIN を、価格、取り消し線価格、在庫、星評価、出品者、BSR、相乗りオファー、レビューという構造化フィールドで定期的に見ることです。Pangolinfo は ASIN からそれらを JSON で返します。このリポジトリは保存し、前回と比べ、何が動いたかを要約し、通知し、次の一手を添えます。</p>
</details>

<details>
<summary>changedetection.io や他のページ変化検知ではだめですか。</summary>

<p>あれはページを見ます。競合の質問はオファーとフィールドについてです。ページ差分はレイアウトや広告や郵便番号ごとの配送文を価格に混ぜ、相乗り行も <code>isFeatured</code> も渡しません。プロキシとセレクタも自分持ちで、セレクタはまだ壊れます。ここでのリストは ASIN で、解析は API 側に残ります。</p>
</details>

<details>
<summary>Amazon の商品 URL をページ監視に貼ってよいですか。</summary>

<p>貼らないでください。Amazon の商品 URL は HTML 監視に入れません。ASIN と <code>site</code> をこのウォッチリストに置きます。商品 URL がすでにあるなら、商品詳細 API はそれをリクエストの <code>url</code> として受けます。このプログラム自身はその HTML をダウンロードしません。</p>
</details>

<details>
<summary>自分で Amazon の HTML を取るのと何が違いますか。</summary>

<p>自前のスクレイパは、プロキシ、ブロック、郵便番号のセッション、マークアップが動くと壊れるパーサを自分で持ちます。その作業は自分でやることになり、それでも持たないことがあります。公式クライアントは Bearer を <code>https://scrapeapi.pangolinfo.com</code> に送り、ドキュメントの JSON を読みます。概要は、プロキシ、ページアクセス、郵便番号、解析はそちら側だと述べています。</p>
</details>

<details>
<summary>このリポジトリはどのエンドポイントを呼びますか。</summary>

<p><code>POST /api/v1/scrape</code> に <code>amzProductDetail</code>。任意で <code>amzReviewV2</code>、<code>amzKeyword</code>、<code>amzBestSellers</code>。相乗りは <code>POST /api/v1/scrape/follow-seller</code>。レビュー、キーワード、ベストセラーは有効にするまで呼びません。参照ページは上の API の節にあります。</p>
</details>

<details>
<summary>通知はどこに届きますか。</summary>

<p>webhook、メール、Feishu または Lark、WeCom、任意の Apprise URL のどれか、または複数です。通知の節を見てください。本文は、見ていたもの、動いたフィールド、短い要約、提案です。変化が無ければ出ず、<code>demo</code> も送りません。URL とパスワードは環境変数に置き、git には入れません。</p>
</details>

<details>
<summary>個人 WeChat に送れますか。</summary>

<p>公式の個人 WeChat や公式アカウントの API では送れません。送れるのは WeCom のグループボット、すでに動かしている汎用 webhook、自分で設定した Apprise URL です。現実的な選択肢はそれです。</p>
</details>

<details>
<summary>提案は Amazon が何かをする、という意味ですか。</summary>

<p>違います。提案は ASIN を見ている人の最初の見当です。カートの行を比べる、価格を維持するか合わせるかを決める、公開返信の前に新しい低評価を読む。公式の方針ではなく、結果も約束しません。</p>
</details>

<details>
<summary>ASIN が増えたらどう広がりますか。</summary>

<p>ASIN を足すのは同じリクエストで、新しいセレクタではありません。クレジットはドキュメントの単価で積み上がり、突き合わせるのは <code>pointCost</code> です。このランナーは同期で順に呼び、毎日の Action に向きます。コールバックとより高い並行が要るときは、ドキュメントにある非同期 API です。大きな共有リストの置き場所は AMZ Data Tracker です。</p>
</details>

<details>
<summary>この GitHub リポジトリと AMZ Data Tracker の違いは何ですか。</summary>

<p>このリポジトリはオープンな参考ランナーです。Tracker は監視対象、定期タスク、履歴、書き出しのための製品です。API と差分を見るため、または自分のジョブを回して自分の受信箱やチャットに知らせるためにリポジトリを使います。チームに作業場所が要るときは Tracker です。</p>
</details>

<details>
<summary>手元ではどう実行しますか。</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> はキー不要で、何も送りません。本番の実行は <code>.env.example</code> と <code>config/watchlist.example.json</code> をコピーし、トークンを入れ、ASIN を替え、<code>example</code> を false にします。使いたい通知の変数だけ足します。</p>
</details>

<details>
<summary>GitHub Actions に API キーをまだ入れていないとどうなりますか。</summary>

<p>監視ワークフローはシークレットが無いと表示し、終了コード 0 で終わります。API は呼ばず、通知も送りません。<code>config/watchlist.json</code> が無いときも同じです。テストのワークフローにキーは要りません。</p>
</details>

<details>
<summary>カートが動いたことはどう見ますか。</summary>

<p>相乗り行の <code>isFeatured</code> と、その横の商品詳細 <code>seller</code> を見ます。<code>our_seller</code> に自分の出品者名を入れると、通知はカートを失ったという書き方になります。ドキュメントの応答に別の buy box フィールドはありません。</p>
</details>

<details>
<summary>amazon.com や amazon.co.jp など、複数の店を見られますか。</summary>

<p>ドキュメントの <code>site</code> で見られます。<code>amz_us</code>、<code>amz_uk</code>、<code>amz_de</code>、<code>amz_jp</code>、<code>amz_fr</code>、<code>amz_it</code>、<code>amz_es</code>、<code>amz_ca</code>、<code>amz_au</code>、<code>amz_mx</code>、<code>amz_sa</code>、<code>amz_ae</code>、<code>amz_br</code>。配送文を安定させたいときは、その店に合う郵便番号を渡します。売り手が話すのは amazon.com や amazon.co.jp という店の名前です。リクエストのフィールドは、自分で <code>url</code> を渡さない限り <code>site</code> です。</p>
</details>

<details>
<summary>過去のグラフと Excel 書き出しはどこですか。</summary>

<p>AMZ Data Tracker にあります。このランナーが残すのは、実行したジョブの SQLite と JSON です。グラフは描かず、表計算の書き出しも同梱しません。</p>
</details>

## 関連プロジェクト

| プロジェクト | 何か |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | 公式の例と、ホスティングされたスクレイパー API の横にあるオープンなキーワードページのパーサ |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | 相乗り API の例 |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Amazon レビュー調査の MCP サーバー |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Pangolinfo の Amazon ツールへの MCP |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | レビュー収集の上の VOC スキル |
| [pangolinfo.com](https://www.pangolinfo.com) | 製品サイト |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | API リファレンス |
| [エージェント向けドキュメント索引](https://docs.pangolinfo.com/llms.txt) | 公式ドキュメントの索引 |

## ライセンス

[MIT](LICENSE)。Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

このリポジトリの例示フィクスチャとスクリーンショットは、そのフィクスチャから生成しています。ライブのマーケットプレイス結果ではありません。
