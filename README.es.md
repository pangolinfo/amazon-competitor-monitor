<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <b>Español</b> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<h1 align="center">Monitor de competidores en Amazon</h1>

<p align="center">Tracker de código abierto en Python y GitHub Actions para precios, Buy Box, hijackers, BSR y reseñas negativas de Amazon, con la API de ASIN estructurada de Pangolinfo.</p>

<p align="center">
  <a href="#quick-start">Inicio rápido</a> ·
  <a href="#why-structured-asin-apis-beat-html-watchers">Por qué la API</a> ·
  <a href="#what-it-detects">Qué detecta</a> ·
  <a href="#alerts--channels">Alertas</a> ·
  <a href="#api-endpoints--architecture">API y arquitectura</a> ·
  <a href="#self-hosted-repo-vs-amz-data-tracker">Tracker</a> ·
  <a href="#faq">Preguntas</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="Estado de las pruebas en GitHub Actions" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

A la mayoría de los vendedores de Amazon les bastan cinco respuestas claras. ¿Un competidor bajó el precio? ¿Perdiste la Buy Box (featured offer)? ¿Entró un hijacker nuevo (follow seller) en tu listing? ¿Empeoró el Best Sellers Rank (BSR)? ¿Subieron de golpe las reseñas de 1 y 2 estrellas?

