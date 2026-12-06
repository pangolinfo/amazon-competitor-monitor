<!--
Amazon Wettbewerber überwachen, Preisverfolgung, Buy Box, Folgeverkäufer, Bestsellerrang, negative Bewertungen, strukturierte API statt HTML-Seitenüberwachung, Pangolinfo, ASIN-Watchlist, amazon.de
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

<p align="center">ASINs über Preis, Featured Offer, Folgeverkäufer, Rang und Bewertungen verfolgen — mit der offiziellen strukturierten API von Pangolinfo.</p>

<p align="center">
  <a href="#why">Warum keine Seitenwächter</a> ·
  <a href="#scope">Dieses Repo</a> ·
  <a href="#compare">Vergleich</a> ·
  <a href="#api">APIs und Felder</a> ·
  <a href="#architecture">Aufbau</a> ·
  <a href="#run">Start</a> ·
  <a href="#cases">Fälle</a> ·
  <a href="#tracker">Data Tracker</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT-Lizenz" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="Teststatus der GitHub Actions" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Wer nach Amazon-Wettbewerbsüberwachung sucht, stellt meist fünf Fragen. Hat ein Wettbewerber den Preis gesenkt. Ist das Featured Offer weg. Ist ein neuer Verkäufer auf derselben ASIN aufgetaucht. Ist der Bestsellerrang schlechter geworden. Sind 1- und 2-Sterne-Bewertungen sprunghaft gestiegen.

