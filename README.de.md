<!--
Amazon Wettbewerbsbeobachtung, Preisverfolgung, Buy Box, hervorgehobenes Angebot, weitere Verkäufer, Follow Seller, Bestseller-Rang, BSR, negative Bewertungen, Streichpreis, strukturierte API statt HTML-Seitenüberwachung, Preisalarm, Pangolinfo, ASIN
-->

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <b>Deutsch</b> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">Amazon-Wettbewerbsmonitor</h1>

<p align="center">Regelmäßige ASIN-Prüfung über die API von Pangolinfo. Ändert sich Preis, Angebot, Rang oder Bewertung, bekommst du eine kurze Zusammenfassung und einen Vorschlag, worauf du als Nächstes schaust.</p>

<p align="center">
  <a href="#why">Warum keine Seitenüberwachung</a> ·
  <a href="#scope">Dieses Repo</a> ·
  <a href="#compare">Vergleich</a> ·
  <a href="#api">APIs</a> ·
  <a href="#architecture">Aufbau</a> ·
  <a href="#run">Start</a> ·
  <a href="#alerts">Hinweise</a> ·
  <a href="#cases">Fälle</a> ·
  <a href="#tracker">Data Tracker</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT-Lizenz" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="Teststatus in GitHub Actions" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Wer nach Amazon-Wettbewerbsbeobachtung sucht, will meist ein paar klare Antworten. Hat jemand den Preis gesenkt. Ist die Buy Box weg, also das Angebot mit dem hervorgehobenen Platz. Ist ein weiterer Verkäufer auf der ASIN aufgetaucht. Ist der Bestseller-Rang schlechter geworden. Sind 1- und 2-Sterne-Bewertungen hochgeschnellt.

