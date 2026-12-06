<!--
monitoreo de competidores Amazon, seguimiento de precios, Buy Box, vendedores, ranking de más vendidos, reseñas negativas, API estructurada frente a vigilar HTML, Pangolinfo, lista de ASIN, amazon.es, amazon.com.mx
-->

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <b>Español</b> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">Monitor de competidores en Amazon</h1>

<p align="center">Sigue ASINs por precio, oferta destacada, otros vendedores, ranking y reseñas, con la API estructurada oficial de Pangolinfo.</p>

<p align="center">
  <a href="#why">Por qué no un vigilante de páginas</a> ·
  <a href="#scope">Qué es este repo</a> ·
  <a href="#compare">Comparación</a> ·
  <a href="#api">APIs y campos</a> ·
  <a href="#architecture">Arquitectura</a> ·
  <a href="#run">Cómo ejecutarlo</a> ·
  <a href="#cases">Casos</a> ·
  <a href="#tracker">Data Tracker</a> ·
  <a href="#faq">Preguntas</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="Estado de las pruebas en GitHub Actions" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Quien busca cómo vigilar competidores en Amazon suele hacer las mismas preguntas. ¿El rival bajó el precio? ¿Se fue la Buy Box? ¿Apareció otro vendedor en el mismo ASIN? ¿Empeoró el ranking? ¿Subieron de golpe las reseñas de 1 y 2 estrellas?