Ein allgemeiner Seitenwächter wie [changedetection.io](https://github.com/dgtlmoon/changedetection.io) beobachtet HTML. URL, Proxy und Selektor liegen bei Ihnen, und die Meldung heißt: Die Seite hat sich geändert. Geändert haben sich vielleicht ein Karussell, ein Empfehlungsblock oder der Liefertext einer anderen Postleitzahl. [Pangolinfo](https://www.pangolinfo.com) liefert zu einer ASIN Preis, Streichpreis, Verfügbarkeit, Sterne, Verkäufer, BSR, Folgeangebote und Bewertungen als JSON. Dieses Repository speichert diese Felder und vergleicht sie.

<p align="center">
  <img alt="Diagramm der Amazon-Wettbewerbsüberwachung. Eine Watchlist aus ASINs und Site-Codes geht an scrapeapi.pangolinfo.com. Die strukturierte API liefert JSON-Felder wie Preis, Sterne, Verkäufer, Bestsellerrang und Folgeverkäufer-Angebote. Daraus werden Snapshots und ein Webhook. Der Hinweis im Bild: Es wird kein Amazon-HTML geladen." src="assets/hero.png" width="100%">
</p>

## Warum keine Seitenwächter {#why}

Eine Amazon-Produkt-URL in einen Seitenwächter zu legen, ist am ersten Tag schnell und danach teuer in der Pflege.

Die Produktseite ist kein stabiles Protokoll. Der Liefertext hängt an der Postleitzahl. Gutscheine und Empfehlungen wechseln, ohne dass sich das Angebot ändert, das Sie meinen. Wenn Amazon das Markup umbaut, reparieren Sie den Selektor. Folgeverkäufer sind Zeilen: Zustand, Preis, Lieferung, Versand durch, Verkauf durch, und ob die Zeile das Featured Offer ist. Ein Diff der ganzen Seite gibt diese Zeilen nicht her.

Die [API-Übersicht](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) beschreibt den anderen Weg: ASIN, Keyword oder Produkt-URL senden, strukturiertes JSON empfangen. Dieselbe Seite sagt, dass Pangolinfo Proxies, Seitenzugriff, Postleitzahl und Parsing übernimmt. Der Request bleibt `amzProductDetail` beziehungsweise der Follow-Seller-Endpunkt, wenn sich das HTML bewegt.

Daraus folgt der Unterschied bei den drei Punkten, nach denen Verkäufer fragen:

- **Aufwand.** Ein Check ist ein dokumentierter JSON-Call. Produktdetail und Follow Seller stehen jeweils bei 1 Credit für JSON. Sie laden kein ganzes Produktdokument, um den Preis aus einem CSS-Selektor zu lesen. Der nächste Wettbewerber ist eine weitere ASIN in derselben Request-Form.
- **Verlässlichkeit.** Antworten tragen `code`, `message` und `pointCost`. `9204` heißt: Die ASIN gibt es auf diesem Marktplatz nicht, nicht blind wiederholen. `9206` heißt: Die ASIN wurde umgeleitet; dieser Runner folgt dem Ziel nicht von selbst. `9200` ist ein Timeout. Ein grünes „Seite geändert“ kennt diese Ausgänge nicht, und eine Blockseite sieht aus wie eine Inhaltsänderung.
- **Breite.** Produktdetail, Follow Seller, Keyword und Best Sellers dokumentieren dieselben 13 Site-Codes, darunter `amz_de`, `amz_us`, `amz_uk`, `amz_jp`, `amz_es` und `amz_br`. Die [asynchrone API](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) ist der dokumentierte Callback-Weg für hohe Nebenläufigkeit; der Dokumentationsindex nennt Workloads mit mehr als 100 gleichzeitigen Requests pro Konto. Dieses Repository führt die synchronen Calls aus. Das passt zu einer terminierten Watchlist.

<p align="center">
  <img alt="Vergleich zwischen einem generischen HTML-Seitenwächter und der strukturierten ASIN-Überwachung von Pangolinfo. Links: Produkt-URL, Markup-Änderungen, Selektoren pro Seite, eigene Proxies. Rechts: ASIN plus Site-Code, Vergleich von Preis, Bestand, Verkäufer, BSR und Follow-Seller-Zeilen inklusive isFeatured. Keine Geschwindigkeitszahl und keine Verfügbarkeitsprozent." src="assets/comparison.png" width="100%">
</p>

## Dieses Repo {#scope}

Das ist die offene Referenzimplementierung: Watchlist, offizielle API, Snapshots in SQLite und JSON, Felddiffs, ein Webhook und eine GitHub Action. Lizenz: MIT. Sie läuft auf Ihrem Rechner oder in Actions.

Sie ist kein gehostetes Produkt und ersetzt nicht den [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide). Gemeinsame Watchlisten, Aufgabenhistorie, Charts und Export liegen dort. Die englische Abrechnungsdoku beschreibt die Pläne als gemeinsam für Scraper API und AMZ Data Tracker. Eine englische Tracker-Einführung war beim Schreiben dieser Datei nicht vorhanden; die chinesischen Anleitungen unten sind die Seiten, die geantwortet haben.

Sie brauchen ein Pangolinfo-Token. Die Konsole ist [tool.pangolinfo.com](https://tool.pangolinfo.com/). Dasselbe langlebige Bearer-Token kommt von `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. Die [Abrechnung](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) nennt einen Free-Plan mit 60 Credits. Produktdetail-JSON und Follow Seller stehen jeweils bei 1 Credit, ein erfolgreiches Paar also bei 2 Credits, bevor optionale Reviews, Keywords oder Best Sellers dazukommen. Abgleichen Sie das mit `pointCost` in der Antwort. Planpreise bleiben auf der Abrechnungsseite.

Für amazon.de setzen Sie `site` auf `amz_de`. Ein dokumentiertes PLZ-Beispiel ist `80331`.

## Vergleich {#compare}

| | HTML-Seitenwächter | Dieser Monitor |
| --- | --- | --- |
| Sie konfigurieren | Eine URL, oft einen CSS-Selektor oder einen Browser-Schritt | Eine ASIN, einen dokumentierten `site`-Code, optional eine PLZ |
| Die Meldung bedeutet | Das beobachtete Markup hat sich geändert | Ein dokumentiertes Feld hat sich geändert: Preis, Streichpreis, Bestand, Sterne, Anzahl, Verkäufer, BSR, Folgeangebote, Bewertungsbild |
| Parsing und Proxies | Bei Ihnen | Bei Pangolinfo, wie in der API-Übersicht beschrieben |
| Buy Box | Der Text, den Ihr Selektor noch trifft | `isFeatured` auf einer Follow-Seller-Zeile. Im Verkäuferalltag ist das die Buy Box |
| Die nächste ASIN | Ein weiterer Seitenadapter | Dieselbe `parserName` und derselbe Endpunkt |
| Worauf Sie verzweigen können | Timeout oder Hash-Änderung, einschließlich Blockseiten | `code`-Werte wie `9200`, `9204` und `9206` |
| Historie, Charts, Team-Export | Was Sie selbst bauen | AMZ Data Tracker für den gehosteten Ablauf. Dieses Repo speichert die Snapshots Ihrer Läufe |

## APIs und Felder {#api}

Basis-URL: `https://scrapeapi.pangolinfo.com`. Header: `Authorization: Bearer <token>` und `Content-Type: application/json`.

| Aufgabe | Request | Parser | Dokumentierte JSON-Credits |
| --- | --- | --- | --- |
| Produktdetail | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Folgeverkäufer | `POST /api/v1/scrape/follow-seller` | im Antwortbeispiel `parserType` `amzFollowSeller` | 1 |
| Bewertungen, optional | `POST /api/v1/scrape` | `amzReviewV2` | 5 in der Übersicht; die Review-Seite nennt außerdem 5 pro Seite, wenn `pageCount` gesetzt ist |
| Keyword, optional | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Best Sellers, optional | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

Produktdetail geht mit `format: "json"`. Sie übergeben `site` plus `content` (die ASIN) oder eine eigene `url`. `bizContext.zipcode` ist optional und muss zum Marktplatz passen. Die Referenz nennt Beispiele wie `10041` (US), `W1S 3AS` (UK), `80331` (Deutschland), `100-0004` (Japan), `28001` (Spanien) und `03001-000` (Brasilien). Das ist keine geschlossene Liste.

Follow Seller sendet `bizContext.asin` und entweder `site` oder eine Site-`url`. Dieser Runner sendet `site`, außer Sie setzen `follow_seller_url`. Eine `/dp/`-URL geht nicht an diesen Endpunkt.

Dokumentierte Site-Codes für Produktdetail, Follow Seller, Keyword und Best Sellers: `amz_us`, `amz_de`, `amz_uk`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`.

Felder aus dem Produktdetail, die der Runner speichert, wenn sie in der Antwort stehen: `asin`, `title`, `price`, `strikethroughPrice` (`key`, `value`, optional `tip`), `star`, `rating`, `brand`, `seller` (`name`, `id`, `link`, `hasLink`), `shipper`, `delivery.deliveryTime`, `delivery.fastestDelivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution` (`star`, `percentage`), `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems` (`link`, `text`). `bestSellersRankItems` steht im offiziellen Antwortbeispiel neben dem String `bestSellersRank`.

Follow-Seller-Zeilen: `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured`. Die Doku sagt, `isFeatured` kann fehlen, wenn die Zeile nicht das Featured Offer ist. Verkäufer nennen dieses Angebot die Buy Box. Der Feldname bleibt `isFeatured`.

Von Bewertungen speichert der Snapshot `reviewId`, `star`, `title`, `date` und `purchased`. Text, Autorenname und Avatar bleiben draußen.

`9204` und `9206` werden notiert und nicht wiederholt. Ein fehlgeschlagener Abschnitt wird nicht so verglichen, als wäre das Listing leer. `9200` und ein Verbindungsabbruch werden einmal wiederholt. `1004` (Token) und `2001` (Credits) sowie die weiteren Kontocodes im Client stoppen den Lauf.

```bash
curl -X POST "https://scrapeapi.pangolinfo.com/api/v1/scrape" \
  -H "Authorization: Bearer $PANGOLINFO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "site": "amz_de",
    "content": "B0EXAMPLE3",
    "parserName": "amzProductDetail",
    "format": "json",
    "bizContext": {"zipcode": "80331"}
  }'
```

`B0EXAMPLE3` ist eine Fixture-ID aus diesem Repo, keine live ASIN. Der Curl in der Produktdetail-Doku verwendet eine `/dp/`-URL; beide Formen sind dokumentiert. Keyword und Best Sellers: [Keyword-Suche](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search), [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers). Ein solcher Check deckt die eine Seite ab, die ein Request liefert. `nextPage` wird nicht abgelaufen.

## Aufbau {#architecture}

<p align="center">
  <img alt="Architektur der Referenzimplementierung. Eine JSON-Watchlist geht in einen Runner, der Beispielziele und einen fehlenden API-Schlüssel überspringt. Der Client sendet ein Bearer-Token an scrapeapi.pangolinfo.com. Parser: amzProductDetail, Follow-Seller-Endpunkt, amzReviewV2, amzKeyword, amzBestSellers. Snapshots liegen in SQLite und JSON. Ein Felddiff erzeugt einen Textbericht und einen Webhook." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Ablauf eines geplanten Laufs: Watchlist laden und Beispielziele überspringen, bei fehlendem API-Schlüssel mit Code 0 beenden, Produktdetail und Follow Seller laden, Reviews optional, Snapshot in SQLite und JSON speichern, Webhook nur bei einer Feldänderung. 9204 und 9206 werden nicht wiederholt, 9200 einmal, 1004 oder 2001 stoppt den Lauf." src="assets/flowchart.png" width="100%">
</p>

## Start {#run}

Python 3.11 oder neuer. Keine Drittpakete.

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` vergleicht die gekennzeichneten Fixtures und ruft die API nicht auf. Der Bericht ist Beispieldaten.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Token in .env. In watchlist.json echte ASINs eintragen und example auf false setzen.
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

Ist `PANGOLINFO_API_KEY` leer, endet `run` mit Code 0 und ruft die API nicht auf. Ziele mit `"example": true` werden genauso übersprungen, damit das mitgelieferte Beispiel keine Credits verbraucht. `--allow-examples` hebt das auf und kann bei einer erfundenen ASIN ein berechnetes `9204` erzeugen.

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/03-new-seller/before.json \
  --after examples/fixtures/cases/03-new-seller/after.json
```

Tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Optional: `pip install -e .` und danach `amazon-competitor-monitor demo`.

## Watchlist

Die Form steht in `config/watchlist.example.json`. Geheimnisse gehören nicht in die Datei. Der Loader lehnt `api_key` und `webhook_url` ab. Token über `PANGOLINFO_API_KEY`, Benachrichtigung über `WEBHOOK_URL`.

Jedes Ziel hat `id`, `asin` (10 Buchstaben oder Ziffern), `site`, optionale `zipcode`, optionalen `our_seller` (Abgleich mit `soldBy` und dem Verkäufernamen im Produktdetail) und Schalter für Produktdetail, Follow Seller, Reviews, Keyword und Best Sellers. Reviews sind standardmäßig aus. `page_count` liegt zwischen 1 und 10. `filter_by_star` nimmt die dokumentierten Werte, einschließlich `critical` und `one_star`. Keyword und Best Sellers brauchen `content` oder eine von Ihnen gesetzte `url`, sobald sie an sind.

Alarme:

- `negative_review_percentage_points` (Standard 5): Anstieg des 1-Sterne- oder 2-Sterne-Anteils in `ratingDistribution`.
- `new_critical_reviews` (Standard 2): so viele neue Review-IDs, deren `star`-Text als 2 oder darunter lesbar ist.

Der Webhook ist ein HTTP-POST mit JSON. Der Body enthält `text` (ein Slack-Incoming-Webhook kann das anzeigen), `changes`, `example` und `change_count`. Ohne Änderung wird nichts gesendet. E-Mail versendet dieses Repo nicht.

Snapshots liegen in `data/monitor.sqlite3` und `data/snapshots/`. `data/` ist in der gitignore.

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) führt die Tests aus.

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) läuft täglich um 06:00 UTC und lässt sich von Hand starten. Fehlt das Secret `PANGOLINFO_API_KEY` oder die Datei `config/watchlist.json`, endet der Job mit Code 0, ohne die API zu rufen. Die Beispieldatei im Git bleibt `example: true`. Die Action liest `config/watchlist.json`. Optionales Secret: `WEBHOOK_URL`.

## Fälle {#cases}

Jede Zahl unten ist eine **Beispiel-Fixture** in [`examples/fixtures`](examples/fixtures/cases). ASINs wie `B0EXAMPLE1` und die Verkäufernamen sind für die Diff-Tests erfunden. Das sind keine Live-Listings und keine Ergebnisse.

### Featured Offer an einen Folgeverkäufer verloren

<p align="center">
  <img alt="Vorher-nachher für ein Beispiel auf amz_us. Vorher ist Northline Home das Featured Offer bei 29,99 US-Dollar. Nachher ist Harbor Goods bei 24,99 US-Dollar featured, Northline Home bleibt zu 29,99 gelistet. Hinweis: Preis und Lieferung mit dem jetzt featured Angebot vergleichen. Fixture, kein Live-Listing." src="assets/case-featured-offer.png" width="100%">
</p>

**Was beobachtet wird.** Ihr Verkäufername, `seller` und `price` im Produktdetail, und die Follow-Seller-Zeilen, vor allem `isFeatured`, `soldBy` und `price`.

**API und Repos.** Produktdetail (`amzProductDetail`) und [Follow Seller](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI). Dazu [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) und [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**Was das Beispiel zeigt.** Auf `amz_us` wechselt die featured Zeile von Northline Home zu 29,99 USD auf Harbor Goods zu 24,99 USD. Northline Home bleibt zu 29,99 USD auf der Liste. Verkäufer und Preis im Produktdetail gehen mit dem Featured Offer mit.

**Was als Nächstes sinnvoll ist.** Preis, Lieferung und Versender mit der Zeile vergleichen, die jetzt `isFeatured` trägt, bevor Sie den Preis ändern. Buy Box und Featured Offer sind dasselbe Gespräch; das Feld zum Verzweigen heißt `isFeatured`.

### Ein Wettbewerber senkt den Preis

<p align="center">
  <img alt="Vorher-nachher auf amz_uk. Thames Lighting bleibt featured. Der Preis fällt von 34,99 Pfund auf 27,50 Pfund, und strikethroughPrice zeigt List Price 39,99 Pfund. Fixture." src="assets/case-price-drop.png" width="100%">
</p>

**Was beobachtet wird.** `price` und `strikethroughPrice` im Produktdetail, plus die Follow-Seller-Zeile desselben Verkäufers.

**API und Repos.** `amzProductDetail`. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api). [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp), wenn ein Agent denselben Parser über MCP aufrufen soll.

**Was das Beispiel zeigt.** Auf `amz_uk` bleibt Thames Lighting featured. Der Preis fällt von 34,99 £ auf 27,50 £. `strikethroughPrice` wechselt von leer zu `List Price £39.99`. `List Price` ist das englische Label in der Feldbeschreibung; die Doku nennt außerdem UVP und Statt.

**Was als Nächstes sinnvoll ist.** Aktuellen Preis und Streichpreis zusammen lesen, bevor Sie mitziehen. Ein erschienener Streichpreis ist nicht automatisch der Rabatt, den Sie ausloben sollten.

### Ein neuer Folgeverkäufer erscheint

<p align="center">
  <img alt="Vorher-nachher auf amz_de. Vorher nur Beispiel Handel zu 24,99 Euro, featured. Nachher zusätzlich Nordlicht Markt zu 21,99 Euro, Zustand New, nicht featured. Fixture." src="assets/case-new-seller.png" width="100%">
</p>

**Was beobachtet wird.** Die Identität der Folgeangebote (`soldBy`, `options`, `shipsFrom`) und der `price` jeder Zeile.

**API und Repos.** Follow-Seller-API. [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**Was das Beispiel zeigt.** Auf `amz_de` bleibt Beispiel Handel featured bei 24,99 €. Nordlicht Markt erscheint bei 21,99 €, Zustand New, und ist nicht featured.

**Was als Nächstes sinnvoll ist.** Preis, Zustand und Lieferung der neuen Zeile lesen, bevor Sie das als verlorene Buy Box behandeln. Ein günstigeres Angebot kann auf der ASIN liegen, ohne `isFeatured` zu tragen.

### Der Bestsellerrang wird schlechter

<p align="center">
  <img alt="Vorher-nachher auf amz_jp. bestSellersRankItems wandert von Platz 1.240 in Electronics auf Platz 4.890. Der Preis bleibt 2.480 Yen, der Verkäufer auch. Eine größere Zahl ist ein schlechterer Rang. Fixture." src="assets/case-bsr.png" width="100%">
</p>

**Was beobachtet wird.** `bestSellersRankItems[].text` (und `bestSellersRank`, wenn die Liste fehlt). Live-Text ist das, was der Parser für den Marktplatz liefert. Diese Fixture benutzt englische Beispielsätze.

**API und Repos.** `amzProductDetail`. Optional `amzBestSellers`, wenn Sie den Platz auf einer von Ihnen benannten Best-Sellers-Seite wollen. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api), [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp).

**Was das Beispiel zeigt.** Auf `amz_jp` wandert die Electronics-Zeile von #1.240 auf #4.890. Eine größere Zahl ist ein schlechterer Rang. Preis und Verkäufer bleiben in der Fixture gleich, die Meldung kommt also vom Rang.

**Was als Nächstes sinnvoll ist.** Die Kategorie im Rangtext prüfen, dann Preis und neue Bewertungen ansehen, bevor Sie Anzeigen ändern. Die PLZ beeinflusst den Liefertext und sollte über die Läufe gleich bleiben, die Sie vergleichen.

### Negative Bewertungen springen an

<p align="center">
  <img alt="Vorher-nachher auf amz_es. Sterne von 4,5 auf 4,2. Der 1-Sterne-Anteil in ratingDistribution von 4 Prozent auf 11 Prozent. Zwei Beispiel-Review-IDs REXAMPLE001 und REXAMPLE002 mit 1,0 und 2,0 Sternen. Fixture, keine echten Rezensionen." src="assets/case-reviews.png" width="100%">
</p>

**Was beobachtet wird.** `ratingDistribution`, `star` und `rating` im Produktdetail, und bei aktivierten Reviews neue `reviewId`s aus `amzReviewV2`.

**API und Repos.** Produktdetail für die Verteilung. [Review-API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`) für die Zeilen. [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) und [voc-insight](https://github.com/pangolinfo/voc-insight), wenn der nächste Schritt Voice of Customer ist und nicht ein weiterer Preisvergleich.

**Was das Beispiel zeigt.** Auf `amz_es` steigt der 1-Sterne-Anteil von 4 % auf 11 % (Standardalarm: Anstieg von mindestens 5 Punkten). Sterne von 4,5 auf 4,2. Anzahl von (320) auf (328). Zwei Fixture-Reviews, `REXAMPLE001` und `REXAMPLE002`, lesen sich als 1 und 2 Sterne. Die Titel sind Platzhalter.

**Was als Nächstes sinnvoll ist.** Diese 1- und 2-Sterne-Bewertungen lesen, bevor Listing oder öffentliche Antwort geändert werden. Der Sprung in der Verteilung ist auch sichtbar, wenn der Review-Call aus bleibt. Der Review-Call ergänzt IDs, Titel und Datum, zu den dokumentierten Review-Credits.

Dieselben fünf Checks laufen auf amazon.de mit `site` `amz_de` und einer PLZ wie `80331`. Die Feldnamen wechseln nicht mit dem Marktplatz.

## Beispielausgabe

<p align="center">
  <img alt="Terminal mit python -m amazon_competitor_monitor demo. Der Bericht ist als Fixture gekennzeichnet, nicht als Live-Ergebnis, und zeigt 14 Änderungen über fünf Beispiel-ASINs: Featured Offer auf amz_us, Preissenkung auf amz_uk, neuer Folgeverkäufer auf amz_de, schlechterer BSR auf amz_jp, 1-Sterne-Anstieg auf amz_es." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Fünf Karten aus demselben demo-Befehl, als Fixture gekennzeichnet. Featured-Offer-Wechsel, britische Preissenkung mit neuem Streichpreis, neuer deutscher Folgeverkäufer, schlechterer Electronics-Rang, Anstieg des 1-Sterne-Anteils plus zwei Review-IDs mit niedriger Sternezahl." src="assets/screenshot-report.png" width="100%">
</p>

Der Text liegt in [`examples/sample-report.md`](examples/sample-report.md).

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## Data Tracker {#tracker}

| | Dieses Repository | AMZ Data Tracker |
| --- | --- | --- |
| Was es ist | Offener Runner, den Sie ausführen | Gehostetes Produkt im Pangolinfo-Konto |
| Sie bekommen | Watchlist, geplanten Abruf, Snapshots, Felddiffs, Webhook | Watch-Objekte, Tracker-Aufgaben, Historie, Export |
| Charts und gemeinsamer Arbeitsbereich | Bei Bedarf auf den Snapshot-Dateien | Teil des Produkts. Der chinesische Guide beschreibt Excel- und JSON-Export sowie Historie auf der Tracker-Detailseite |
| Credits | `pointCost` der Scraper API | Die Tracker-FAQ nennt 1,5 Credits pro Seite |

Anleitungen, die beim Schreiben dieser Datei geantwortet haben:

- [Einstieg (Chinesisch)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [Watch-Objekte](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [Aufgaben](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [FAQ](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [Englische Pläne, gemeinsam für API und Tracker](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) und die [chinesische Skills-Seite](https://docs.pangolinfo.com/cn-help-center/skills)

## FAQ {#faq}

<details>
<summary>Was ist Amazon-Wettbewerbsüberwachung mit Pangolinfo?</summary>

<p>Geplantes Beobachten von Wettbewerber-ASINs über strukturierte Felder: Preis, Streichpreis, Bestand, Sterne, Bewertungsanzahl, Verkäufer, Bestsellerrang, Folgeangebote und Reviews. Pangolinfo liefert diese Felder als JSON. Dieses Repository speichert sie und sagt, was sich geändert hat.</p>
</details>

<details>
<summary>Warum nicht changedetection.io oder ein anderer Seitenwächter?</summary>

<p>Diese Werkzeuge beobachten eine Seite. Wettbewerbsfragen gehen auf Angebote und Felder. Ein Seitendiff mischt Layout, Anzeigen und PLZ-abhängige Liefertexte in den Preis und liefert keine Follow-Seller-Zeilen und kein <code>isFeatured</code>. Proxies und Selektoren bleiben bei Ihnen. Hier ist die Liste eine ASIN-Liste, und das Parsing bleibt bei der API.</p>
</details>

<details>
<summary>Soll ich eine Amazon-Produkt-URL in einen Seitenwächter legen?</summary>

<p>Nein. Lassen Sie Amazon-Produktseiten aus HTML-Wächtern heraus. Tragen Sie ASIN und <code>site</code> in diese Watchlist ein. Wenn Sie bereits eine Produkt-URL haben, akzeptiert die Produktdetail-API sie als <code>url</code> im Request. Dieses Programm lädt das HTML nicht selbst herunter.</p>
</details>

<details>
<summary>Worin liegt der Unterschied zum eigenen HTML-Scraping?</summary>

<p>Ein eigener Scraper besitzt Proxies, Blockaden, PLZ-Sitzungen und einen Parser, der bricht, wenn sich das Markup bewegt. Der offizielle Client sendet ein Bearer-Token an <code>https://scrapeapi.pangolinfo.com</code> und liest dokumentiertes JSON. Die Übersicht sagt, dass Proxies, Seitenzugriff, Postleitzahl und Parsing auf dieser Seite liegen.</p>
</details>

<details>
<summary>Welche Endpunkte ruft dieses Repo auf?</summary>

<p><code>POST /api/v1/scrape</code> mit <code>amzProductDetail</code>, optional <code>amzReviewV2</code>, <code>amzKeyword</code> und <code>amzBestSellers</code>. Follow Seller nutzt <code>POST /api/v1/scrape/follow-seller</code>. Die Referenzseiten stehen im Abschnitt zu den Endpunkten.</p>
</details>

<details>
<summary>Wie trägt das mehr als eine Handvoll ASINs?</summary>

<p>Jede weitere ASIN ist derselbe Request, kein neuer Selektor. Credits summieren sich zu den dokumentierten Sätzen, <code>pointCost</code> ist der Abgleich. Dieser Runner ist synchron und der Reihe nach, passend für eine tägliche Action. Die asynchrone API ist der dokumentierte Weg für Callbacks und höhere Nebenläufigkeit. AMZ Data Tracker ist der gehostete Ort für eine große gemeinsame Liste.</p>
</details>

<details>
<summary>Was unterscheidet dieses GitHub-Repo von AMZ Data Tracker?</summary>

<p>Das Repo ist der offene Referenz-Runner. Tracker ist das Produkt für Watch-Objekte, geplante Aufgaben, Historie und Export. Das Repo, wenn Sie die API und die Diff-Logik sehen oder einen eigenen Job fahren wollen. Tracker, wenn das Team den Arbeitsbereich braucht.</p>
</details>

<details>
<summary>Wie starte ich lokal?</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> braucht keinen Schlüssel. Für einen Live-Lauf <code>.env.example</code> und <code>config/watchlist.example.json</code> kopieren, Token setzen, ASINs ersetzen und <code>example</code> auf false setzen.</p>
</details>

<details>
<summary>Was passiert in GitHub Actions ohne API-Schlüssel?</summary>

<p>Der Monitor-Workflow schreibt, dass das Secret fehlt, und endet mit Code 0. Er ruft die API nicht auf. Der Test-Workflow braucht keinen Schlüssel.</p>
</details>

<details>
<summary>Woran sehe ich, dass die Buy Box gewechselt hat?</summary>

<p>An <code>isFeatured</code> auf den Follow-Seller-Zeilen und am <code>seller</code> im Produktdetail. <code>our_seller</code> auf Ihren Verkäufernamen setzen, wenn die Meldung als Verlust des Featured Offer formuliert sein soll. Ein separates Buy-Box-Feld gibt es in der dokumentierten Antwort nicht.</p>
</details>

<details>
<summary>Kann ich amazon.de und andere Marktplätze beobachten?</summary>

<p>Ja, mit den dokumentierten <code>site</code>-Codes: <code>amz_de</code>, <code>amz_us</code>, <code>amz_uk</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code>, <code>amz_br</code>. Eine passende PLZ hält den Liefertext über Läufe vergleichbar. amazon.de ist die Sprache der Verkäufer. Das Request-Feld heißt <code>site</code>, außer Sie übergeben eine eigene <code>url</code>.</p>
</details>

<details>
<summary>Wo sind Verlaufscharts und Excel-Export?</summary>

<p>Im AMZ Data Tracker. Dieser Runner behält SQLite- und JSON-Snapshots der Jobs, die Sie ausführen. Er zeichnet keine Charts und liefert keinen Tabellenexport.</p>
</details>

## Verwandte Projekte

| Projekt | Was es ist |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Offizielle Beispiele und der offene Keyword-Seiten-Parser neben der gehosteten API |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Beispiele zur Follow-Seller-API |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | MCP-Server für Amazon-Bewertungen |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | MCP-Brücke zu den Amazon-Werkzeugen von Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Voice-of-Customer-Skill auf der Review-Erfassung |
| [pangolinfo.com](https://www.pangolinfo.com) | Produktseite |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | API-Referenz |
| [Index für Agenten](https://docs.pangolinfo.com/llms.txt) | Verzeichnis der offiziellen Doku |

## Lizenz

[MIT](LICENSE). Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

Fixtures und Screenshots in diesem Repository entstehen aus diesen Fixtures. Das sind keine Live-Marktdaten.