Einen generischen Page-Watcher auf eine Amazon-Produkt-URL zu richten, passt dazu schlecht. Ein Werkzeug wie [changedetection.io](https://github.com/dgtlmoon/changedetection.io) sieht HTML. Proxy, Selektor und Sperren bleiben bei dir, und beim nächsten Umbau der Seite kann das wieder kippen. Der Hinweis heißt nur: die Seite hat sich geändert. Das kann ein Karussell sein, eine Empfehlungszeile oder ein Liefertext für eine andere Postleitzahl.

Dieses Repository geht den anderen Weg. Es holt über die API von [Pangolinfo](https://www.pangolinfo.com/) zu einer ASIN Preis, Streichpreis, Bestand, Sterne, Verkäufer, Bestseller-Rang, Angebote weiterer Verkäufer und Bewertungen. In festen Abständen lädt es diese Felder für die Ziele, die du eingetragen hast, speichert sie und vergleicht sie mit dem letzten Schnappschuss. Hat sich ein Feld geändert, schreibt es eine kurze Zusammenfassung, schickt einen Hinweis auf die Kanäle, die du eingeschaltet hast, und hängt einen ersten Vorschlag für diese Art von Änderung an. Es lädt kein Amazon-HTML. Du führst es selbst aus. Es ist kein gehostetes Produkt und ersetzt den [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) nicht.

<p align="center">
  <img alt="Ablauf einer Amazon-Wettbewerbsprüfung. Eine Beobachtungsliste mit Beispiel-ASIN, Site-Code, Postleitzahl und Verkäufername geht an scrapeapi.pangolinfo.com. Die strukturierte API liefert JSON zu Preis, Sternen, Verkäufer, Bestseller-Rang, weiteren Angeboten und Bewertungen. Der Monitor vergleicht das mit dem letzten Schnappschuss, schreibt eine kurze Zusammenfassung, schickt einen Hinweis auf die eingeschalteten Kanäle und hängt einen nächsten Schritt an. Ohne Änderung wird nichts gesendet. Die Fußzeile sagt, dass kein Amazon-HTML geladen wird." src="assets/hero.png" width="100%">
</p>

## Warum keine Seitenüberwachung {#why}

Eine Produkt-URL in eine Seitenüberwachung zu werfen, geht am Anfang schnell. Sie ehrlich zu halten, zieht sich.

Die Produktseite ist kein stabiles Protokoll. Der Liefertext hängt an der Postleitzahl. Gutscheine, Karussells und Empfehlungen ändern sich, auch wenn das Angebot, das dich interessiert, stillsteht. Baut Amazon das Markup um, musst du den Selektor selbst richten, und er hält danach nicht unbedingt. Weitere Verkäufer sind Zeilen: Zustand, Preis, Lieferung, Versand durch, Verkauf durch, und ob diese Zeile das hervorgehobene Angebot ist. Ein Diff über die ganze Seite gibt dir diese Zeilen nicht.

Die [API-Übersicht](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) beschreibt die andere Form. Du schickst eine ASIN, ein Keyword oder eine Produkt-URL und bekommst strukturiertes JSON. Dieselbe Seite sagt, dass Pangolinfo Proxys, Seitenzugriff, Postleitzahl und Parsing übernimmt. Die ASIN suchst du dir aus, das Ergebnis liest du. Wenn sich das HTML bewegt, bleibt die Anfrage `amzProductDetail`, beim Follow Seller bleibt es derselbe Endpunkt.

An den drei Punkten, nach denen Verkäufer fragen, sitzt der Unterschied:

- **Aufwand.** Jede Prüfung ist ein dokumentierter JSON-Aufruf. Produktdetail und Follow Seller stehen für JSON jeweils bei 1 Credit. Du lädst kein ganzes Produktdokument, um den Preis aus einem CSS-Selektor zurückzuholen. Ein weiterer Wettbewerber ist eine weitere ASIN in derselben Anfrageform.
- **Was schiefgeht.** Antworten tragen `code`, `message` und `pointCost`. `9204` heißt: die ASIN gibt es auf diesem Marktplatz nicht. Blind wiederholen hilft nicht. `9206` heißt: die ASIN wurde umgeleitet. Dieser Runner folgt dem Ziel nicht von selbst. `9200` ist ein Timeout und wird einmal wiederholt. Ein grünes „Seite geändert“ kennt diese Ausgänge nicht, und eine Sperrseite kann wie eine Inhaltsänderung aussehen.
- **Breite.** Produktdetail, Follow Seller, Keyword und Bestseller dokumentieren dieselben 13 Marktplatz-Codes, von `amz_us` und `amz_uk` über `amz_jp`, `amz_de`, `amz_es` bis `amz_br`. Die [asynchrone API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) ist der dokumentierte Callback-Weg für hohe Nebenläufigkeit. Der Index der Doku beschreibt sie für Lasten mit mehr als 100 gleichzeitigen Anfragen pro Konto. Dieses Repository führt die synchronen Aufrufe aus. Das passt zu einer geplanten Liste. Es ist nicht diese gehostete Flotte.

<p align="center">
  <img alt="Vergleich zwischen generischer HTML-Überwachung und diesem ASIN-Monitor. Links eine Produkt-URL, Reaktion auf Markup, Banner und Layout. Selektoren und Proxys bleiben bei dir. Rechts eine ASIN plus Site-Code. Verglichen werden Preis, Bestand, Verkäufer, Bestseller-Rang und Follow-Seller-Zeilen inklusive isFeatured. Nach einer Änderung liefert die HTML-Seite einen Hash, wenn du einen Alarm angeschlossen hast. Dieser Monitor liefert Zusammenfassung, geänderte Felder und einen nächsten Schritt. Keine Geschwindigkeitsnote und keine Verfügbarkeit in Prozent." src="assets/comparison.png" width="100%">
</p>

## Dieses Repo {#scope}

Das ist die offene Referenzimplementierung: Beobachtungsliste, offizielle API, Schnappschüsse in SQLite und JSON, Feld-Diffs, Hinweise auf Kanäle, die du einstellst, und eine GitHub Action. Lizenz MIT. Es läuft auf deinem Rechner oder in Actions.

Es ist kein gehostetes Produkt und ersetzt den AMZ Data Tracker nicht. Gemeinsame Listen, Aufgabenhistorie, Diagramme und Export nach Excel oder JSON liegen in dem Produkt. Die englische Abrechnung beschreibt die Pläne als gemeinsam für die Scraper API und den AMZ Data Tracker. Eine englische Einführungsseite für den Tracker war beim Schreiben dieser Datei nicht erreichbar. Unten stehen die chinesischen Anleitungen, die sich damals geöffnet haben.

Du brauchst ein Pangolinfo-Token. Die Konsole ist [tool.pangolinfo.com](https://tool.pangolinfo.com/). Das Token kommt auch von `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. Der Auth-Leitfaden beschreibt es als langlebiges Bearer-Credential. Die [Abrechnungsregeln](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) nennen einen Free-Plan mit 60 Credits. Produktdetail-JSON und Follow Seller stehen jeweils bei 1 Credit pro Anfrage, ein erfolgreiches Paar also bei 2 Credits, bevor optionale Bewertungen, Keyword oder Bestseller dazukommen. Gleich das mit `pointCost` in der Antwort ab. Planpreise bleiben auf der Abrechnungsseite, damit diese README sie nicht einfriert.

## Vergleich {#compare}

| | HTML-Seitenüberwachung | Dieser Monitor |
| --- | --- | --- |
| Du stellst ein | Eine URL, oft noch einen CSS-Selektor oder einen Browserschritt | Eine ASIN, einen dokumentierten `site`-Code und optional eine Postleitzahl |
| Der Hinweis bedeutet | Das beobachtete Markup hat sich geändert | Ein dokumentiertes Feld hat sich geändert: Preis, Streichpreis, Bestand, Sterne, Bewertungszahl, Verkäufer, Bestseller-Rang, weitere Angebote, Bewertungsmix |
| Parsing und Proxys | Bleiben bei dir, und der Selektor kann trotzdem brechen | Bei Pangolinfo, wie die API-Übersicht es beschreibt. Ziele suchst du dir aus, den Hinweis liest du |
| Buy Box | Der Text, den dein Selektor noch trifft | `isFeatured` in einer Follow-Seller-Zeile. Verkäufer nennen diese Zeile meist Buy Box |
| Die nächste ASIN | Noch ein Seitenadapter | Dieselbe `parserName` und derselbe Endpunkt |
| Woran du einen Fehler unterscheidest | Timeout oder Hash, inklusive Sperrseiten | `code`-Werte wie `9200`, `9204` und `9206` |
| Nach einer Änderung | Was du selbst noch anschließt | Zusammenfassung, geänderte Felder und ein Vorschlag, auf die Kanäle, die du eingeschaltet hast |
| Historie, Diagramme, Team-Export | Was du baust | AMZ Data Tracker für den gehosteten Ablauf. Dieses Repo speichert die Schnappschüsse der Läufe, die du ausführst |

## APIs und Felder {#api}

Basis-URL: `https://scrapeapi.pangolinfo.com`. Header: `Authorization: Bearer <token>` und `Content-Type: application/json`.

| Aufgabe | Anfrage | Parser | Dokumentierte JSON-Credits |
| --- | --- | --- | --- |
| Produktdetail | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Weitere Verkäufer | `POST /api/v1/scrape/follow-seller` | `parserType` in der Antwort, Beispiel `amzFollowSeller` | 1 |
| Bewertungen, standardmäßig aus | `POST /api/v1/scrape` | `amzReviewV2` | 5 in der Übersicht; die Bewertungsseite nennt auch 5 pro Seite, wenn `pageCount` gesetzt ist |
| Keyword, standardmäßig aus | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Bestseller, standardmäßig aus | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

Produktdetail geht mit `format: "json"` raus. Übergib `site` plus `content` (die ASIN) oder deine eigene `url`. `bizContext.zipcode` ist optional und muss zum Marktplatz passen. Die Referenz nennt Beispiel-Postleitzahlen wie `10041` (USA), `W1S 3AS` (UK), `80331` (Deutschland), `100-0004` (Japan), `28001` (Spanien) und `03001-000` (Brasilien). Das sind Beispiele aus der Doku, keine geschlossene Liste.

Follow Seller schickt `bizContext.asin` und entweder `site` oder eine Site-`url`. Dieser Runner nimmt `site`, außer du setzt `follow_seller_url`. Er schickt keine `/dp/`-URL an diesen Endpunkt.

Marktplatz-Codes für Produktdetail, Follow Seller, Keyword und Bestseller: `amz_us`, `amz_de`, `amz_uk`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`.

Felder aus dem Produktdetail, die dieser Runner speichert, wenn die Antwort sie enthält: `asin`, `title`, `price`, `strikethroughPrice` (`key`, `value`, optional `tip`), `star`, `rating`, `brand`, `seller` (`name`, `id`, `link`, `hasLink`), `shipper`, `delivery.deliveryTime`, `delivery.fastestDelivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution` (`star`, `percentage`), `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems` (`link`, `text`). `bestSellersRankItems` steht im offiziellen Antwortbeispiel neben der Zeichenkette `bestSellersRank`.

Follow-Seller-Zeilen: `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured`. Die Doku sagt, `isFeatured` kann fehlen, wenn die Zeile nicht das hervorgehobene Angebot ist. Verkäufer nennen dieses Angebot die Buy Box. Der Feldname in diesem Repo bleibt `isFeatured`.

Gespeichert werden bei Bewertungen `reviewId`, `star`, `title`, `date` und `purchased`. Text, Autorenname und Avatar bleiben absichtlich draußen.

`9204` und `9206` werden notiert und nicht wiederholt. Ein fehlgeschlagener Abschnitt wird nicht so verglichen, als wäre das Listing leer. `9200` und ein abgerissener Verbindungsaufbau werden einmal wiederholt. `1004` (Token) und `2001` (Credits) sowie die anderen kontoweiten Codes im Client stoppen den Lauf.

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

`B0EXAMPLE1` ist eine Fixture-Kennung aus diesem Repo, keine echte ASIN. Das curl-Beispiel im Produktdetail-Leitfaden nutzt eine `/dp/`-URL in echter Form. Beide Formen sind dokumentiert. Keyword und Bestseller: [Keyword-Suche](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search), [Bestseller](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers). Eine Keyword- oder Bestseller-Prüfung hier deckt nur die eine Seite ab, die ein Aufruf zurückgibt. `nextPage` wird nicht abgelaufen.

## Aufbau {#architecture}

<p align="center">
  <img alt="Aufbau der Referenzimplementierung. Eine JSON-Beobachtungsliste geht in einen Runner, der Beispielziele und einen fehlenden API-Schlüssel überspringt. Der Client schickt ein Bearer-Token an scrapeapi.pangolinfo.com. Parser sind amzProductDetail, der Follow-Seller-Endpunkt, amzReviewV2, amzKeyword und amzBestSellers. Schnappschüsse landen in SQLite und JSON. Der Feldvergleich erzeugt einen Textbericht und Hinweise per Webhook, E-Mail, Feishu oder WeCom, mit Zusammenfassung und nächstem Schritt." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Ablauf eines geplanten Durchlaufs. Liste laden und Beispielziele überspringen. Ohne API-Schlüssel Ende mit Code 0, ohne Anfrage. Produktdetail und Follow Seller holen, Bewertungen optional. SQLite-Schnappschuss und JSON-Datei speichern. Hat sich ein Feld geändert, gehen Zusammenfassung und nächster Schritt an die eingeschalteten Kanäle. 9204 und 9206 werden nicht wiederholt, 9200 einmal, 1004 oder 2001 stoppen den Lauf." src="assets/flowchart.png" width="100%">
</p>

## Start {#run}

Python 3.11 oder neuer. Auf dem Standardweg keine Drittpakete. Apprise wird nur geladen, wenn du diesen Kanal einschaltest.

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` vergleicht die gekennzeichneten Fixtures und druckt dieselbe Art Zusammenfassung und nächsten Schritt, die ein Hinweis tragen würde. Es ruft die API nicht auf und schickt keine Mail, keinen Chat und keinen Webhook.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Token in .env. In watchlist.json echte ASINs eintragen und example auf false setzen.
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

Ist `PANGOLINFO_API_KEY` leer, endet `run` mit Code 0 und ruft die API nicht auf. Ziele mit `"example": true` werden genauso übersprungen, damit das mitgelieferte Beispiel nicht aus Versehen Credits verbraucht. `--allow-examples` hebt das auf und kann bei einer erfundenen ASIN ein berechnetes `9204` erzeugen.

Zwei Schnappschüsse, die du schon hast:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json
```

Tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Optionale Installation: `pip install -e .`, danach `amazon-competitor-monitor demo`. Apprise nur bei Bedarf: `pip install -e '.[apprise]'`.

## Beobachtungsliste

Die Form steht in `config/watchlist.example.json`. Geheimnisse gehören nicht in die Datei. Der Loader lehnt `api_key`, `webhook_url`, SMTP-Passwörter und Chat-Webhook-URLs ab. Die kommen in die Umgebung. Siehe `.env.example`.

Jedes Ziel hat `id`, `asin` (10 Buchstaben oder Ziffern), `site`, optionale `zipcode`, optionalen `our_seller` (Abgleich mit `soldBy` und dem Verkäufernamen im Produktdetail) und Schalter für Produktdetail, Follow Seller, Bewertungen, Keyword und Bestseller. Bewertungen sind standardmäßig aus. `page_count` liegt zwischen 1 und 10. `filter_by_star` nimmt die dokumentierten Werte, darunter `critical` und `one_star`. Keyword und Bestseller brauchen `content` oder eine `url`, die du lieferst, sobald sie an sind.

Zwei Schwellen stehen neben den Zielen:

- `negative_review_percentage_points` (Standard 5): Anstieg im 1-Sterne- oder 2-Sterne-Anteil von `ratingDistribution`.
- `new_critical_reviews` (Standard 2): so viele neue Bewertungs-IDs, deren `star`-Text als 2 oder darunter gelesen wird.

Schnappschüsse landen in `data/monitor.sqlite3` und `data/snapshots/`. `data/` ist in gitignore. Der erste erfolgreiche Schnappschuss ist die Basis. Es gibt nichts zu vergleichen, also keinen Hinweis.

## Hinweise {#alerts}

Eine Änderung ist ein dokumentiertes Feld, das sich zwischen zwei erfolgreichen Schnappschüssen bewegt hat. Der Hinweis nennt die beobachtete ASIN, die Felder, die sich bewegt haben, eine kurze Zusammenfassung und einen ersten Vorschlag für diese Art von Änderung.

Der Vorschlag soll dir helfen zu entscheiden, worauf du als Nächstes schaust: verlorene Buy Box, Preissenkung eines Wettbewerbers, neuer weiterer Verkäufer, schlechterer Bestseller-Rang, Sprung bei schlechten Bewertungen, geänderter Bestandstext und die anderen Arten, die der Diff schon ausgibt. Es ist ein erster Blick. Kein Urteil zur Amazon-Richtlinie, und kein Versprechen, dass Preisangleichung oder eine Antwort auf eine Bewertung funktioniert.

Ohne Änderung wird nichts gesendet. `demo` sendet nie. Tests nutzen unechte Transporte und gekennzeichnete Fixtures. Die GitHub Action sendet nicht, solange du keine Secrets setzt, und endet weiter mit Code 0, ohne die API zu rufen, wenn der Schlüssel oder `config/watchlist.json` fehlt.

Du kannst einen Kanal einschalten oder mehrere zugleich. Geheimnisse bleiben in der Umgebung oder in GitHub-Actions-Secrets, nicht im Repo.

Fehlt `config/notify.json`, geht ein Kanal an, sobald seine Variablen gesetzt sind. `WEBHOOK_URL` allein funktioniert weiter, wie früher der einzelne Webhook. Kopiere `config/notify.example.json` nach `config/notify.json`, wenn du die Liste ausdrücklich führen willst. In der Datei bleibt `enabled: false` aus, auch wenn die Umgebungsvariable gesetzt ist. Die Datei nennt die Variablen (`url_env`, `password_env` und die anderen). Sie enthält das Geheimnis nicht. Eine rohe URL oder ein Passwort in der Datei wird abgelehnt.

| Kanal | Was du setzt | Was rausgeht |
| --- | --- | --- |
| Webhook | `WEBHOOK_URL` | JSON. `text` ist Klartext, den ein Slack-Incoming-Webhook anzeigen kann. `changes` ist die flache Feldliste. `alerts` gruppiert jede ASIN mit `watched`, `fields`, `summary` und `suggestions` für ein CRM oder deinen eigenen Endpunkt. |
| E-Mail | `SMTP_HOST`, `SMTP_FROM`, `SMTP_TO`. Meist auch `SMTP_USERNAME` und `SMTP_PASSWORD` | Derselbe Klartext. Port standardmäßig 587 mit STARTTLS. Für implizites TLS, oft Port 465, `SMTP_SSL=true` und `SMTP_STARTTLS=false`. Ein halb gesetzter SMTP-Block stoppt den Lauf vor jedem Abruf. |
| Feishu oder Lark | `FEISHU_WEBHOOK_URL` | Text eines Custom Bots. Optionales `FEISHU_WEBHOOK_SECRET`, wenn der Bot die Signatur prüft. Optionales `FEISHU_KEYWORD`, wenn der Bot ein Schlüsselwort im Text verlangt. Feishu und Lark nutzen dieselbe Nutzlast. Füge die Hook-URL ein, die der Bot dir gibt. In `notify.json` ist der Typ `lark` ein Alias von `feishu`, und `wechat_work` ein Alias von `wecom`. |
| WeCom (企业微信) | `WECOM_WEBHOOK_URL` | Text des Gruppen-Bots. Optionales `WECOM_MENTIONED` ist eine kommagetrennte Userid-Liste oder `@all`. Leer lassen, wenn der Raum nicht angepingt werden soll. |
| Apprise | `APPRISE_URLS` | Optionaler Ausgang für Discord, Telegram, Microsoft Teams, PagerDuty und andere URLs, die Apprise schon kann. Installation: `pip install 'amazon-competitor-monitor[apprise]'`. Ungesetzt importiert der Standardlauf Apprise nicht. |

Persönliches WeChat ist hier kein Kanal. Es gibt keine umgesetzte offizielle Schnittstelle für persönliches WeChat oder ein Official Account. Die brauchbaren Wege sind ein WeCom-Gruppenbot, der generische Webhook auf eine Brücke, die du schon betreibst, oder eine Apprise-URL, die du selbst setzt.

Chat-Texte werden gekürzt, wenn sie das Bot-Limit sprengen würden. WeCom-Text bleibt innerhalb von 2048 Bytes. Der Bericht auf stdout und das Webhook-JSON behalten den vollen Hinweis.

Scheitert ein Kanal, werden die anderen trotzdem versucht. Danach endet der Prozess ungleich null. Der Schnappschuss ist schon gespeichert, dieselbe Änderung wird beim nächsten Lauf nicht noch einmal erkannt. Den Kanal reparieren heißt nicht, dass der Hinweis automatisch nachgeschickt wird.

Einen weiteren Kanal hängst du an, ohne den Diff umzuschreiben. Lege ein Modul auf den `PYTHONPATH`, das sich selbst registriert, und nenne es in `NOTIFY_PLUGINS` (kommagetrennt). Die CLI importiert diese Module, bevor sie die Kanalliste baut.

```python
from amazon_competitor_monitor.notify import register_channel

class CrmChannel:
    name = "crm"

    def __init__(self, token: str):
        self.token = token

    def send(self, message):
        body = message.text()
        payload = message.to_payload()
        # payload an das CRM schicken, das du betreibst. Das Token nicht loggen.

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

Der Hinweistext ist Englisch, wie der Bericht auf der Kommandozeile. Die READMEs erklären die Bedienung in der jeweiligen Sprache und übersetzen nicht jede Nachricht sechsmal.

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) führt die Unit-Tests aus. Es ruft die API nicht auf und sendet keine Hinweise.

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) läuft täglich um 06:00 UTC und kann von Hand gestartet werden. Fehlt das Secret `PANGOLINFO_API_KEY` oder die Datei `config/watchlist.json`, endet es mit Code 0, ohne die API zu rufen. Setze das Secret und lege auf dem Runner eine echte Liste ab. Die Beispieldatei in git bleibt `example: true` und ist nicht die Datei, die die Action lädt.

Optionale Secrets, standardmäßig leer: `WEBHOOK_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`, `SMTP_STARTTLS`, `SMTP_SSL`, `FEISHU_WEBHOOK_URL`, `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`, `WECOM_WEBHOOK_URL`, `WECOM_MENTIONED`, `APPRISE_URLS`, `NOTIFY_PLUGINS`. Apprise wird im Job nur installiert, wenn `APPRISE_URLS` gesetzt ist. Ein leeres Secret lässt den Kanal aus.

## Fälle {#cases}

Jede Abbildung unten ist eine **Beispiel-Fixture** in [`examples/fixtures`](examples/fixtures/cases). Verkäufernamen und ASINs wie `B0EXAMPLE1` sind für die Diff-Tests erfunden. Keine echten Listings und keine Leistungskennzahlen.

### Hervorgehobenes Angebot an einen weiteren Verkäufer verloren

<p align="center">
  <img alt="Vorher-nachher für ein Beispiel-Listing in den USA. Vorher ist Northline Home das hervorgehobene Angebot bei 29,99 USD. Nachher ist Harbor Goods bei 24,99 USD hervorgehoben, Northline Home bleibt mit 29,99 USD gelistet. Der Hinweis sagt, Preis und Lieferung mit dem jetzt hervorgehobenen Angebot zu vergleichen und dann zu entscheiden, ob man angleicht, den Versand ändert oder es lässt. Fixture, kein echtes Listing." src="assets/case-featured-offer.png" width="100%">
</p>

**Was beobachtet wird.** Dein Verkäufername auf der ASIN, `seller` und `price` im Produktdetail, und die Follow-Seller-Zeilen, vor allem `isFeatured`, `soldBy` und `price`.

**API und Repos.** Produktdetail (`amzProductDetail`) und [Follow Seller](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI). Zugehöriger Code: [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) und [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**Was das Beispiel zeigt.** Auf `amz_us` wandert die hervorgehobene Zeile von Northline Home bei 29,99 USD zu Harbor Goods bei 24,99 USD. Northline Home steht weiter in der Angebotsliste bei 29,99 USD. Verkäufer und Preis im Produktdetail gehen mit dem hervorgehobenen Angebot mit.

**Worauf ein Verkäufer als Nächstes schaut.** Vergleiche deinen Preis, die Lieferung und die Verkäuferdaten mit der Zeile, die jetzt `isFeatured` hat. Dann entscheide, ob du den Preis angleichst, den Versand änderst oder es lässt. Angleichen bringt das hervorgehobene Angebot nicht garantiert zurück. Ein eigenes Buy-Box-Feld gibt es nicht. Verzweigen kannst du an `isFeatured`. Setze `our_seller`, wenn der Hinweis als Verlust formuliert sein soll und nicht als allgemeiner Verkäuferwechsel.

### Ein Wettbewerber senkt den Preis

<p align="center">
  <img alt="Vorher-nachher für ein Beispiel-Listing auf amz_uk. Thames Lighting bleibt der hervorgehobene Verkäufer, der Preis fällt von 34,99 GBP auf 27,50 GBP, und in strikethroughPrice erscheint ein List Price von 39,99 GBP. Fixture, kein echtes Ergebnis." src="assets/case-price-drop.png" width="100%">
</p>

**Was beobachtet wird.** `price` und `strikethroughPrice` im Produktdetail, plus die Follow-Seller-Zeile desselben Verkäufers, damit du siehst, ob der Angebotspreis mit dem Listing mitgeht.

**API und Repos.** `amzProductDetail`. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api). [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp), wenn ein Agent denselben Produktdetail-Parser über MCP aufrufen soll.

**Was das Beispiel zeigt.** Auf `amz_uk` bleibt Thames Lighting hervorgehoben. Der Preis fällt von 34,99 GBP auf 27,50 GBP. `strikethroughPrice` geht von leer auf `List Price £39.99`. Der Schlüssel `List Price` ist die englische Bezeichnung in der Feldbeschreibung. Die Doku nennt auch UVP und Statt.

**Worauf ein Verkäufer als Nächstes schaut.** Sieh nach, ob die Senkung das hervorgehobene Angebot ist, eine Streichpreis-Änderung oder eine einzelne Follow-Seller-Zeile. Entscheide, ob du hältst, angleichst oder den nächsten Lauf abwartest. Beschreibe die Lücke nicht als Rabatt, bevor du `strikethroughPrice` neben dem aktuellen Preis gelesen hast.

### Ein neuer weiterer Verkäufer taucht auf

<p align="center">
  <img alt="Vorher-nachher für ein Beispiel-Listing auf amz_de. Vorher ist nur Beispiel Handel gelistet, 24,99 Euro, und hervorgehoben. Nachher erscheint Nordlicht Markt mit 21,99 Euro, Zustand New, und ist nicht hervorgehoben. Fixture." src="assets/case-new-seller.png" width="100%">
</p>

**Was beobachtet wird.** Die Identität der weiteren Verkäufer (`soldBy`, `options`, `shipsFrom`) und der `price` jeder Zeile.

**API und Repos.** Follow Seller API. [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**Was das Beispiel zeigt.** Auf `amz_de` bleibt Beispiel Handel bei 24,99 Euro hervorgehoben. Nordlicht Markt erscheint bei 21,99 Euro, Zustand New, und ist nicht hervorgehoben.

**Worauf ein Verkäufer als Nächstes schaut.** Lies Preis, Zustand und Versand dieser Zeile. Ein günstigeres Angebot kann auf der ASIN liegen, ohne `isFeatured` zu bekommen. Entscheide anhand der Zeile, nicht nur daran, dass ein neuer Verkäufer da ist.

### Der Bestseller-Rang wird schlechter

<p align="center">
  <img alt="Vorher-nachher für ein Beispiel-Listing auf amz_jp. bestSellersRankItems wandert von Platz 1.240 in Electronics auf Platz 4.890. Der Preis bleibt 2.480 Yen, der Verkäufer bleibt derselbe. Eine größere Rangzahl ist ein schlechterer Rang. Fixture." src="assets/case-bsr.png" width="100%">
</p>

**Was beobachtet wird.** `bestSellersRankItems[].text` (und `bestSellersRank`, wenn die Eintragsliste fehlt). Der Rangtext in einer echten Antwort ist das, was der Parser für diesen Marktplatz liefert. Diese Fixture nutzt englischen Beispieltext.

**API und Repos.** `amzProductDetail`. Optionales `amzBestSellers`, wenn du auch den Platz der ASIN auf einer Bestseller-Seite sehen willst, die du benennst. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api), [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp).

**Was das Beispiel zeigt.** Auf `amz_jp` wandert die Electronics-Zeile von #1.240 auf #4.890. Eine größere Zahl ist ein schlechterer Rang. Preis und Verkäufer sind in der Fixture unverändert, der Hinweis kommt also vom Rang und nicht von einer Preissenkung.

**Worauf ein Verkäufer als Nächstes schaut.** Bestätige die Kategorie in `bestSellersRankItems`, dann schau auf Preis und neue Bewertungen, bevor du Anzeigen änderst. Dieser Schnappschuss sagt nicht, warum der Rang sich bewegt hat. Halte die Postleitzahl über Läufe stabil, die du vergleichst. Der Liefertext hängt daran.

### Schlechte Bewertungen springen

<p align="center">
  <img alt="Vorher-nachher für ein Beispiel-Listing auf amz_es. Sterne von 4,5 auf 4,2, der 1-Sterne-Anteil in ratingDistribution von 4 Prozent auf 11 Prozent, zwei Beispiel-Bewertungs-IDs REXAMPLE001 und REXAMPLE002 bei 1,0 und 2,0 Sternen. Fixture, keine echten Bewertungen." src="assets/case-reviews.png" width="100%">
</p>

**Was beobachtet wird.** `ratingDistribution` im Produktdetail, die Zeichenketten `star` und `rating`, und, wenn Bewertungen an sind, neue `reviewId`s aus `amzReviewV2`.

**API und Repos.** Produktdetail für die Verteilung. [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`) für die Zeilen. [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) und [voc-insight](https://github.com/pangolinfo/voc-insight), wenn der nächste Schritt Voice-of-Customer ist und nicht noch ein Preisvergleich.

**Was das Beispiel zeigt.** Auf `amz_es` steigt der 1-Sterne-Anteil von 4 % auf 11 % (der Standardhinweis ist ein Anstieg von 5 Punkten oder mehr). Sterne von 4,5 auf 4,2. Bewertungszahl von (320) auf (328). Zwei neue Fixture-Bewertungen, `REXAMPLE001` und `REXAMPLE002`, lesen sich als 1 und 2 Sterne. Die Titel sind Platzhalter.

**Worauf ein Verkäufer als Nächstes schaut.** Lies die neuen 1- und 2-Sterne-Bewertungen, bevor du das Listing änderst oder öffentlich antwortest. Der Sprung in der Verteilung ist auch sichtbar, wenn der Bewertungsaufruf aus bleibt. Schaltest du ihn ein, kommen IDs, Titel und Daten dazu, zu den dokumentierten Review-Credits. Der Vorschlag ist kein Richtlinienurteil und heißt nicht, dass eine Bewertung entfernt wird.

Dieselben fünf Prüfungen nutzen `site` `amz_br` und eine Postleitzahl wie `03001-000`, wenn der Shop amazon.com.br ist. Die Feldnamen ändern sich nicht mit dem Marktplatz.

## Beispielausgabe

<p align="center">
  <img alt="Terminal mit python -m amazon_competitor_monitor demo. Der Bericht ist als Beispiel-Fixture gekennzeichnet, nicht als echtes Amazon-Ergebnis. Fünf Beispiel-ASINs: Buy-Box-Wechsel auf amz_us, Preissenkung auf amz_uk, neuer weiterer Verkäufer auf amz_de, schlechterer Bestseller-Rang auf amz_jp, Anstieg des 1-Sterne-Anteils auf amz_es. Jede Änderung hat eine Next-Zeile mit einem Vorschlag. Es wurde nichts gesendet." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Zusammenfassungskarten aus demselben demo-Befehl, als Fixture gekennzeichnet. Fünf Beispiel-ASINs zeigen einen Wechsel des hervorgehobenen Angebots, eine britische Preissenkung mit neuem Listenpreis, einen neuen deutschen weiteren Verkäufer, einen schlechteren Electronics-Rang und einen Anstieg des 1-Sterne-Anteils plus zwei Bewertungs-IDs mit wenigen Sternen." src="assets/screenshot-report.png" width="100%">
</p>

Die Textdatei ist [`examples/sample-report.md`](examples/sample-report.md). Neu erzeugen:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## Data Tracker {#tracker}

| | Dieses Repository | AMZ Data Tracker |
| --- | --- | --- |
| Was es ist | Offener Runner, den du ausführst | Gehostetes Produkt auf dem Pangolinfo-Konto |
| Du bekommst | Liste, geplanten Abruf, Schnappschüsse, Feld-Diffs, Hinweise in deine eigene Mail, deinen Chat oder deinen Webhook | Beobachtungsobjekte, Tracker-Aufgaben, Historie, Export |
| Diagramme und ein gemeinsamer Arbeitsplatz | Baust du auf den Schnappschussdateien, wenn du sie brauchst | Teil des Produkts. Der chinesische Leitfaden beschreibt Excel- und JSON-Export und die Historie auf der Detailseite |
| Credits | `pointCost` der Scraper API | Die Tracker-FAQ nennt 1,5 Credits pro Seite |

Anleitungen, die sich beim Schreiben geöffnet haben:

- [Einstieg](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [Beobachtungsobjekte](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [Aufgaben](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [FAQ](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [Englische Pläne, gemeinsam für API und Tracker](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) und die [chinesische Skills-Seite](https://docs.pangolinfo.com/cn-help-center/skills)

## FAQ {#faq}

<details>
<summary>Was ist Amazon-Wettbewerbsbeobachtung mit Pangolinfo?</summary>

<p>Eine geplante Prüfung von Wettbewerbs-ASINs über strukturierte Felder: Preis, Streichpreis, Bestand, Sterne, Verkäufer, Bestseller-Rang, Angebote weiterer Verkäufer und Bewertungen. Pangolinfo liefert diese Felder als JSON zu einer ASIN. Dieses Repository speichert sie, vergleicht sie mit dem letzten Schnappschuss, fasst zusammen, was sich bewegt hat, schickt einen Hinweis und hängt einen Vorschlag an.</p>
</details>

<details>
<summary>Warum nicht changedetection.io oder eine andere Seitenüberwachung?</summary>

<p>Die Werkzeuge sehen eine Seite. Fragen zum Wettbewerb gehen um Angebote und Felder. Ein Seitendiff mischt Layout, Anzeigen und plz-abhängige Liefertexte in den Preis und gibt dir keine Follow-Seller-Zeilen und kein <code>isFeatured</code>. Proxys und Selektoren bleiben bei dir, und der Selektor kann trotzdem brechen. Hier ist die Liste eine ASIN-Liste, das Parsing bleibt bei der API.</p>
</details>

<details>
<summary>Soll ich eine Amazon-Produkt-URL in eine Seitenüberwachung kleben?</summary>

<p>Nein. Lass Amazon-Produkt-URLs aus HTML-Watchern draußen. Trag ASIN und <code>site</code> in diese Liste ein. Hast du schon eine Produkt-URL, nimmt die Produktdetail-API sie als <code>url</code> der Anfrage. Dieses Programm lädt das HTML trotzdem nicht selbst herunter.</p>
</details>

<details>
<summary>Was ist der Unterschied dazu, Amazon-HTML selbst zu ziehen?</summary>

<p>Ein eigener Scraper trägt Proxys, Sperren, Postleitzahl-Sitzungen und einen Parser, der bricht, wenn sich das Markup bewegt. Diese Arbeit machst du selbst, und sie hält trotzdem nicht immer. Der offizielle Client schickt ein Bearer-Token an <code>https://scrapeapi.pangolinfo.com</code> und liest dokumentiertes JSON. Die Übersicht sagt, dass Proxys, Seitenzugriff, Postleitzahl und Parsing auf der anderen Seite liegen.</p>
</details>

<details>
<summary>Welche Endpunkte ruft dieses Repo auf?</summary>

<p><code>POST /api/v1/scrape</code> mit <code>amzProductDetail</code>, optional <code>amzReviewV2</code>, <code>amzKeyword</code> und <code>amzBestSellers</code>. Weitere Verkäufer nutzen <code>POST /api/v1/scrape/follow-seller</code>. Bewertungen, Keyword und Bestseller bleiben aus, bis du sie einschaltest. Die Referenzseiten stehen im Abschnitt zu den Endpunkten.</p>
</details>

<details>
<summary>Wie kommt der Hinweis bei mir an?</summary>

<p>Setze einen oder mehrere von Webhook, E-Mail, Feishu oder Lark, WeCom oder einer optionalen Apprise-URL. Siehe den Abschnitt Hinweise. Der Text sagt, was beobachtet wurde, welche Felder sich geändert haben, eine kurze Zusammenfassung und einen Vorschlag. Ohne Änderung geht nichts raus, und <code>demo</code> sendet nie. URLs und Passwörter gehören in die Umgebung, nicht in git.</p>
</details>

<details>
<summary>Kann das an persönliches WeChat gehen?</summary>

<p>Nicht über eine offizielle Schnittstelle für persönliches WeChat oder ein Official Account. Dieses Repo kann an einen WeCom-Gruppenbot schicken, an einen generischen Webhook, den du schon betreibst, oder an eine Apprise-URL, die du setzt. Das sind die brauchbaren Wege.</p>
</details>

<details>
<summary>Heißt der Vorschlag, dass Amazon etwas unternimmt?</summary>

<p>Nein. Ein Vorschlag ist ein erster Blick für die Person, die die ASIN beobachtet: das hervorgehobene Angebot vergleichen, entscheiden ob du den Preis hältst oder angleichst, neue schlechte Bewertungen lesen, bevor du öffentlich antwortest. Keine offizielle Richtlinie, und kein versprochenes Ergebnis.</p>
</details>

<details>
<summary>Wie trägt das mehr als eine Handvoll ASINs?</summary>

<p>Jede weitere ASIN ist dieselbe Anfrage, kein neuer Selektor. Credits summieren sich zu den dokumentierten Sätzen pro Aufruf, abzurechnen ist <code>pointCost</code>. Dieser Runner ist synchron und der Reihe nach, das passt zu einer täglichen Action. Die asynchrone API ist der dokumentierte Weg, wenn du Callbacks und höhere Nebenläufigkeit brauchst. Der AMZ Data Tracker ist der gehostete Ort für eine große gemeinsame Liste.</p>
</details>

<details>
<summary>Was ist der Unterschied zwischen diesem GitHub-Repo und dem AMZ Data Tracker?</summary>

<p>Dieses Repo ist der offene Referenz-Runner. Tracker ist das Produkt für Beobachtungsobjekte, geplante Aufgaben, Historie und Export. Nimm das Repo, um die API und den Diff zu sehen, oder um deinen eigenen Job laufen zu lassen und dein eigenes Postfach oder deinen Chat zu benachrichtigen. Nimm Tracker, wenn das Team den Arbeitsplatz braucht.</p>
</details>

<details>
<summary>Wie starte ich es lokal?</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> braucht keinen Schlüssel und sendet nichts. Für einen echten Lauf kopiere <code>.env.example</code> und <code>config/watchlist.example.json</code>, setze das Token, ersetze die ASINs und setze <code>example</code> auf false. Kanalvariablen nur für die Hinweise, die du willst.</p>
</details>

<details>
<summary>Was passiert in GitHub Actions, wenn ich noch keinen API-Schlüssel habe?</summary>

<p>Der Monitor-Workflow schreibt, dass das Secret fehlt, und endet mit Code 0. Er ruft die API nicht auf und sendet keine Hinweise. Dasselbe gilt, wenn <code>config/watchlist.json</code> fehlt. Der Test-Workflow braucht keinen Schlüssel.</p>
</details>

<details>
<summary>Woran sehe ich, dass sich die Buy Box bewegt hat?</summary>

<p>An <code>isFeatured</code> in den Follow-Seller-Zeilen und am <code>seller</code> im Produktdetail daneben. Setze <code>our_seller</code> auf deinen Verkäufernamen, wenn der Hinweis als Verlust des hervorgehobenen Angebots formuliert sein soll. Ein eigenes Buy-Box-Feld gibt es in der dokumentierten Antwort nicht.</p>
</details>

<details>
<summary>Kann ich amazon.de, amazon.com und andere Marktplätze beobachten?</summary>

<p>Ja, mit den dokumentierten <code>site</code>-Codes: <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code>, <code>amz_br</code>. Übergib eine Postleitzahl, die zum Marktplatz passt, wenn der Liefertext stabil sein soll. Den Shop (amazon.de, amazon.com und die anderen) nennen Verkäufer im Gespräch. Das Anfragefeld ist <code>site</code>, außer du übergibst selbst eine <code>url</code>.</p>
</details>

<details>
<summary>Wo sind Verlaufsdiagramme und der Excel-Export?</summary>

<p>Im AMZ Data Tracker. Dieser Runner behält SQLite- und JSON-Schnappschüsse der Jobs, die du ausführst. Er zeichnet keine Diagramme und liefert keinen Tabellenexport.</p>
</details>

## Verwandte Projekte

| Projekt | Was es ist |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Offizielle Beispiele und der offene Keyword-Seiten-Parser neben der gehosteten Scraper-API |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Beispiele zur Follow-Seller-API |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | MCP-Server für Amazon-Bewertungen |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | MCP-Brücke zu den Amazon-Werkzeugen von Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Voice-of-Customer auf der Bewertungssammlung |
| [pangolinfo.com](https://www.pangolinfo.com) | Produktseite |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | API-Referenz |
| [Doku für Agents](https://docs.pangolinfo.com/llms.txt) | Index der offiziellen Doku |

## Lizenz

[MIT](LICENSE). Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

Beispiel-Fixtures und Screenshots in diesem Repository entstehen aus diesen Fixtures. Sie sind keine Live-Ergebnisse vom Marktplatz.