Apuntar un vigilante de HTML genérico, como [changedetection.io](https://github.com/dgtlmoon/changedetection.io), a la URL de un producto de Amazon aguanta poco. Los proxies, los selectores y el anti-bot se quedan en tus manos, y el siguiente cambio de maquetación los tumba igual. La alerta solo dice que la página cambió: un carrusel, o el texto de entrega de otro código postal.

Este repositorio va por la vía estructurada. Consulta en horario la [Scraper API de Pangolinfo](https://www.pangolinfo.com/), guarda snapshots en SQLite y JSON, compara los campos que importan y manda alertas a Slack/webhooks, correo, Feishu/Lark, WeCom o Apprise. Sin HTML de Amazon, sin paquetes de terceros en la ruta por defecto, licencia MIT.

<p align="center">
  <img alt="Diagrama de una comprobación de competidores en Amazon. Una lista con ASIN, código de sitio, código postal y nombre del vendedor se envía a Pangolinfo en scrapeapi.pangolinfo.com. La API estructurada devuelve JSON de precio, estrellas, vendedor, BSR, ofertas de follow seller y reseñas. El monitor lo compara con el snapshot anterior, escribe un resumen corto, envía una alerta por los canales activos y añade un siguiente paso. Si no hay cambio, no envía nada. Las etiquetas son de ejemplo. No descarga HTML de Amazon." src="assets/hero.png" width="100%">
</p>

---

## Inicio rápido {#quick-start}

Hace falta **Python 3.11+**. La ruta por defecto no instala paquetes de terceros (Apprise es opcional).

### 1. Ejecuta la demo sin red

Mira el diff y el texto de la alerta con las fixtures locales. No llama a la API y no envía avisos:

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

### 2. Haz una pasada real

El token sale de [tool.pangolinfo.com](https://tool.pangolinfo.com/) o de `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. El [plan Free](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) incluye 60 créditos. Contrasta cada cobro con `pointCost` en la respuesta.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Añade PANGOLINFO_API_KEY a .env
# Edita config/watchlist.json con ASIN reales y pon "example" en false
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

> **Valores prudentes:** Si `PANGOLINFO_API_KEY` está vacío, `run` sale con código `0` y no llama a la API. Los objetivos con `"example": true` se saltan, así que el ejemplo del repo no gasta créditos (para forzarlo, `--allow-examples`). El primer snapshot correcto es la línea de base y no alerta.

### 3. Compara snapshots o corre las pruebas

```bash
# Compara dos snapshots locales
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json

# Pruebas unitarias
PYTHONPATH=src python -m unittest discover -s tests -v
```

Instalación editable, si la quieres: `pip install -e .` (Apprise: `pip install -e '.[apprise]'`).

### 4. Programa la pasada con GitHub Actions

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) corre cada día a las `06:00 UTC` y también se puede lanzar a mano. Añade `PANGOLINFO_API_KEY` y los secretos de notificación en la configuración del repositorio. El job lee `config/watchlist.json`. Esa ruta está en `.gitignore`, y el ejemplo que sí está en git se queda en `"example": true`: no es el archivo que carga la Action. Si faltan la clave o `config/watchlist.json`, el workflow sale con `0` y no llama a la API. Apprise solo se instala en el job cuando `APPRISE_URLS` tiene valor.

Secretos opcionales de Actions: `WEBHOOK_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`, `SMTP_STARTTLS`, `SMTP_SSL`, `FEISHU_WEBHOOK_URL`, `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`, `WECOM_WEBHOOK_URL`, `WECOM_MENTIONED`, `APPRISE_URLS`, `NOTIFY_PLUGINS`.

---

## Por qué una API de ASIN estructurada le gana a vigilar HTML {#why-structured-asin-apis-beat-html-watchers}

La ficha de un producto en Amazon es un escaparate que se mueve, no una ficha fija. El plazo de entrega cambia con el código postal y los carruseles no paran. Las ofertas de follow seller son filas (`condition`, `price`, `shipsFrom`, `soldBy`, `isFeatured`). Un diff de todo el HTML no las separa con claridad.

Con la [Amazon Scraper API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) de Pangolinfo, los proxies, el anti-bot, el código postal y el parseo del diseño se quedan del lado de la API. Tú envías un ASIN y un código de marketplace, y recibes JSON con la misma forma.

<p align="center">
  <img alt="Comparación entre un vigilante genérico de HTML y este monitor de ASIN." src="assets/comparison.png" width="100%">
</p>

| | Vigilante HTML genérico (p. ej. changedetection.io) | Este monitor |
| --- | --- | --- |
| **Qué configuras** | URL del producto y selectores CSS frágiles o pasos de navegador | ASIN, código `site` (p. ej. `amz_us`), código postal opcional |
| **Qué dice la alerta** | Cambió el marcado (a menudo anuncios, banners o el diseño) | Se movió un campo: precio, precio tachado, stock, Buy Box, hijacker / follow seller, BSR, reseñas |
| **Proxies y parseo** | Los mantienes tú; se rompen cuando Amazon cambia el HTML | Los resuelve la API de Pangolinfo |
| **Buy Box** | El texto que tu selector todavía acierte | `isFeatured` en una fila de follow seller. No hay un campo Buy Box aparte |
| **Fallos en los que puedes ramificar** | Un timeout, o un hash que puede incluir una página de bloqueo | `9200` timeout, `9204` no encontrado, `9206` redirección |
| **Otro ASIN** | Otro adaptador de página y más trabajo de proxy | La misma forma de petición JSON en 13 marketplaces de Amazon |
| **Después del cambio** | Un diff en bruto o un hash | Un resumen corto, los campos que se movieron y un siguiente paso |

---

## Qué detecta: precio, Buy Box, hijacker, BSR y reseñas negativas {#what-it-detects}

Las figuras y los ejemplos salen de las fixtures locales en [`examples/fixtures/cases`](examples/fixtures/cases) (ASIN como `B0EXAMPLE1`), no de listings en vivo. El siguiente paso es una pista para clasificar el caso, no una política oficial de Amazon.

### 1. Buy Box (featured offer) perdida ante un hijacker

<p align="center">
  <img alt="Antes y después: en amz_us, Northline Home pierde la oferta destacada a $29.99 y Harbor Goods la toma a $24.99." src="assets/case-featured-offer.png" width="100%">
</p>

- **Qué se mira:** `seller`, `price` y las filas de follow seller (`isFeatured`, `soldBy`, `price`) de `amzProductDetail` y de la [Follow Seller API](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI).
- **Qué pasó:** En `amz_us`, Harbor Goods se queda con `isFeatured` a `$24.99` y Northline Home sigue listado a `$29.99`.
- **Siguiente paso:** Compara precio, velocidad de envío y métricas de vendedor con la fila nueva antes de igualar o aguantar. Pon `our_seller` si quieres que la alerta diga que perdiste la Buy Box.

### 2. Bajada de precio y precio tachado

<p align="center">
  <img alt="Antes y después: en amz_uk, Thames Lighting baja de £34.99 a £27.50 y aparece List Price £39.99." src="assets/case-price-drop.png" width="100%">
</p>

- **Qué se mira:** `price` y `strikethroughPrice` (`List Price`, `UVP`, `Statt`) de `amzProductDetail`.
- **Qué pasó:** En `amz_uk`, Thames Lighting sigue destacada, el precio cae de `£34.99` a `£27.50` y aparece `List Price £39.99`.
- **Siguiente paso:** Mira si la bajada es la oferta destacada o una sola fila de follow seller, y lee `strikethroughPrice` antes de tratarla como un recorte que se queda.

### 3. Aparece un hijacker / follow seller nuevo

<p align="center">
  <img alt="Antes y después: Nordlicht Markt aparece en amz_de a 21,99€, estado New, sin ser la oferta destacada." src="assets/case-new-seller.png" width="100%">
</p>

- **Qué se mira:** Identidades de follow seller (`soldBy`, `options`, `shipsFrom`) y el precio de cada fila.
- **Qué pasó:** En `amz_de`, Nordlicht Markt entra a `21,99€` (New) y queda por debajo de Beispiel Handel (`24,99€`) sin llevarse `isFeatured`.
- **Siguiente paso:** Lee estado, envío y preparación del pedido antes de reaccionar. Una oferta más barata no siempre gana la Buy Box.

### 4. El BSR empeora

<p align="center">
  <img alt="Antes y después: el BSR de Electronics en amz_jp pasa de #1,240 a #4,890." src="assets/case-bsr.png" width="100%">
</p>

- **Qué se mira:** `bestSellersRankItems[].text`, y `bestSellersRank` si esa lista no viene.
- **Qué pasó:** En `amz_jp`, Electronics pasa de `#1,240` a `#4,890` (un número más alto es un rango peor). Precio y vendedor no se mueven.
- **Siguiente paso:** Confirma la categoría y mira las reseñas recientes antes de tocar anuncios. Deja el mismo `zipcode` entre pasadas para que el texto de entrega se pueda comparar.

### 5. Suben las reseñas negativas

<p align="center">
  <img alt="Antes y después: en amz_es la cuota de 1 estrella pasa del 4% al 11%, con dos IDs nuevos de reseñas bajas." src="assets/case-reviews.png" width="100%">
</p>

- **Qué se mira:** `ratingDistribution`, `star`, `rating` y, si las reseñas están activas, `reviewId` nuevos de la [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`).
- **Qué pasó:** En `amz_es`, la cuota de 1 estrella salta de `4%` a `11%` (umbral por defecto: `+5` puntos), las estrellas pasan de `4.5` a `4.2` y aparecen dos reseñas bajas.
- **Siguiente paso:** Lee las reseñas nuevas de 1 y 2 estrellas antes de editar el listing o responder en público. El salto de la distribución se ve aunque `amzReviewV2` esté apagado. Al encenderlo se añaden ids, títulos y fechas.

### Ejemplo de CLI y del informe

<p align="center">
  <img alt="Salida de terminal de python -m amazon_competitor_monitor demo." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Tarjetas de resumen generadas por el mismo comando demo." src="assets/screenshot-report.png" width="100%">
</p>

El texto completo está en [`examples/sample-report.md`](examples/sample-report.md). Para regenerarlo: `PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md`.

---

## Configuración de la lista {#watchlist-configuration}

El esquema está en `config/watchlist.example.json`. Los secretos no van en la lista. El cargador rechaza claves de API, tokens, URLs de webhook y contraseñas en ese JSON, incluidos los valores de Feishu, WeCom y Apprise. Déjalos en `.env` o en los secretos de GitHub Actions.

Cada objetivo tiene `id`, `asin` (10 letras o dígitos), `site`, un `zipcode` opcional y un `our_seller` opcional (se compara con `soldBy` y con el `seller` del detalle de producto). Hay interruptores para detalle de producto, follow seller, reseñas, palabra clave y Best Sellers. Las reseñas vienen apagadas (`page_count` de 1 a 10, `filter_by_star` como `critical` o `one_star`). Palabra clave y Best Sellers siguen apagados hasta que los actives, y entonces cada uno necesita `content` o una `url`.

Los umbrales van junto a los objetivos: `negative_review_percentage_points` (por defecto `5`) y `new_critical_reviews` (por defecto `2`).

Los snapshots van a `data/monitor.sqlite3` y `data/snapshots/` (los dos están en gitignore).

---

## Alertas y canales {#alerts--channels}

Si no hay cambio, no se envía nada. Puedes activar un canal o varios a la vez. Si no existe `config/notify.json`, un canal se enciende cuando están sus variables de entorno. Copia `config/notify.example.json` a `config/notify.json` si quieres una lista explícita. En ese archivo, `enabled: false` se queda apagado aunque la variable de entorno exista. El archivo nombra variables como `url_env` y `password_env`. El cargador rechaza una URL o una contraseña en claro.

El texto de la alerta va en inglés, el mismo que el informe de la CLI.

| Canal | Variables de entorno | Qué se envía |
| --- | --- | --- |
| **Webhook / Slack** | `WEBHOOK_URL` | JSON con `text` en lenguaje claro (Slack lo puede mostrar), una lista plana `changes` y `alerts` agrupadas (`watched`, `fields`, `summary`, `suggestions`). |
| **Correo (SMTP)** | `SMTP_HOST`, `SMTP_FROM`, `SMTP_TO` (y normalmente `SMTP_USERNAME` y `SMTP_PASSWORD`) | La misma alerta en lenguaje claro. El puerto por defecto es `587` con STARTTLS. Para TLS implícito, a menudo en el `465`, pon `SMTP_SSL=true` y `SMTP_STARTTLS=false`. Si SMTP está a medias, la ejecución se detiene antes de cualquier llamada a la API. |
| **Feishu / Lark** | `FEISHU_WEBHOOK_URL` (opcionales `FEISHU_WEBHOOK_SECRET` y `FEISHU_KEYWORD`) | Texto del bot personalizado. En `notify.json`, `lark` es un alias de `feishu`. Este repo corta el cuerpo en 15.000 bytes. Es un tope de seguridad de este repositorio, no un límite oficial de Feishu. El texto completo sigue en stdout y en el JSON del webhook. |
| **WeCom (企业微信)** | `WECOM_WEBHOOK_URL` (opcional `WECOM_MENTIONED`, userids o `@all`) | Texto del bot de grupo, dentro del límite de 2048 bytes. En `notify.json`, `wechat_work` es un alias de `wecom`. |
| **Apprise** | `APPRISE_URLS` | Puente opcional para Discord, Telegram, Teams, PagerDuty y otras URLs que Apprise ya entiende. Instálalo con `pip install -e '.[apprise]'`. |

WeChat personal no es un canal aquí. No hay una API oficial de WeChat personal a la que llamar. Usa un bot de grupo de WeCom, un puente de webhook que ya tengas en marcha, o Apprise.

Si un canal falla, los demás se intentan igual y el proceso sale con un código distinto de cero. El snapshot ya está guardado, así que ese mismo cambio no se vuelve a detectar en la pasada siguiente.

### Un canal propio

No hace falta tocar el diff. Deja un módulo en `PYTHONPATH` y nómbralo en `NOTIFY_PLUGINS` (separado por comas):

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

## Endpoints de la API y arquitectura {#api-endpoints--architecture}

<p align="center">
  <img alt="Diagrama de arquitectura del monitor de referencia." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Diagrama de una pasada programada." src="assets/flowchart.png" width="100%">
</p>

**URL base:** `https://scrapeapi.pangolinfo.com` · **Cabecera:** `Authorization: Bearer <token>`

| Tarea | Endpoint | Parser | Créditos JSON documentados |
| --- | --- | --- | --- |
| Detalle de producto | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Follow sellers | `POST /api/v1/scrape/follow-seller` | `parserType` `amzFollowSeller` en la respuesta | 1 |
| Reseñas *(opcional)* | `POST /api/v1/scrape` | `amzReviewV2` | 5 en la visión general; 5 por página si `pageCount` está definido |
| Palabra clave *(opcional)* | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Best Sellers *(opcional)* | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

La petición de follow seller no envía `parserName`. Envía `bizContext.asin` más `site`, o `follow_seller_url` si aportas una URL del sitio. No envía una URL de producto `/dp/` a ese endpoint. El detalle de producto envía `parserName` `amzProductDetail` con `format: "json"`, usando `site` y el ASIN en `content`, o una `url` que tú pases.

Contrasta cada cargo con `pointCost` en la respuesta. Los precios de los planes están en la [página de facturación](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans).

**Marketplaces (13):** `amz_us`, `amz_uk`, `amz_de`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`. Códigos postales de ejemplo en la documentación, no una lista cerrada: `10041` (EE. UU.), `W1S 3AS` (Reino Unido), `80331` (DE), `100-0004` (JP), `28001` (ES), `03001-000` (BR).

**Errores:** `9204` (el ASIN no está en ese marketplace) y `9206` (redirección) se registran y no se reintentan. Una sección fallida no se compara como si el listing se hubiera vaciado. `9200` (timeout) y una conexión caída se reintentan una vez. `1004` (token no válido) y `2001` (sin créditos), junto con los otros códigos de cuenta que el cliente ya trata como fatales, detienen la pasada.

**Campos que se guardan:** El detalle de producto conserva `asin`, `title`, `price`, `strikethroughPrice`, `star`, `rating`, `brand`, `seller`, `shipper`, `delivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution`, `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems`. Las filas de follow seller conservan `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured` (`isFeatured` puede omitirse si la fila no es la destacada). Las reseñas conservan `reviewId`, `star`, `title`, `date`, `purchased`. El cuerpo y el autor de la reseña se dejan fuera a propósito.

Este programa hace llamadas síncronas, adecuadas para una lista en horario. Para más de 100 peticiones concurrentes, Pangolinfo documenta una [API asíncrona](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI). Palabra clave y Best Sellers cubren la única página que devuelve una llamada. No recorren `nextPage`. Mira [búsqueda por palabra clave](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search) y [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers).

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

`B0EXAMPLE1` es un id de fixture de este repo, no un ASIN en venta.

---

## Repo autoalojado y AMZ Data Tracker {#self-hosted-repo-vs-amz-data-tracker}

Este repositorio es un programa de código abierto que operas tú. Si el equipo quiere un espacio alojado, con historial, gráficos, listas compartidas y exportación a Excel o JSON, ese producto es **AMZ Data Tracker**. Comparte los planes de facturación con la Scraper API.

| | Este repositorio | AMZ Data Tracker |
| --- | --- | --- |
| **Dónde corre** | Tu máquina o GitHub Actions | Alojado en Pangolinfo |
| **Qué obtienes** | Lista, consulta programada, diffs en SQLite/JSON, alertas a tus canales | Objetos vigilados, tareas programadas, historial, exportación de equipo |
| **Gráficos y Excel** | Los construyes sobre los snapshots si los necesitas | Vienen en el producto |
| **Créditos** | `pointCost` de la Scraper API (detalle y follow seller están documentados a 1 crédito cada uno) | 1,5 créditos por página, según la FAQ de Tracker |

**Tracker y skills:** [Guía inicial (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) · [Lista (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement) · [Tareas (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement) · [FAQ (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq) · [Planes compartidos (EN)](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) · [Daily Competitor Radar (EN)](https://docs.pangolinfo.com/en-help-center/skills) · [Skills (ZH)](https://docs.pangolinfo.com/cn-help-center/skills)

---

## Preguntas frecuentes {#faq}

<details>
<summary>¿Por qué no usar changedetection.io u otro vigilante de HTML para el precio en Amazon?</summary>
<p>Esas herramientas comparan el marcado de la página, así que anuncios, carruseles y textos de entrega según el código postal caen en la misma alerta que el precio. Tampoco te dan las filas de follow seller ni <code>isFeatured</code>, y los proxies y los selectores siguen siendo tuyos. Este monitor envía un ASIN y un código <code>site</code> a Pangolinfo y lee JSON.</p>
</details>

<details>
<summary>¿Cómo vigilo cambios de Buy Box e hijackers en el listing?</summary>
<p>Activa follow seller en <code>config/watchlist.json</code> y pon en <code>our_seller</code> el nombre de tu tienda. El monitor mira <code>isFeatured</code> junto al <code>seller</code> del detalle de producto. Avisa cuando otro vendedor se queda la oferta destacada, o cuando aparece un hijacker nuevo (follow seller) en el ASIN.</p>
</details>

<details>
<summary>¿Qué marketplaces de Amazon admite?</summary>
<p>Los 13 códigos documentados para estas llamadas: <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code> y <code>amz_br</code>. Pasa un <code>zipcode</code> del marketplace si quieres un texto de entrega estable.</p>
</details>

<details>
<summary>¿Cuántos créditos de API cuesta cada comprobación programada?</summary>
<p>El detalle de producto y follow seller están documentados a 1 crédito de JSON cada uno, así que un par correcto son 2 créditos por ASIN antes de las llamadas opcionales. Las reseñas son 5 en la visión general de la API, y 5 por página cuando <code>pageCount</code> está definido. Palabra clave y Best Sellers son 1 cada uno. Contrasta el cargo con <code>pointCost</code> en la respuesta. El plan Free está documentado en 60 créditos.</p>
</details>

<details>
<summary>¿Puede avisar por Slack, Feishu, WeCom o WeChat personal?</summary>
<p>Slack va por <code>WEBHOOK_URL</code>. Correo, Feishu/Lark, un bot de grupo de WeCom y Apprise (Discord, Telegram, Teams y otros) son los otros caminos integrados. WeChat personal no tiene aquí una API oficial. Usa un bot de grupo de WeCom, un puente de webhook que ya tengas, o Apprise.</p>
</details>

<details>
<summary>¿Este repositorio de GitHub o AMZ Data Tracker?</summary>
<p>Este repo si quieres un job de Python con tu propio horario, snapshots en disco y alertas en tu correo o en tu chat. AMZ Data Tracker si el equipo quiere el espacio alojado, el historial, los gráficos y la exportación a Excel o JSON.</p>
</details>

---

## Proyectos relacionados {#related-projects}

| Proyecto | Qué es |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Ejemplos oficiales de la Scraper API y el parser abierto de páginas de palabra clave |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Ejemplos de la API de follow seller |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Servidor MCP para investigar reseñas de Amazon |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Puente MCP hacia las herramientas de Amazon de Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Skill de voz del cliente sobre la recolección de reseñas |
| [pangolinfo.com](https://www.pangolinfo.com) · [Documentación de la API](https://docs.pangolinfo.com) · [llms.txt](https://docs.pangolinfo.com/llms.txt) | Sitio oficial, referencia de la API e índice de la documentación para agentes |

## Licencia {#license}

[MIT](LICENSE) © 2026 PANGOLIN INFO TECH PTE. LTD.