Un detector genérico de cambios en sitios, como [changedetection.io](https://github.com/dgtlmoon/changedetection.io), mira HTML. La URL, el proxy y el selector los pones tú, y la alerta significa que la página cambió. Puede haber cambiado un carrusel, un bloque de recomendados o el texto de entrega de otro código postal. [Pangolinfo](https://www.pangolinfo.com) devuelve, para un ASIN, precio, precio tachado, stock, estrellas, vendedor, BSR, ofertas de otros vendedores y reseñas en JSON. Este repositorio guarda esos campos y los compara.

<p align="center">
  <img alt="Diagrama del monitoreo de competidores en Amazon. Una lista de ASINs y códigos de sitio se envía a scrapeapi.pangolinfo.com. La API estructurada devuelve JSON con precio, estrellas, vendedor, ranking y ofertas de otros vendedores. Esos campos se guardan, se comparan y salen por un webhook. El pie dice que no se descarga el HTML de Amazon." src="assets/hero.png" width="100%">
</p>

## Por qué no un vigilante de páginas {#why}

Meter la URL de un producto de Amazon en un vigilante de páginas sale rápido el primer día y caro de mantener después.

La ficha no es un registro estable. El texto de entrega depende del código postal. Cupones y recomendados se mueven sin que se mueva la oferta que te importa. Cuando Amazon cambia el marcado, el selector lo reparas tú. Los otros vendedores son filas: condición, precio, entrega, quién envía, quién vende y si esa fila es la oferta destacada. Un diff de toda la página no te entrega esas filas.

La [visión general de la API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) describe el otro camino: envías un ASIN, una palabra clave o una URL de producto y recibes JSON estructurado. La misma página dice que Pangolinfo se encarga de proxies, acceso a la página, código postal y parseo. Tu petición sigue siendo `amzProductDetail`, o el endpoint de follow seller, cuando el HTML se mueve.

Ahí está la diferencia en las tres cosas que pregunta un vendedor:

- **Eficiencia.** Cada revisión es una llamada JSON documentada. El detalle de producto y follow seller figuran a 1 crédito cada uno en JSON. No descargas la ficha entera para sacar el precio de un selector CSS. Otro competidor es otro ASIN con la misma forma de petición.
- **Fiabilidad.** La respuesta trae `code`, `message` y `pointCost`. `9204` significa que el ASIN no está en ese marketplace y no hay que reintentarlo a ciegas. `9206` significa redirección; este programa no sigue solo el ASIN de destino. `9200` es un timeout. Un aviso de «la página cambió» no distingue esos casos, y una página de bloqueo parece un cambio de contenido.
- **Escala.** Detalle, follow seller, keyword y Best Sellers documentan los mismos 13 códigos de sitio, entre ellos `amz_es`, `amz_mx`, `amz_us`, `amz_de`, `amz_uk`, `amz_jp` y `amz_br`. La [API asíncrona](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) es la vía documentada con callback para mucha concurrencia; el índice de la documentación la describe para cargas de más de 100 peticiones simultáneas por cuenta. Este repositorio hace las llamadas síncronas, el tamaño de una lista programada.

En amazon.es el código es `amz_es` y un código postal de ejemplo en la documentación es `28001`. En amazon.com.mx el código es `amz_mx` y un ejemplo es `01000`.

<p align="center">
  <img alt="Comparación entre un vigilante genérico de HTML y el monitoreo de ASIN con la API estructurada de Pangolinfo. A la izquierda, una URL de producto, cambios de marcado, selectores por página y proxies propios. A la derecha, un ASIN y un código de sitio, y la comparación de precio, stock, vendedor, BSR y filas de otros vendedores con isFeatured. No hay puntuación de velocidad ni porcentaje de disponibilidad." src="assets/comparison.png" width="100%">
</p>

## Qué es este repo {#scope}

Es la implementación de referencia abierta: lista de seguimiento, API oficial, snapshots en SQLite y JSON, diffs por campo, un webhook y una GitHub Action. Licencia MIT. Corre en tu máquina o en Actions.

No es un SaaS alojado y no sustituye a [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide). Las listas compartidas, el historial de tareas, las gráficas y la exportación viven ahí. La documentación de facturación en inglés describe los planes como compartidos por la Scraper API y AMZ Data Tracker. Al escribir este archivo no había una guía inicial de Tracker en inglés; las guías en chino de abajo son las que respondían.

Hace falta un token de Pangolinfo. La consola es [tool.pangolinfo.com](https://tool.pangolinfo.com/). El mismo token de larga duración sale de `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. Las [reglas de facturación](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) documentan un plan Free de 60 créditos. El JSON de detalle y follow seller están a 1 crédito cada uno, así que un par correcto son 2 créditos antes de reseñas, keyword o Best Sellers opcionales. Cuadra eso con `pointCost` en la respuesta. Los precios de los planes se quedan en la página de facturación.

## Comparación {#compare}

| | Vigilante de HTML | Este monitor |
| --- | --- | --- |
| Qué configuras | Una URL y, a menudo, un selector CSS o un paso de navegador | Un ASIN, un `site` documentado y un código postal opcional |
| Qué significa la alerta | Cambió el HTML vigilado | Cambió un campo documentado: precio, precio tachado, stock, estrellas, número de valoraciones, vendedor, BSR, otras ofertas, mezcla de reseñas |
| Parseo y proxies | Los mantienes tú | Los mantiene Pangolinfo, según la visión general de la API |
| Buy Box | El texto que tu selector todavía acierta | `isFeatured` en una fila de follow seller. En el día a día del vendedor, eso es la Buy Box |
| El siguiente ASIN | Otro adaptador de página | El mismo `parserName` y el mismo endpoint |
| Con qué puedes ramificar un fallo | Un timeout o un cambio de hash, incluida una página de bloqueo | Valores de `code` como `9200`, `9204` y `9206` |
| Historial, gráficas, exportación de equipo | Lo que construyas | AMZ Data Tracker para el flujo alojado. Este repo guarda los snapshots de las ejecuciones que lanzas |

## APIs y campos {#api}

URL base: `https://scrapeapi.pangolinfo.com`. Cabeceras: `Authorization: Bearer <token>` y `Content-Type: application/json`.

| Tarea | Petición | Parser | Créditos JSON documentados |
| --- | --- | --- | --- |
| Detalle de producto | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Otros vendedores | `POST /api/v1/scrape/follow-seller` | en el ejemplo de respuesta, `parserType` `amzFollowSeller` | 1 |
| Reseñas, opcional | `POST /api/v1/scrape` | `amzReviewV2` | 5 en la visión general; la página de reseñas también dice 5 por página cuando se usa `pageCount` |
| Keyword, opcional | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Best Sellers, opcional | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

El detalle usa `format: "json"`. Pasa `site` más `content` (el ASIN), o una `url` tuya. `bizContext.zipcode` es opcional y tiene que coincidir con el marketplace. La referencia lista ejemplos como `10041` (EE. UU.), `W1S 3AS` (Reino Unido), `80331` (Alemania), `100-0004` (Japón), `28001` (España) y `03001-000` (Brasil). No es una lista cerrada.

Follow seller envía `bizContext.asin` y `site` o una `url` del sitio. Este programa manda `site` salvo que definas `follow_seller_url`. No manda una URL `/dp/` a ese endpoint.

Códigos de sitio documentados para detalle, follow seller, keyword y Best Sellers: `amz_us`, `amz_de`, `amz_uk`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`.

Campos del detalle que se guardan si vienen en la respuesta: `asin`, `title`, `price`, `strikethroughPrice` (`key`, `value`, `tip` opcional), `star`, `rating`, `brand`, `seller` (`name`, `id`, `link`, `hasLink`), `shipper`, `delivery.deliveryTime`, `delivery.fastestDelivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution` (`star`, `percentage`), `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems` (`link`, `text`). `bestSellersRankItems` aparece en el ejemplo oficial de respuesta, junto al texto `bestSellersRank`.

Filas de follow seller: `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured`. La documentación dice que `isFeatured` puede omitirse si la fila no es la oferta destacada. El nombre del campo en este repo sigue siendo `isFeatured`.

De las reseñas el snapshot guarda `reviewId`, `star`, `title`, `date` y `purchased`. El texto, el nombre del autor y el avatar se quedan fuera a propósito.

`9204` y `9206` se anotan y no se reintentan. Una sección fallida no se compara como si el listing se hubiera vaciado. `9200` y una conexión caída se reintentan una vez. `1004` (token) y `2001` (créditos) paran la ejecución.

```bash
curl -X POST "https://scrapeapi.pangolinfo.com/api/v1/scrape" \
  -H "Authorization: Bearer $PANGOLINFO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "site": "amz_es",
    "content": "B0EXAMPLE5",
    "parserName": "amzProductDetail",
    "format": "json",
    "bizContext": {"zipcode": "28001"}
  }'
```

`B0EXAMPLE5` es un identificador de las fixtures de este repo, no un ASIN a la venta. El curl de la guía de detalle también usa una URL `/dp/`; las dos formas están documentadas. Keyword y Best Sellers: [búsqueda por keyword](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search), [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers). Esas comprobaciones cubren la única página que devuelve una petición. No se recorre `nextPage`.

## Arquitectura {#architecture}

<p align="center">
  <img alt="Arquitectura de la implementación de referencia. Una watchlist JSON entra en un runner que omite objetivos de ejemplo y la falta de clave de API. El cliente envía un token Bearer a scrapeapi.pangolinfo.com. Los parsers son amzProductDetail, el endpoint de follow seller, amzReviewV2, amzKeyword y amzBestSellers. Los snapshots van a SQLite y a JSON. El diff genera un informe de texto y un webhook." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Flujo de una pasada programada: cargar la watchlist y saltar los objetivos de ejemplo, salir con código 0 si falta la clave, pedir detalle y follow seller con reseñas opcionales, guardar SQLite y JSON, y enviar el webhook solo si cambió un campo. 9204 y 9206 no se reintentan, 9200 se reintenta una vez, y 1004 o 2001 detienen la ejecución." src="assets/flowchart.png" width="100%">
</p>

## Cómo ejecutarlo {#run}

Python 3.11 o posterior. Sin paquetes de terceros.

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` compara las fixtures etiquetadas y no llama a la API. El informe es datos de ejemplo.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Pon el token en .env. En watchlist.json, ASINs reales y example en false.
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

Si `PANGOLINFO_API_KEY` está vacío, `run` termina con código 0 y no llama a la API. Los objetivos con `"example": true` se saltan igual, para que el ejemplo del repo no gaste créditos. `--allow-examples` lo permite y puede producir un `9204` facturado sobre un ASIN inventado.

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/05-negative-reviews/before.json \
  --after examples/fixtures/cases/05-negative-reviews/after.json
```

Pruebas:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

También vale `pip install -e .` y después `amazon-competitor-monitor demo`.

## Lista de seguimiento

La forma está en `config/watchlist.example.json`. Los secretos no van en ese archivo. El cargador rechaza `api_key` y `webhook_url`. El token va en `PANGOLINFO_API_KEY` y el aviso en `WEBHOOK_URL`.

Cada objetivo tiene `id`, `asin` (10 letras o dígitos), `site`, `zipcode` opcional, `our_seller` opcional (se compara con `soldBy` y con el nombre del vendedor en el detalle) y interruptores de detalle, follow seller, reseñas, keyword y Best Sellers. Las reseñas vienen apagadas. `page_count` va de 1 a 10. `filter_by_star` acepta los valores documentados, incluidos `critical` y `one_star`. Keyword y Best Sellers, si se activan, necesitan `content` o una `url` que tú pongas.

Alertas:

- `negative_review_percentage_points` (5 por defecto): subida del tramo de 1 o 2 estrellas en `ratingDistribution`.
- `new_critical_reviews` (2 por defecto): esa cantidad de `reviewId` nuevos cuyo texto `star` se lee como 2 o menos.

El webhook es un POST HTTP con JSON. El cuerpo lleva `text` (un incoming webhook de Slack puede mostrarlo), `changes`, `example` y `change_count`. Si no hay cambios, no se envía nada. Este repo no manda correo.

Los snapshots quedan en `data/monitor.sqlite3` y `data/snapshots/`. `data/` está en el gitignore.

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) ejecuta las pruebas.

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) corre cada día a las 06:00 UTC y también a mano. Si falta el secreto `PANGOLINFO_API_KEY`, o falta `config/watchlist.json`, sale con código 0 sin llamar a la API. El ejemplo del repositorio se queda en `example: true`. La Action lee `config/watchlist.json`. Secreto opcional: `WEBHOOK_URL`.

## Casos {#cases}

Todas las cifras de abajo son una **fixture de ejemplo** en [`examples/fixtures`](examples/fixtures/cases). Los ASIN como `B0EXAMPLE1` y los nombres de vendedor están inventados para las pruebas del diff. No son listings en vivo ni resultados de negocio.

### La oferta destacada pasa a otro vendedor

<p align="center">
  <img alt="Antes y después de un ejemplo en amz_us. Antes, Northline Home es la oferta destacada a 29,99 dólares. Después, Harbor Goods lo es a 24,99 dólares y Northline Home sigue listado a 29,99. La nota dice comparar precio y entrega con la oferta que ahora está destacada. Datos de fixture, no un listing en vivo." src="assets/case-featured-offer.png" width="100%">
</p>

**Qué se vigila.** Tu nombre de vendedor, `seller` y `price` del detalle, y las filas de follow seller, sobre todo `isFeatured`, `soldBy` y `price`.

**API y repos.** Detalle (`amzProductDetail`) y [Follow Seller](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI). Relacionados: [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) y [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**Qué muestra el ejemplo.** En `amz_us`, la fila destacada pasa de Northline Home a 29,99 USD a Harbor Goods a 24,99 USD. Northline Home sigue en la lista a 29,99 USD. El vendedor y el precio del detalle se mueven con la oferta destacada.

**Qué puede hacer un vendedor después.** Comparar precio, entrega y quién envía con la fila que ahora tiene `isFeatured`, antes de tocar el precio. La Buy Box y la oferta destacada son la misma conversación; el campo con el que se puede ramificar se llama `isFeatured`.

### Un competidor baja el precio

<p align="center">
  <img alt="Antes y después en amz_uk. Thames Lighting sigue siendo el vendedor destacado. El precio baja de 34,99 libras a 27,50 y aparece un List Price de 39,99 libras en strikethroughPrice. Fixture." src="assets/case-price-drop.png" width="100%">
</p>

**Qué se vigila.** `price` y `strikethroughPrice` en el detalle, y la fila de follow seller del mismo vendedor.

**API y repos.** `amzProductDetail`. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api). [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) si un agente debe llamar al mismo parser por MCP.

**Qué muestra el ejemplo.** En `amz_uk`, Thames Lighting sigue destacado. El precio baja de 34,99 £ a 27,50 £. `strikethroughPrice` pasa de vacío a `List Price £39.99`. `List Price` es la etiqueta en inglés de la descripción del campo; la documentación también nombra UVP y Statt.

**Qué puede hacer un vendedor después.** Leer el precio actual y el tachado juntos antes de igualar la bajada. Que aparezca un precio de lista no es, por sí solo, el descuento que conviene anunciar.

### Aparece otro vendedor

<p align="center">
  <img alt="Antes y después en amz_de. Antes solo Beispiel Handel a 24,99 euros y destacado. Después aparece Nordlicht Markt a 21,99 euros, condición New, sin ser la oferta destacada. Fixture." src="assets/case-new-seller.png" width="100%">
</p>

**Qué se vigila.** La identidad de las ofertas (`soldBy`, `options`, `shipsFrom`) y el `price` de cada fila.

**API y repos.** API de follow seller. [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**Qué muestra el ejemplo.** En `amz_de`, Beispiel Handel sigue destacado a 24,99 €. Nordlicht Markt aparece a 21,99 €, condición New, y no está destacado.

**Qué puede hacer un vendedor después.** Leer precio, condición y entrega de esa fila antes de tratarlo como una Buy Box perdida. Una oferta más barata puede estar en el ASIN sin llevar `isFeatured`.

### El ranking empeora

<p align="center">
  <img alt="Antes y después en amz_jp. bestSellersRankItems pasa del puesto 1.240 en Electronics al 4.890. El precio sigue en 2.480 yenes y el vendedor no cambia. Un número más alto es un puesto peor. Fixture." src="assets/case-bsr.png" width="100%">
</p>

**Qué se vigila.** `bestSellersRankItems[].text` (y `bestSellersRank` si no hay lista). El texto en vivo es el que devuelve el parser de ese marketplace. Esta fixture usa frases de ejemplo en inglés.

**API y repos.** `amzProductDetail`. `amzBestSellers` opcional si también quieres el puesto en una página de más vendidos que tú nombres. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api), [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp).

**Qué muestra el ejemplo.** En `amz_jp`, la línea de Electronics pasa de #1,240 a #4,890. Un número mayor es un puesto peor. En la fixture el precio y el vendedor no cambian, así que la alerta es el ranking.

**Qué puede hacer un vendedor después.** Confirmar la categoría del texto y mirar precio y reseñas recientes antes de mover anuncios. El código postal cambia el texto de entrega y conviene dejarlo fijo entre las ejecuciones que comparas.

### Suben las reseñas negativas

<p align="center">
  <img alt="Antes y después en amz_es. Las estrellas pasan de 4,5 a 4,2. La cuota de 1 estrella en ratingDistribution pasa del 4 por ciento al 11 por ciento. Aparecen dos ids de ejemplo, REXAMPLE001 y REXAMPLE002, con 1,0 y 2,0 estrellas. Fixture, no reseñas reales." src="assets/case-reviews.png" width="100%">
</p>

**Qué se vigila.** `ratingDistribution`, `star` y `rating` en el detalle y, si las reseñas están activas, los `reviewId` nuevos de `amzReviewV2`.

**API y repos.** El detalle para la distribución. La [API de reseñas](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`) para las filas. [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) y [voc-insight](https://github.com/pangolinfo/voc-insight) cuando el siguiente paso es voz del cliente y no otro diff de precio.

**Qué muestra el ejemplo.** En `amz_es`, la cuota de 1 estrella sube del 4 % al 11 % (la alerta por defecto es una subida de 5 puntos o más). Las estrellas pasan de 4,5 a 4,2. El recuento, de (320) a (328). Dos reseñas de fixture, `REXAMPLE001` y `REXAMPLE002`, se leen como 1 y 2 estrellas. Los títulos son de relleno.

**Qué puede hacer un vendedor después.** Leer esas reseñas de 1 y 2 estrellas antes de reescribir la ficha o contestar en público. El salto de la distribución se ve aunque la llamada de reseñas esté apagada. Esa llamada añade ids, títulos y fechas, al coste de créditos documentado para reseñas.

Las mismas cinco comprobaciones valen en amazon.com.mx con `site` `amz_mx` y un código como `01000`. Los nombres de campo no cambian con el marketplace.

## Salida de ejemplo

<p align="center">
  <img alt="Captura de terminal del comando python -m amazon_competitor_monitor demo. El informe se marca como fixture, no como resultado en vivo de Amazon, y lista 14 cambios en cinco ASINs de ejemplo: oferta destacada en amz_us, bajada de precio en amz_uk, vendedor nuevo en amz_de, peor BSR en amz_jp y subida de reseñas de 1 estrella en amz_es." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Tarjetas generadas con el mismo comando demo, marcadas como fixture. Cinco ASINs de ejemplo: cambio de oferta destacada, bajada de precio en el Reino Unido con precio de lista nuevo, vendedor nuevo en Alemania, peor puesto en Electronics y subida de la cuota de 1 estrella con dos ids de reseña baja." src="assets/screenshot-report.png" width="100%">
</p>

El texto está en [`examples/sample-report.md`](examples/sample-report.md).

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## Data Tracker {#tracker}

| | Este repositorio | AMZ Data Tracker |
| --- | --- | --- |
| Qué es | El runner abierto que ejecutas tú | El producto alojado en la cuenta de Pangolinfo |
| Qué obtienes | Lista, descarga programada, snapshots, diffs por campo, webhook | Objetos de seguimiento, tareas, historial, exportación |
| Gráficas y espacio de equipo | Las construyes sobre los snapshots si las necesitas | Parte del producto. La guía en chino describe exportación a Excel y JSON, e historial en el detalle de la tarea |
| Créditos | `pointCost` de la Scraper API | La FAQ de Tracker documenta 1,5 créditos por página |

Guías que respondían al escribir este archivo:

- [Guía inicial (chino)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [Objetos de seguimiento](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [Tareas](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [Preguntas](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [Planes en inglés, compartidos por la API y Tracker](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) y la [página de skills en chino](https://docs.pangolinfo.com/cn-help-center/skills)

## Preguntas {#faq}

<details>
<summary>¿Qué es el monitoreo de competidores de Amazon con Pangolinfo?</summary>

<p>Es el seguimiento programado de ASINs de la competencia por campos estructurados: precio, precio tachado, stock, estrellas, número de valoraciones, vendedor, ranking, ofertas de otros vendedores y reseñas. Pangolinfo devuelve esos campos en JSON. Este repositorio los guarda y dice qué cambió.</p>
</details>

<details>
<summary>¿Por qué no usar changedetection.io u otro detector de cambios de página?</summary>

<p>Esas herramientas miran una página. Las preguntas de competencia van de ofertas y campos. Un diff de página mezcla maquetación, anuncios y el texto de entrega de un código postal con el precio, y no entrega filas de otros vendedores ni <code>isFeatured</code>. Los proxies y los selectores siguen siendo tuyos. Aquí la lista son ASINs y el parseo se queda en la API.</p>
</details>

<details>
<summary>¿Pego la URL del producto de Amazon en un vigilante de páginas?</summary>

<p>No. Deja las fichas de Amazon fuera de los vigilantes de HTML. Pon el ASIN y el <code>site</code> en esta lista. Si ya tienes la URL del producto, la API de detalle la acepta como <code>url</code> de la petición. Este programa no descarga ese HTML por su cuenta.</p>
</details>

<details>
<summary>¿En qué se diferencia de scrapear yo el HTML de Amazon?</summary>

<p>Un scraper propio carga con proxies, bloqueos, sesiones de código postal y un parser que se rompe cuando cambia el marcado. El cliente oficial manda un token Bearer a <code>https://scrapeapi.pangolinfo.com</code> y lee el JSON documentado. La visión general dice que proxies, acceso, código postal y parseo se resuelven de ese lado.</p>
</details>

<details>
<summary>¿Qué endpoints llama este repo?</summary>

<p><code>POST /api/v1/scrape</code> con <code>amzProductDetail</code> y, si quieres, <code>amzReviewV2</code>, <code>amzKeyword</code> y <code>amzBestSellers</code>. Los otros vendedores usan <code>POST /api/v1/scrape/follow-seller</code>. Las páginas de referencia están en la sección de endpoints.</p>
</details>

<details>
<summary>¿Cómo aguanta más que un puñado de ASINs?</summary>

<p>Cada ASIN extra es la misma petición, no un selector nuevo. Los créditos se suman a las tarifas documentadas y <code>pointCost</code> es la cifra para cuadrar. Este runner es síncrono y secuencial, el tamaño de una Action diaria. La API asíncrona es la vía documentada cuando hacen falta callbacks y más concurrencia. AMZ Data Tracker es el sitio alojado para una lista grande y compartida.</p>
</details>

<details>
<summary>¿Qué diferencia hay entre este GitHub y AMZ Data Tracker?</summary>

<p>El repo es el runner de referencia abierto. Tracker es el producto de objetos de seguimiento, tareas programadas, historial y exportación. El repo sirve para ver la API y la lógica del diff, o para correr tu propio job. Tracker, cuando el equipo necesita el espacio de trabajo.</p>
</details>

<details>
<summary>¿Cómo lo ejecuto en local?</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> no necesita clave. Para una ejecución real, copia <code>.env.example</code> y <code>config/watchlist.example.json</code>, pon el token, cambia los ASINs y pon <code>example</code> en false.</p>
</details>

<details>
<summary>¿Qué pasa en GitHub Actions si no añadí la clave?</summary>

<p>El workflow de monitor escribe que falta el secreto y sale con código 0. No llama a la API. El workflow de pruebas no necesita clave.</p>
</details>

<details>
<summary>¿Cómo sé que se movió la Buy Box?</summary>

<p>Mira <code>isFeatured</code> en las filas de follow seller y el <code>seller</code> del detalle. Pon <code>our_seller</code> con tu nombre de vendedor si quieres la alerta redactada como pérdida de la oferta destacada. En la respuesta documentada no hay un campo aparte llamado buy box.</p>
</details>

<details>
<summary>¿Puedo vigilar amazon.es, amazon.com.mx y otros marketplaces?</summary>

<p>Sí, con los <code>site</code> documentados: <code>amz_es</code>, <code>amz_mx</code>, <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_sa</code>, <code>amz_ae</code>, <code>amz_br</code>. Un código postal acorde al marketplace mantiene estable el texto de entrega. amazon.es y amazon.com.mx son cómo habla el vendedor. El campo de la petición es <code>site</code>, salvo que pases tu propia <code>url</code>.</p>
</details>

<details>
<summary>¿Dónde están las gráficas históricas y la exportación a Excel?</summary>

<p>En AMZ Data Tracker. Este runner conserva snapshots SQLite y JSON de los jobs que ejecutas. No dibuja gráficas ni trae un exportador de hojas de cálculo.</p>
</details>

## Proyectos relacionados

| Proyecto | Qué es |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Ejemplos oficiales y el parser abierto de páginas de keyword junto a la API alojada |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Ejemplos de la API de otros vendedores |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Servidor MCP para investigación de reseñas de Amazon |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Puente MCP hacia las herramientas de Amazon de Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Skill de voz del cliente sobre la recogida de reseñas |
| [pangolinfo.com](https://www.pangolinfo.com) | Sitio del producto |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | Referencia de la API |
| [Índice para agentes](https://docs.pangolinfo.com/llms.txt) | Índice de la documentación oficial |

## Licencia

[MIT](LICENSE). Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

Las fixtures y las capturas de este repositorio salen de esas fixtures. No son resultados en vivo del marketplace.
