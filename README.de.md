<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <b>Deutsch</b> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">Amazon-Wettbewerbsmonitor</h1>

<p align="center">Open-Source-Tracker in Python und GitHub Actions für Amazon-Preise, Buy Box, Hijacker, BSR und Negativbewertungen — über die strukturierte ASIN-API von Pangolinfo.</p>

<p align="center">
  <a href="#quick-start">Schnellstart</a> ·
  <a href="#why-structured-asin-apis-beat-html-watchers">Warum API</a> ·
  <a href="#what-it-detects">Fünf Fälle</a> ·
  <a href="#alerts--channels">Alerts</a> ·
  <a href="#api-endpoints--architecture">API und Aufbau</a> ·
  <a href="#self-hosted-repo-vs-amz-data-tracker">Tracker</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT-Lizenz" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="GitHub-Actions-Teststatus" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Die meisten Amazon-Verkäufer brauchen klare Antworten auf fünf Fragen. Hat ein Wettbewerber den Preis gesenkt? Ist die Buy Box (featured offer) weg? Sitzt ein neuer Hijacker (Follow Seller) auf dem Listing? Ist der Best Sellers Rank (BSR) schlechter geworden? Sind 1-Sterne- und 2-Sterne-Bewertungen hochgesprungen?

Ein allgemeiner HTML-Wächter wie [changedetection.io](https://github.com/dgtlmoon/changedetection.io) auf einer Amazon-Produkt-URL hält das selten durch. Proxies, Selektoren und Anti-Bot bleiben bei dir, und der nächste Umbau der Seite wirft sie trotzdem um. Die Meldung heißt nur: Die Seite hat sich geändert. Das kann ein Karussell sein oder der Liefertext einer anderen PLZ.

Dieses Repository geht den strukturierten Weg. Es prüft nach Zeitplan die [Scraper API von Pangolinfo](https://www.pangolinfo.com/), speichert SQLite- und JSON-Snapshots, vergleicht die Felder, auf die es ankommt, und schickt Alerts an Slack/Webhooks, E-Mail, Feishu/Lark, WeCom oder Apprise. Kein Amazon-HTML, auf dem Standardweg keine Pakete von Dritten, MIT-Lizenz.

<p align="center">
  <img alt="Diagramm einer Amazon-Wettbewerbsprüfung. Eine Watchlist mit ASIN, Site-Code, PLZ und Verkäufername geht an Pangolinfo unter scrapeapi.pangolinfo.com. Die strukturierte API liefert JSON zu Preis, Sternen, Verkäufer, BSR, Follow-Seller-Angeboten und Bewertungen. Der Monitor vergleicht das mit dem letzten Snapshot, schreibt eine kurze Zusammenfassung, sendet einen Alert auf den aktiven Kanälen und hängt einen nächsten Schritt an. Ohne Änderung wird nichts gesendet. Die Beschriftungen sind Beispiele. Amazon-HTML wird nicht geladen." src="assets/hero.png" width="100%">
</p>

---

## Schnellstart {#quick-start}

**Python 3.11+.** Auf dem Standardweg brauchst du keine Pakete von Dritten (Apprise ist optional).

### 1. Die Offline-Demo starten

Diff und Alert-Text an den lokalen Fixtures ansehen. Kein API-Aufruf, keine Benachrichtigung:

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

### 2. Einen echten Lauf starten

Den Token holst du auf [tool.pangolinfo.com](https://tool.pangolinfo.com/) oder per `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. Der [Free-Plan](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) umfasst 60 Credits. Die tatsächliche Belastung steht in `pointCost` in der Antwort.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# PANGOLINFO_API_KEY in .env eintragen
# config/watchlist.json: echte ASINs, "example" auf false
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

> **Sichere Vorgaben:** Ist `PANGOLINFO_API_KEY` leer, endet `run` mit Code `0` und ruft die API nicht auf. Ziele mit `"example": true` werden übersprungen, das mitgelieferte Beispiel verbraucht also keine Credits (Ausnahme: `--allow-examples`). Der erste erfolgreiche Snapshot ist nur die Basis und löst keinen Alert aus.

### 3. Snapshots vergleichen oder Tests laufen lassen

```bash
# Zwei lokale Snapshot-Dateien vergleichen
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json

# Unit-Tests
PYTHONPATH=src python -m unittest discover -s tests -v
```

Optionale Installation: `pip install -e .` (Apprise: `pip install -e '.[apprise]'`).

### 4. Mit GitHub Actions planen

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) läuft täglich um `06:00 UTC` und lässt sich von Hand starten. Trag `PANGOLINFO_API_KEY` und die Secrets der Kanäle in den Repository-Einstellungen ein. Der Job liest `config/watchlist.json`. Der Pfad steht in `.gitignore`, und das Beispiel im Git bleibt `"example": true`. Das ist nicht die Datei, die die Action lädt. Fehlen Schlüssel oder `config/watchlist.json`, endet der Workflow mit `0` und ruft die API nicht auf. Apprise wird im Job nur installiert, wenn `APPRISE_URLS` gesetzt ist.

Optionale Actions-Secrets: `WEBHOOK_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`, `SMTP_STARTTLS`, `SMTP_SSL`, `FEISHU_WEBHOOK_URL`, `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`, `WECOM_WEBHOOK_URL`, `WECOM_MENTIONED`, `APPRISE_URLS`, `NOTIFY_PLUGINS`.

---

## Warum strukturierte ASIN-APIs HTML-Wächter schlagen {#why-structured-asin-apis-beat-html-watchers}

Eine Amazon-Produktseite ist ein bewegliches Schaufenster, keine feste Kartei. Lieferzeiten hängen an der PLZ, Karussells drehen sich ständig. Follow-Seller-Angebote sind Zeilen (`condition`, `price`, `shipsFrom`, `soldBy`, `isFeatured`). Ein Diff über die ganze HTML-Seite isoliert diese Zeilen nicht sauber.

Bei der [Amazon Scraper API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) von Pangolinfo bleiben Proxies, Anti-Bot, PLZ und das Auseinandernehmen des Layouts auf der API-Seite. Du schickst eine ASIN und einen Marktplatz-Code und bekommst gleichförmiges JSON.

<p align="center">
  <img alt="Vergleich zwischen einem generischen HTML-Seitenwächter und diesem ASIN-Monitor." src="assets/comparison.png" width="100%">
</p>

| | Generischer HTML-Wächter (z. B. changedetection.io) | Dieser Monitor |
| --- | --- | --- |
| **Konfiguration** | Produkt-URL plus brüchige CSS-Selektoren oder Browserschritte | ASIN, `site` (z. B. `amz_us`), optionale PLZ |
| **Was der Alert bedeutet** | Markup hat sich geändert (oft Werbung, Banner, Layout) | Ein Feld hat sich bewegt: Preis, Streichpreis, Bestand, Buy Box, Hijacker / Follow Seller, BSR, Bewertungen |
| **Proxies und Parsing** | Deine Aufgabe, und es bricht, wenn Amazon das HTML ändert | Liegt bei der API von Pangolinfo |
| **Buy Box** | Der Text, den der Selektor noch trifft | `isFeatured` auf einer Follow-Seller-Zeile. Ein eigenes Buy-Box-Feld gibt es nicht |
| **Fehler, auf die du verzweigen kannst** | Timeout oder ein Hash, der auch eine Sperrseite sein kann | `9200` Timeout, `9204` nicht gefunden, `9206` Redirect |
| **Die nächste ASIN** | Noch ein Seitenadapter, noch mehr Proxy-Arbeit | Dieselbe JSON-Anfrage über 13 Amazon-Marktplätze |
| **Nach einer Änderung** | Roher Diff oder ein Hash | Kurze Zusammenfassung, die bewegten Felder und ein vorgeschlagener nächster Schritt |

---

## Was erkannt wird: Preis, Buy Box, Hijacker, BSR, Negativbewertungen {#what-it-detects}

Bilder und Beispiele stammen aus den lokalen Fixtures in [`examples/fixtures/cases`](examples/fixtures/cases) (ASINs wie `B0EXAMPLE1`), nicht aus echten Listings. Ein vorgeschlagener nächster Schritt ist ein Hinweis zur ersten Sichtung, keine offizielle Amazon-Regel.

### 1. Buy Box (featured offer) an einen Hijacker verloren

<p align="center">
  <img alt="Vorher-nachher: Auf amz_us verliert Northline Home das Featured Offer bei $29.99 an Harbor Goods bei $24.99." src="assets/case-featured-offer.png" width="100%">
</p>

- **Beobachtet:** `seller`, `price` und Follow-Seller-Zeilen (`isFeatured`, `soldBy`, `price`) aus `amzProductDetail` und der [Follow Seller API](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI).
- **Was passiert ist:** Auf `amz_us` übernimmt Harbor Goods `isFeatured` bei `$24.99`, Northline Home bleibt mit `$29.99` gelistet.
- **Nächster Schritt:** Preis, Liefergeschwindigkeit und Verkäuferwerte mit der neuen Featured-Zeile vergleichen, bevor du mitziehst oder liegen lässt. `our_seller` setzen, wenn der Alert ausdrücklich als verlorene Buy Box formuliert sein soll.

### 2. Preissenkung und Streichpreis

<p align="center">
  <img alt="Vorher-nachher: Auf amz_uk sinkt Thames Lighting von £34.99 auf £27.50, mit List Price £39.99." src="assets/case-price-drop.png" width="100%">
</p>

- **Beobachtet:** `price` und `strikethroughPrice` (`List Price`, `UVP`, `Statt`) aus `amzProductDetail`.
- **Was passiert ist:** Auf `amz_uk` bleibt Thames Lighting featured, der Preis fällt von `£34.99` auf `£27.50`, und `List Price £39.99` taucht auf.
- **Nächster Schritt:** Prüfen, ob die Senkung das Featured Offer oder eine einzelne Follow-Seller-Zeile ist, und `strikethroughPrice` lesen, bevor du sie als dauerhaften Schnitt behandelst.

### 3. Ein neuer Hijacker / Follow Seller erscheint

<p align="center">
  <img alt="Vorher-nachher: Nordlicht Markt erscheint auf amz_de mit 21,99€ als New, nicht featured." src="assets/case-new-seller.png" width="100%">
</p>

- **Beobachtet:** Follow-Seller-Identitäten (`soldBy`, `options`, `shipsFrom`) und der Preis jeder Zeile.
- **Was passiert ist:** Auf `amz_de` liegt Nordlicht Markt bei `21,99€` (New) und unterbietet Beispiel Handel (`24,99€`), ohne `isFeatured` zu nehmen.
- **Nächster Schritt:** Zustand, Versand und Fulfillment lesen, bevor du reagierst. Das billigere Angebot gewinnt nicht automatisch die Buy Box.

### 4. Der BSR rutscht

<p align="center">
  <img alt="Vorher-nachher: Der Electronics-BSR auf amz_jp rutscht von #1,240 auf #4,890." src="assets/case-bsr.png" width="100%">
</p>

- **Beobachtet:** `bestSellersRankItems[].text`, ersatzweise `bestSellersRank`.
- **Was passiert ist:** Auf `amz_jp` wandert Electronics von `#1,240` auf `#4,890` (eine größere Zahl ist ein schlechterer Rang). Preis und Verkäufer bleiben.
- **Nächster Schritt:** Die Kategorie bestätigen und die jüngsten Bewertungen ansehen, bevor du Anzeigen änderst. `zipcode` über die Läufe gleich lassen, damit der Liefertext vergleichbar bleibt.

### 5. Negativbewertungen springen

<p align="center">
  <img alt="Vorher-nachher: Auf amz_es steigt der 1-Stern-Anteil von 4% auf 11%, mit zwei neuen Review-IDs bei niedrigen Sternen." src="assets/case-reviews.png" width="100%">
</p>

- **Beobachtet:** `ratingDistribution`, `star`, `rating` und, wenn Bewertungen an sind, neue `reviewId`s aus der [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`).
- **Was passiert ist:** Auf `amz_es` springt der 1-Stern-Anteil von `4%` auf `11%` (Standardschwelle: `+5` Prozentpunkte), die Sterne gehen von `4.5` auf `4.2`, zwei Bewertungen mit wenigen Sternen kommen dazu.
- **Nächster Schritt:** Die neuen 1- und 2-Sterne-Bewertungen lesen, bevor du das Listing änderst oder öffentlich antwortest. Den Sprung in der Verteilung siehst du auch bei ausgeschaltetem `amzReviewV2`. Eingeschaltet kommen Ids, Titel und Daten dazu.

### Beispiel: CLI und Report

<p align="center">
  <img alt="Terminalausgabe von python -m amazon_competitor_monitor demo." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Zusammenfassungskarten aus demselben demo-Befehl." src="assets/screenshot-report.png" width="100%">
</p>

Der volle Text liegt in [`examples/sample-report.md`](examples/sample-report.md). Neu erzeugen: `PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md`.

---

## Watchlist konfigurieren {#watchlist-configuration}

Das Schema steht in `config/watchlist.example.json`. Secrets gehören nicht in die Watchlist. Der Loader lehnt API-Schlüssel, Tokens, Webhook-URLs und Passwörter in diesem JSON ab, auch Werte für Feishu, WeCom und Apprise. Die bleiben in `.env` oder in den Secrets von GitHub Actions.

Jedes Ziel hat `id`, `asin` (10 Buchstaben oder Ziffern), `site`, optional `zipcode` und optional `our_seller` (Abgleich mit `soldBy` und dem `seller` aus dem Produktdetail). Schalter gibt es für Produktdetail, Follow Seller, Bewertungen, Keyword und Best Sellers. Bewertungen sind standardmäßig aus (`page_count` 1–10, `filter_by_star` etwa `critical` oder `one_star`). Keyword und Best Sellers bleiben aus, bis du sie einschaltest, und brauchen dann `content` oder eine `url`.

Die Schwellen liegen neben den Zielen: `negative_review_percentage_points` (Standard `5`) und `new_critical_reviews` (Standard `2`).

Snapshots landen in `data/monitor.sqlite3` und `data/snapshots/` (beides per Git ignoriert).

---

## Alerts und Kanäle {#alerts--channels}

Ohne Änderung geht nichts raus. Ein Kanal oder mehrere können gleichzeitig an sein. Fehlt `config/notify.json`, geht ein Kanal an, sobald seine Umgebungsvariablen gesetzt sind. Für eine ausdrückliche Liste kopierst du `config/notify.example.json` nach `config/notify.json`. In der Datei bleibt `enabled: false` aus, auch wenn die Variable gesetzt ist. Die Datei nennt Variablen wie `url_env` und `password_env`. Eine rohe URL oder ein Passwort lehnt der Loader ab.

Der Hinweistext ist Englisch, im selben Wortlaut wie der CLI-Bericht.

| Kanal | Umgebungsvariablen | Was gesendet wird |
| --- | --- | --- |
| **Webhook / Slack** | `WEBHOOK_URL` | JSON mit lesbarem `text` (Slack kann ihn zeigen), einer flachen Liste `changes` und gruppierten `alerts` (`watched`, `fields`, `summary`, `suggestions`). |
| **E-Mail (SMTP)** | `SMTP_HOST`, `SMTP_FROM`, `SMTP_TO` (meist auch `SMTP_USERNAME` und `SMTP_PASSWORD`) | Derselbe lesbare Alert. Port standardmäßig `587` mit STARTTLS. Für implizites TLS, oft Port `465`: `SMTP_SSL=true` und `SMTP_STARTTLS=false`. Ist SMTP nur halb gesetzt, stoppt der Lauf vor jedem API-Abruf. |
| **Feishu / Lark** | `FEISHU_WEBHOOK_URL` (optional `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`) | Text des Custom-Bots. In `notify.json` ist `lark` ein Alias von `feishu`. Dieses Repo kürzt den Text bei 15.000 Byte. Das ist eine Sicherheitsgrenze hier, keine offizielle Feishu-Grenze. Der volle Text bleibt auf stdout und im Webhook-JSON. |
| **WeCom (企业微信)** | `WECOM_WEBHOOK_URL` (optional `WECOM_MENTIONED`, Userids oder `@all`) | Text des Gruppen-Bots, innerhalb des Limits von 2048 Byte. In `notify.json` ist `wechat_work` ein Alias von `wecom`. |
| **Apprise** | `APPRISE_URLS` | Optionale Brücke für Discord, Telegram, Teams, PagerDuty und andere URLs, die Apprise schon kennt. Installation: `pip install -e '.[apprise]'`. |

Persönliches WeChat ist hier kein Kanal. Es gibt keine offizielle API für persönliches WeChat. Nimm einen WeCom-Gruppen-Bot, eine Webhook-Brücke, die du schon betreibst, oder Apprise.

Scheitert ein Kanal, werden die anderen trotzdem versucht, und der Prozess endet ungleich null. Der Snapshot liegt schon auf der Platte, dieselbe Änderung wird beim nächsten Lauf nicht noch einmal erkannt.

### Eigenen Benachrichtigungskanal registrieren

Den Diff lässt du in Ruhe. Ein Modul auf `PYTHONPATH` legen und in `NOTIFY_PLUGINS` (kommagetrennt) nennen:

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

## API-Endpunkte und Aufbau {#api-endpoints--architecture}

<p align="center">
  <img alt="Architekturdiagramm des Referenzmonitors." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Ablauf eines geplanten Durchlaufs." src="assets/flowchart.png" width="100%">
</p>

**Basis-URL:** `https://scrapeapi.pangolinfo.com` · **Auth-Header:** `Authorization: Bearer <token>`

| Auftrag | Endpunkt | Parser | Dokumentierte JSON-Credits |
| --- | --- | --- | --- |
| Produktdetail | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Follow Seller | `POST /api/v1/scrape/follow-seller` | `parserType` `amzFollowSeller` in der Antwort | 1 |
| Bewertungen *(optional)* | `POST /api/v1/scrape` | `amzReviewV2` | 5 in der Übersicht; 5 pro Seite, wenn `pageCount` gesetzt ist |
| Keyword *(optional)* | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Best Sellers *(optional)* | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

Die Follow-Seller-Anfrage sendet kein `parserName`. Sie sendet `bizContext.asin` plus `site`, oder `follow_seller_url`, wenn du eine Site-URL angibst. Eine `/dp/`-Produkt-URL geht an diesen Endpunkt nicht. Produktdetail sendet `parserName` `amzProductDetail` mit `format: "json"`, über `site` und die ASIN in `content`, oder über eine eigene `url`.

Jede Belastung mit `pointCost` in der Antwort abgleichen. Die Planpreise stehen auf der [Abrechnungsseite](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans).

**Marktplätze (13):** `amz_us`, `amz_uk`, `amz_de`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`. Beispiel-PLZ aus der Doku, keine geschlossene Liste: `10041` (US), `W1S 3AS` (UK), `80331` (DE), `100-0004` (JP), `28001` (ES), `03001-000` (BR).

**Fehler:** `9204` (ASIN gibt es auf diesem Marktplatz nicht) und `9206` (Redirect) werden notiert und nicht wiederholt. Ein fehlgeschlagener Abschnitt wird nicht so verglichen, als wäre das Listing leer. `9200` (Timeout) und eine abgerissene Verbindung werden einmal wiederholt. `1004` (Token ungültig) und `2001` (keine Credits mehr), zusammen mit den anderen kontoweiten Codes im Client, stoppen den Lauf.

**Gespeicherte Felder:** Produktdetail behält `asin`, `title`, `price`, `strikethroughPrice`, `star`, `rating`, `brand`, `seller`, `shipper`, `delivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution`, `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems`. Follow-Seller-Zeilen behalten `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured` (`isFeatured` kann fehlen, wenn die Zeile nicht featured ist). Bewertungen behalten `reviewId`, `star`, `title`, `date`, `purchased`. Text und Autor einer Bewertung bleiben absichtlich draußen.

Dieser Runner arbeitet synchron, passend zu einer geplanten Watchlist. Für mehr als 100 gleichzeitige Requests dokumentiert Pangolinfo eine [Async API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI). Keyword und Best Sellers umfassen nur die eine Seite, die ein Aufruf zurückgibt. `nextPage` wird nicht abgelaufen. Siehe [Keyword-Suche](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search) und [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers).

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

`B0EXAMPLE1` ist eine Fixture-ID aus diesem Repo, keine echte ASIN.

---

## Selbst betriebenes Repo und AMZ Data Tracker {#self-hosted-repo-vs-amz-data-tracker}

Dieses Repository ist ein Open-Source-Runner, den du selbst betreibst. Wenn das Team einen gehosteten Arbeitsplatz mit Verlauf, Diagrammen, gemeinsamer Watchlist und Export nach Excel oder JSON will, ist das **AMZ Data Tracker**. Die Abrechnungspläne teilt er sich mit der Scraper API.

| | Dieses Repository | AMZ Data Tracker |
| --- | --- | --- |
| **Wo es läuft** | Dein Rechner oder GitHub Actions | Gehostet bei Pangolinfo |
| **Was du bekommst** | Watchlist, geplanter Abruf, SQLite/JSON-Diffs, Alerts in deine eigenen Kanäle | Watch-Objekte, geplante Aufgaben, Verlauf, Team-Export |
| **Diagramme und Excel** | Bei Bedarf auf den Snapshot-Dateien selbst bauen | Eingebaut |
| **Credits** | `pointCost` der Scraper API (Produktdetail und Follow Seller stehen jeweils bei 1 Credit) | 1,5 Credits pro Seite, laut Tracker-FAQ |

**Tracker und Skills:** [Einstieg (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) · [Watchlist (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement) · [Aufgaben (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement) · [FAQ (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq) · [Gemeinsame Pläne (EN)](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) · [Daily Competitor Radar (EN)](https://docs.pangolinfo.com/en-help-center/skills) · [Skills (ZH)](https://docs.pangolinfo.com/cn-help-center/skills)

---

## FAQ {#faq}

<details>
<summary>Warum nicht changedetection.io oder einen anderen HTML-Wächter für Amazon-Preise?</summary>
<p>Diese Werkzeuge vergleichen Markup. Werbung, Karussells und PLZ-abhängige Liefertexte landen im selben Alert wie der Preis. Follow-Seller-Zeilen und <code>isFeatured</code> bekommst du nicht, Proxies und Selektoren bleiben bei dir. Dieser Monitor schickt eine ASIN und einen <code>site</code>-Code an Pangolinfo und liest JSON.</p>
</details>

<details>
<summary>Wie beobachte ich Buy-Box-Wechsel und Hijacker auf dem Listing?</summary>
<p>Follow Seller in <code>config/watchlist.json</code> einschalten und <code>our_seller</code> auf deinen Shopnamen setzen. Der Monitor sieht <code>isFeatured</code> neben dem <code>seller</code> aus dem Produktdetail. Er meldet, wenn ein anderer Verkäufer das Featured Offer übernimmt oder ein neuer Hijacker (Follow Seller) auf der ASIN auftaucht.</p>
</details>

<details>
<summary>Welche Amazon-Marktplätze werden unterstützt?</summary>
<p>Die 13 Codes aus der Doku dieser Aufrufe: <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code> und <code>amz_br</code>. Eine passende <code>zipcode</code> hält den Liefertext über die Läufe stabil.</p>
</details>

<details>
<summary>Wie viele API-Credits kostet ein geplanter Check?</summary>
<p>Produktdetail und Follow Seller stehen für JSON jeweils bei 1 Credit, ein erfolgreiches Paar also bei 2 Credits pro ASIN vor den optionalen Aufrufen. Bewertungen sind in der API-Übersicht 5 und 5 pro Seite, wenn <code>pageCount</code> gesetzt ist. Keyword und Best Sellers kosten je 1. Abgleichen mit <code>pointCost</code> in der Antwort. Der Free-Plan ist mit 60 Credits dokumentiert.</p>
</details>

<details>
<summary>Kann es an Slack, Feishu, WeCom oder persönliches WeChat senden?</summary>
<p>Slack läuft über <code>WEBHOOK_URL</code>. E-Mail, Feishu/Lark, ein WeCom-Gruppen-Bot und Apprise (Discord, Telegram, Teams und andere) sind die weiteren eingebauten Wege. Für persönliches WeChat gibt es hier keine offizielle API. Nimm einen WeCom-Gruppen-Bot, eine Webhook-Brücke, die du schon betreibst, oder Apprise.</p>
</details>

<details>
<summary>Dieses GitHub-Repo oder AMZ Data Tracker?</summary>
<p>Dieses Repo, wenn du einen Python-Job in deinem eigenen Takt willst, Snapshots auf der Platte und Alerts in dein eigenes Postfach oder in den Chat. AMZ Data Tracker, wenn das Team den gehosteten Arbeitsplatz, den Verlauf, Diagramme und den Export nach Excel oder JSON braucht.</p>
</details>

---

## Verwandte Projekte {#related-projects}

| Projekt | Was es ist |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Offizielle Beispiele der Scraper API und der offene Keyword-Seiten-Parser |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Beispiele der Follow-Seller-API |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | MCP-Server für Amazon-Bewertungsrecherche |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | MCP-Brücke zu den Amazon-Werkzeugen von Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Voice-of-Customer-Skill auf der Bewertungssammlung |
| [pangolinfo.com](https://www.pangolinfo.com) · [API-Doku](https://docs.pangolinfo.com) · [llms.txt](https://docs.pangolinfo.com/llms.txt) | Offizielle Seite, API-Referenz und der Doku-Index für Agents |

## Lizenz {#license}

[MIT](LICENSE) © 2026 PANGOLIN INFO TECH PTE. LTD.
