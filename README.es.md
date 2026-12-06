<!--
monitoreo de competidores en Amazon, seguimiento de precios, Buy Box, oferta destacada, otros vendedores, follow seller, ranking de más vendidos, BSR, reseñas negativas, precio tachado, datos estructurados por ASIN frente a vigilar el HTML, alerta de bajada de precio, Pangolinfo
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

<p align="center">Comprobaciones periódicas de un ASIN con la API de Pangolinfo. Si se mueve el precio, la oferta, el ranking o las reseñas, recibes un resumen corto y una idea de qué mirar después.</p>

<p align="center">
  <a href="#why">Por qué no vigilar la página</a> ·
  <a href="#scope">Qué es este repo</a> ·
  <a href="#compare">Comparación</a> ·
  <a href="#api">APIs</a> ·
  <a href="#architecture">Arquitectura</a> ·
  <a href="#run">Cómo ejecutarlo</a> ·
  <a href="#alerts">Alertas</a> ·
  <a href="#cases">Casos</a> ·
  <a href="#tracker">Data Tracker</a> ·
  <a href="#faq">Preguntas</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="Estado de las pruebas en GitHub Actions" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Quien busca monitoreo de competidores en Amazon suele querer unas respuestas concretas. Si alguien bajó el precio. Si perdiste la oferta destacada, la fila que la gente llama Buy Box. Si apareció otro vendedor en el ASIN. Si el ranking de más vendidos empeoró. Si saltaron las reseñas de 1 y 2 estrellas.

Apuntar un vigilante genérico de páginas a la URL de un producto de Amazon encaja mal. Una herramienta como [changedetection.io](https://github.com/dgtlmoon/changedetection.io) mira HTML. El proxy, el selector y los bloqueos los llevas tú, y aun así se puede caer cuando cambie el diseño. La alerta solo dice que la página cambió. Puede ser un carrusel, una fila de recomendaciones o el texto de envío de otro código postal.

Este repositorio va por otro lado. Usa la API de [Pangolinfo](https://www.pangolinfo.com/) para pedir, por ASIN, precio, precio tachado, stock, estrellas, vendedor, ranking de más vendidos, ofertas de otros vendedores y reseñas. Cada cierto tiempo trae esos campos de los objetivos que configuraste, los guarda y los compara con la instantánea anterior. Si un campo cambia, escribe un resumen corto, manda una alerta por los canales que tengas activos y añade una sugerencia de qué mirar después. No descarga el HTML de Amazon. Lo ejecutas tú. No es un producto alojado y no sustituye al [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide).

<p align="center">
  <img alt="Esquema de una comprobación de competidores en Amazon. Una lista con un ASIN de ejemplo, código de sitio, código postal y nombre de vendedor se envía a scrapeapi.pangolinfo.com. La API estructurada devuelve JSON de precio, estrellas, vendedor, ranking, ofertas de otros vendedores y reseñas. El monitor lo compara con la instantánea anterior, escribe un resumen corto, manda una alerta por los canales activos y añade un paso siguiente. Si no hay cambio, no envía nada. El pie dice que no se descarga el HTML de Amazon." src="assets/hero.png" width="100%">
</p>

## Por qué no vigilar la página {#why}

Meter la URL de un producto de Amazon en un vigilante de páginas parece rápido. Mantenerlo fiel es lo que se alarga.

La página de producto es un escaparate renderizado, no un registro estable. El texto de entrega depende del código postal. Cupones, carruseles y recomendaciones cambian aunque la oferta que te importa no se haya movido. Cuando Amazon reordena el marcado, el selector lo arreglas tú, y puede que no aguante. Los otros vendedores son filas: estado, precio, entrega, quién envía, quién vende y si esa fila es la oferta destacada. Un diff de toda la página no te entrega esas filas.

La [visión general de la API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) describe la otra forma. Envías un ASIN, una palabra clave o una URL de producto y recibes JSON estructurado. La misma página dice que Pangolinfo se ocupa de los proxies, el acceso a la página, el código postal y el análisis. Tú eliges el ASIN y lees el resultado. Si el HTML se mueve, la petición sigue siendo `amzProductDetail`, y los otros vendedores siguen en el endpoint de follow seller.

En las tres cosas que preguntan los vendedores, la diferencia está ahí:

- **Trabajo.** Cada comprobación es una llamada JSON documentada. El detalle de producto y follow seller figuran a 1 crédito cada uno en JSON. No descargas el documento entero del producto para volver a sacar el precio de un selector CSS. Otro competidor es otro ASIN con la misma forma de petición.
- **Qué falla.** Las respuestas traen `code`, `message` y `pointCost`. `9204` significa que el ASIN no está en ese marketplace: reintentarlo a ciegas no sirve. `9206` significa que el ASIN redirigió. Este programa no sigue el destino por su cuenta. `9200` es un tiempo de espera y se reintenta una vez. Una alerta verde de «la página cambió» no distingue esos casos, y una página de bloqueo puede parecer un cambio de contenido.
- **Hasta dónde llega.** Las referencias de detalle, follow seller, palabra clave y más vendidos documentan los mismos 13 códigos de marketplace, de `amz_us` y `amz_uk` a `amz_jp`, `amz_de`, `amz_es` y `amz_br`. La [API asíncrona](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) es la vía documentada de callback para mucha concurrencia. El índice de la documentación la describe para cargas de más de 100 peticiones simultáneas por cuenta. Este repositorio hace las llamadas síncronas, el tamaño adecuado para una lista programada. No es esa flota alojada.

<p align="center">
  <img alt="Comparación entre un vigilante genérico de HTML y este monitor por ASIN. La columna HTML apunta a la URL de un producto y reacciona al marcado, los banners y el diseño. Los selectores y los proxies los mantienes tú. La columna de la API apunta a un ASIN más un código de sitio y compara precio, stock, vendedor, ranking y filas de otros vendedores, incluido isFeatured. Tras un cambio, el HTML te da un hash si conectaste una alerta. Este monitor te da un resumen, los campos que se movieron y un paso siguiente. No hay nota de velocidad ni porcentaje de disponibilidad." src="assets/comparison.png" width="100%">
</p>

## Qué es este repo {#scope}

Es la implementación de referencia abierta: lista de seguimiento, API oficial, instantáneas en SQLite y JSON, diffs por campo, alertas en los canales que configures y una GitHub Action. Licencia MIT. Corre en tu máquina o en Actions.

No es un producto alojado y no sustituye al AMZ Data Tracker. Las listas compartidas, el historial de tareas, los gráficos y la exportación a Excel o JSON viven en ese producto. La documentación de facturación en inglés describe los planes como compartidos por la Scraper API y el AMZ Data Tracker. Cuando se escribió este README no había una guía de inicio en inglés para Tracker. Abajo están las guías en chino que sí se abrieron.

Hace falta un token de Pangolinfo. La consola es [tool.pangolinfo.com](https://tool.pangolinfo.com/). El token también sale de `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. La guía de autenticación lo describe como una credencial Bearer de larga duración. Las [reglas de facturación](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) documentan un plan Free de 60 créditos. El JSON de detalle y follow seller están documentados a 1 crédito por petición, así que un par con éxito son 2 créditos antes de reseñas, palabra clave o más vendidos opcionales. Contrástalo con `pointCost` en la respuesta. Los precios de los planes se quedan en la página de facturación para que este README no los deje congelados.

## Comparación {#compare}

| | Vigilante de páginas HTML | Este monitor |
| --- | --- | --- |
| Qué configuras | Una URL y, a menudo, un selector CSS o un paso de navegador | Un ASIN, un código `site` documentado y un código postal opcional |
| Qué significa la alerta | Cambió el marcado vigilado | Cambió un campo documentado: precio, precio tachado, stock, estrellas, número de valoraciones, vendedor, ranking, ofertas de otros vendedores, mezcla de reseñas |
| Análisis y proxies | Los mantienes tú, y el selector aún se puede romper | Los de Pangolinfo, como dice la visión general. Tú eliges los objetivos y lees la alerta |
| Buy Box | El texto que tu selector todavía acierte | `isFeatured` en una fila de follow seller. Los vendedores suelen llamar a esa fila Buy Box |
| El siguiente ASIN | Otro adaptador de página | El mismo `parserName` y el mismo endpoint |
| El fallo que puedes distinguir | Un tiempo de espera o un cambio de hash, incluidas páginas de bloqueo | Valores `code` como `9200`, `9204` y `9206` |
| Después de un cambio | La notificación que hayas acoplado | Un resumen, los campos que se movieron y un paso siguiente, en los canales que activaste |
| Historial, gráficos, exportación de equipo | Lo que construyas | AMZ Data Tracker para el flujo alojado. Este repo guarda las instantáneas de las ejecuciones que lanzas |

## APIs y campos {#api}

URL base: `https://scrapeapi.pangolinfo.com`. Cabecera: `Authorization: Bearer <token>` y `Content-Type: application/json`.

| Tarea | Petición | Parser | Créditos JSON documentados |
| --- | --- | --- | --- |
| Detalle de producto | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Otros vendedores | `POST /api/v1/scrape/follow-seller` | `parserType` de ejemplo en la respuesta: `amzFollowSeller` | 1 |
| Reseñas, apagadas por defecto | `POST /api/v1/scrape` | `amzReviewV2` | 5 en la visión general; la página de reseñas también dice 5 por página si hay `pageCount` |
| Palabra clave, apagada por defecto | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Más vendidos, apagado por defecto | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

El detalle se llama con `format: "json"`. Pasa `site` más `content` (el ASIN), o pasa tu propia `url`. `bizContext.zipcode` es opcional y tiene que coincidir con el marketplace. La referencia lista códigos de ejemplo como `10041` (EE. UU.), `W1S 3AS` (Reino Unido), `80331` (Alemania), `100-0004` (Japón), `28001` (España) y `03001-000` (Brasil). Son ejemplos de la documentación, no una lista cerrada.

Follow seller envía `bizContext.asin` y `site` o una `url` del sitio. Este programa usa `site` salvo que pongas `follow_seller_url`. No manda una URL `/dp/` a ese endpoint.

Códigos de marketplace documentados para detalle, follow seller, palabra clave y más vendidos: `amz_us`, `amz_de`, `amz_uk`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`.

Campos del detalle que este programa guarda, cuando la respuesta los trae: `asin`, `title`, `price`, `strikethroughPrice` (`key`, `value`, `tip` opcional), `star`, `rating`, `brand`, `seller` (`name`, `id`, `link`, `hasLink`), `shipper`, `delivery.deliveryTime`, `delivery.fastestDelivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution` (`star`, `percentage`), `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems` (`link`, `text`). `bestSellersRankItems` está en el ejemplo oficial de respuesta, junto a la cadena `bestSellersRank`.

Filas de follow seller: `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured`. La documentación dice que `isFeatured` puede omitirse cuando la fila no es la oferta destacada. Los vendedores llaman a esa oferta Buy Box. El nombre del campo en este repo sigue siendo `isFeatured`.

De las reseñas se guardan `reviewId`, `star`, `title`, `date` y `purchased`. El texto, el nombre del autor y el avatar se dejan fuera a propósito.

`9204` y `9206` se anotan y no se reintentan. Una sección fallida no se compara como si el listing se hubiera vaciado. `9200` y una conexión caída se reintentan una vez. `1004` (token) y `2001` (créditos), junto con los otros códigos de cuenta del cliente, paran la ejecución.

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

`B0EXAMPLE1` es un identificador de fixture de este repo, no un ASIN en venta. El curl de la guía de detalle usa una URL con forma de `/dp/`. Las dos formas están documentadas. Palabra clave y más vendidos: [búsqueda por palabra clave](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search), [más vendidos](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers). Una comprobación de palabra clave o de más vendidos aquí cubre la única página que devuelve una llamada. No recorre `nextPage`.

## Arquitectura {#architecture}

<p align="center">
  <img alt="Arquitectura de la implementación de referencia. Una lista JSON entra en un runner que omite objetivos de ejemplo y la falta de clave de API. El cliente envía un token Bearer a scrapeapi.pangolinfo.com. Los parsers son amzProductDetail, el endpoint de follow seller, amzReviewV2, amzKeyword y amzBestSellers. Las instantáneas van a SQLite y a JSON. El diff genera un informe de texto y alertas por webhook, correo, Feishu o WeCom, con resumen y paso siguiente." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Flujo de una pasada programada. Cargar la lista y saltar los objetivos de ejemplo. Si falta la clave, salir con código 0 y sin petición. Pedir detalle y follow seller, con reseñas opcionales. Guardar SQLite y JSON. Si cambió un campo, enviar resumen y paso siguiente por los canales activos. 9204 y 9206 no se reintentan, 9200 se reintenta una vez, y 1004 o 2001 detienen la ejecución." src="assets/flowchart.png" width="100%">
</p>

## Cómo ejecutarlo {#run}

Python 3.11 o posterior. En la ruta por defecto no hay paquetes de terceros. Apprise solo se importa si activas ese canal.

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` compara los fixtures etiquetados e imprime el mismo tipo de resumen y de paso siguiente que llevaría una alerta. No llama a la API y no envía correo, chat ni webhooks.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Pon el token en .env. En watchlist.json, ASINs reales y example en false.
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

Si `PANGOLINFO_API_KEY` está vacío, `run` sale con código 0 y no llama a la API. Los objetivos con `"example": true` se saltan igual, así que el ejemplo incluido no gasta créditos por accidente. `--allow-examples` lo anula y puede producir un `9204` facturado sobre un ASIN falso.

Para comparar dos instantáneas que ya tienes:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json
```

Pruebas:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Instalación opcional: `pip install -e .` y luego `amazon-competitor-monitor demo`. Apprise solo si quieres ese canal: `pip install -e '.[apprise]'`.

## Lista de seguimiento

La forma está en `config/watchlist.example.json`. Los secretos no van en ese archivo. El cargador rechaza `api_key`, `webhook_url`, contraseñas SMTP y las URL de los bots de chat. Van en el entorno. Mira `.env.example`.

Cada objetivo tiene `id`, `asin` (10 letras o dígitos), `site`, `zipcode` opcional, `our_seller` opcional (se compara con `soldBy` y con el nombre del vendedor en el detalle) e interruptores de detalle, follow seller, reseñas, palabra clave y más vendidos. Las reseñas van apagadas por defecto. `page_count` va de 1 a 10. `filter_by_star` acepta los valores documentados, incluidos `critical` y `one_star`. Palabra clave y más vendidos necesitan `content` o una `url` que tú pases cuando están activos.

Hay dos umbrales junto a los objetivos:

- `negative_review_percentage_points` (por defecto 5): subida del tramo de 1 o 2 estrellas en `ratingDistribution`.
- `new_critical_reviews` (por defecto 2): esa cantidad de ids de reseña nuevos cuyo texto `star` se lee como 2 o menos.

Las instantáneas quedan en `data/monitor.sqlite3` y `data/snapshots/`. `data/` está en gitignore. La primera instantánea correcta es la base. No hay con qué comparar, así que no hay alerta.

## Alertas {#alerts}

Un cambio es un campo documentado que se mueve entre dos instantáneas correctas. La alerta dice qué ASIN se vigilaba, qué campos cambiaron, un resumen corto y una sugerencia de qué mirar después.

La sugerencia sirve para decidir qué mirar después: la oferta destacada que perdiste, una bajada de precio de un competidor, un vendedor nuevo, un ranking peor, un salto de reseñas bajas, un cambio en el texto de stock y los otros tipos que el diff ya emite. Es una primera mirada. No es un juicio de política de Amazon y no promete que igualar el precio o contestar una reseña vaya a funcionar.

Si no hay cambio, no se envía nada. `demo` no envía nunca. Las pruebas usan transportes falsos y fixtures etiquetados. La GitHub Action no envía salvo que añadas secretos, y sigue saliendo con código 0 sin llamar a la API si falta la clave o `config/watchlist.json`.

Puedes activar un canal o varios a la vez. Los secretos se quedan en el entorno o en los secretos de GitHub Actions, no en el repositorio.

Si no existe `config/notify.json`, un canal se enciende cuando sus variables están puestas. `WEBHOOK_URL` sola sigue valiendo, como antes con un único webhook. Copia `config/notify.example.json` a `config/notify.json` cuando quieras una lista explícita. En ese archivo, `enabled: false` se queda apagado aunque la variable de entorno tenga valor. El archivo nombra las variables (`url_env`, `password_env` y las demás). No guarda el secreto. Una URL o una contraseña en claro dentro del archivo se rechazan.

| Canal | Qué configuras | Qué se envía |
| --- | --- | --- |
| Webhook | `WEBHOOK_URL` | JSON. `text` es texto llano, así que un incoming webhook de Slack puede mostrarlo. `changes` es la lista plana de campos. `alerts` agrupa cada ASIN con `watched`, `fields`, `summary` y `suggestions` para un CRM o tu propio endpoint. |
| Correo | `SMTP_HOST`, `SMTP_FROM`, `SMTP_TO`. Normalmente también `SMTP_USERNAME` y `SMTP_PASSWORD` | El mismo texto. El puerto por defecto es 587 con STARTTLS. Para TLS implícito, a menudo el puerto 465, pon `SMTP_SSL=true` y `SMTP_STARTTLS=false`. Un SMTP a medias detiene la ejecución antes de cualquier descarga. |
| Feishu o Lark | `FEISHU_WEBHOOK_URL` | Texto de bot personalizado. `FEISHU_WEBHOOK_SECRET` opcional si el bot comprueba la firma. `FEISHU_KEYWORD` opcional si el bot exige una palabra en el texto. Feishu y Lark usan la misma carga. Pega la URL de hook que te dio el bot. En `notify.json` el tipo `lark` es un alias de `feishu`, y `wechat_work` es un alias de `wecom`. |
| WeCom (企业微信) | `WECOM_WEBHOOK_URL` | Texto del bot de grupo. `WECOM_MENTIONED` opcional es una lista de userid separada por comas, o `@all`. Déjalo vacío si no quieres avisar a la sala. |
| Apprise | `APPRISE_URLS` | Salida opcional para Discord, Telegram, Microsoft Teams, PagerDuty y otras URL que Apprise ya admite. Instálalo con `pip install 'amazon-competitor-monitor[apprise]'`. Si no lo configuras, la ejecución por defecto no importa Apprise. |

WeChat personal no es un canal de este repo. No hay aquí una API oficial de WeChat personal ni de cuenta oficial. Las opciones realistas son un bot de grupo de WeCom, el webhook genérico apuntando a un puente que ya tengas, o una URL de Apprise que configures tú.

Los textos de chat se acortan si se pasarían del límite del bot. El texto de WeCom se queda dentro de 2048 bytes. El informe de la salida estándar y el JSON del webhook conservan la alerta completa.

Si un canal falla, los demás se intentan igual. Después el proceso sale con un código distinto de cero. La instantánea ya está guardada, así que ese mismo cambio no se vuelve a detectar en la siguiente ejecución. Arreglar el canal no hace que la alerta se reenvíe sola.

Puedes añadir otro canal sin reescribir el diff. Pon en `PYTHONPATH` un módulo que se registre solo y nómbralo en `NOTIFY_PLUGINS` (separado por comas). La CLI importa esos módulos antes de montar la lista de canales.

```python
from amazon_competitor_monitor.notify import register_channel

class CrmChannel:
    name = "crm"

    def __init__(self, token: str):
        self.token = token

    def send(self, message):
        body = message.text()
        payload = message.to_payload()
        # Envía payload al CRM que operas tú. No registres el token.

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

El texto de la alerta está en inglés, igual que el informe de la línea de comandos. Cada README explica el uso en su idioma y no traduce cada mensaje seis veces.

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) ejecuta las pruebas unitarias. No llama a la API y no envía alertas.

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) está programado a las 06:00 UTC y se puede lanzar a mano. Sale con código 0 sin llamar a la API si falta el secreto `PANGOLINFO_API_KEY` o si falta `config/watchlist.json`. Añade el secreto y deja una lista real en el runner. El archivo de ejemplo en git se queda en `example: true` y no es el que carga la Action.

Secretos opcionales, vacíos por defecto: `WEBHOOK_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`, `SMTP_STARTTLS`, `SMTP_SSL`, `FEISHU_WEBHOOK_URL`, `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`, `WECOM_WEBHOOK_URL`, `WECOM_MENTIONED`, `APPRISE_URLS`, `NOTIFY_PLUGINS`. Apprise se instala en el job solo si `APPRISE_URLS` tiene valor. Un secreto vacío deja ese canal apagado.

## Casos {#cases}

Cada figura de abajo es un **fixture de ejemplo** en [`examples/fixtures`](examples/fixtures/cases). Los nombres de vendedor y los ASIN como `B0EXAMPLE1` están inventados para las pruebas del diff. No son listings en vivo ni cifras de rendimiento.

### La oferta destacada pasa a otro vendedor

<p align="center">
  <img alt="Antes y después de un listing de ejemplo en Estados Unidos. Antes, Northline Home es la oferta destacada a 29,99 USD. Después, Harbor Goods lo es a 24,99 USD y Northline Home sigue listado a 29,99 USD. La nota dice que se puede comparar precio y entrega con la oferta que ahora está destacada y decidir si igualar, cambiar el envío o dejarlo. Fixture, no un listing real." src="assets/case-featured-offer.png" width="100%">
</p>

**Qué se vigila.** Tu nombre de vendedor en el ASIN, `seller` y `price` del detalle, y las filas de follow seller, sobre todo `isFeatured`, `soldBy` y `price`.

**API y repos.** Detalle de producto (`amzProductDetail`) y [Follow Seller](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI). Código relacionado: [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) y [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**Qué muestra el ejemplo.** En `amz_us`, la fila destacada pasa de Northline Home a 29,99 USD a Harbor Goods a 24,99 USD. Northline Home sigue en la lista de ofertas a 29,99 USD. El vendedor y el precio del detalle se mueven con la oferta destacada.

**Qué puede mirar un vendedor después.** Compara tu precio, la entrega y el historial de vendedor con la fila que ahora tiene `isFeatured`. Luego decide si igualas el precio, cambias el envío o lo dejas. Igualar no garantiza que vuelva la oferta destacada. No hay un campo Buy Box aparte. El indicador sobre el que puedes ramificar es `isFeatured`. Pon `our_seller` si quieres que la alerta hable de una pérdida y no de un cambio genérico de vendedor.

### Un competidor baja el precio

<p align="center">
  <img alt="Antes y después de un listing de ejemplo en amz_uk. Thames Lighting sigue siendo el vendedor destacado mientras el precio baja de 34,99 GBP a 27,50 GBP y aparece un List Price de 39,99 GBP en strikethroughPrice. Fixture, no un resultado real." src="assets/case-price-drop.png" width="100%">
</p>

**Qué se vigila.** `price` y `strikethroughPrice` en el detalle, más la fila de follow seller del mismo vendedor, para ver si el precio de la oferta se mueve con el listing.

**API y repos.** `amzProductDetail`. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api). [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) si un agente debe llamar al mismo parser de detalle por MCP.

**Qué muestra el ejemplo.** En `amz_uk`, Thames Lighting sigue destacado. El precio baja de 34,99 GBP a 27,50 GBP. `strikethroughPrice` pasa de vacío a `List Price £39.99`. La clave `List Price` es la etiqueta en inglés de la descripción del campo. La documentación también nombra UVP y Statt.

**Qué puede mirar un vendedor después.** Mira si la bajada es la oferta destacada, un cambio de precio tachado o una sola fila de otro vendedor. Decide si aguantas, igualas o esperas a la siguiente ejecución. No describas el hueco como un descuento hasta haber leído `strikethroughPrice` al lado del precio actual.

### Aparece otro vendedor

<p align="center">
  <img alt="Antes y después de un listing de ejemplo en amz_de. Antes solo está Beispiel Handel a 24,99 euros y destacado. Después aparece Nordlicht Markt a 21,99 euros, estado New, y no está destacado. Fixture." src="assets/case-new-seller.png" width="100%">
</p>

**Qué se vigila.** El conjunto de identidades (`soldBy`, `options`, `shipsFrom`) y el `price` de cada fila.

**API y repos.** API de Follow Seller. [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**Qué muestra el ejemplo.** En `amz_de`, Beispiel Handel sigue destacado a 24,99 euros. Nordlicht Markt aparece a 21,99 euros, estado New, y no está destacado.

**Qué puede mirar un vendedor después.** Lee el precio, el estado y el envío de esa fila. Una oferta más barata puede quedarse en el ASIN sin llevarse `isFeatured`. Decide por la fila, no solo porque haya aparecido un vendedor.

### El ranking de más vendidos empeora

<p align="center">
  <img alt="Antes y después de un listing de ejemplo en amz_jp. bestSellersRankItems pasa del puesto 1.240 en Electronics al 4.890. El precio sigue en 2.480 yenes y el vendedor no cambia. Un número de ranking más alto es un ranking peor. Fixture." src="assets/case-bsr.png" width="100%">
</p>

**Qué se vigila.** `bestSellersRankItems[].text` (y `bestSellersRank` si no hay lista de ítems). El texto de ranking en una respuesta real es el que devuelve el parser para ese marketplace. Este fixture usa un texto de ejemplo en inglés.

**API y repos.** `amzProductDetail`. `amzBestSellers` opcional si también quieres el puesto del ASIN en una página de más vendidos que tú nombres. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api), [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp).

**Qué muestra el ejemplo.** En `amz_jp`, la línea de Electronics pasa de #1.240 a #4.890. Un número mayor es un ranking peor. En el fixture el precio y el vendedor no cambian, así que la alerta viene del ranking y no de una bajada de precio.

**Qué puede mirar un vendedor después.** Confirma la categoría en `bestSellersRankItems` y mira el precio y las reseñas recientes antes de tocar los anuncios. Esta instantánea no dice por qué se movió el ranking. Mantén el código postal estable entre ejecuciones que vayas a comparar: el texto de entrega depende de él.

### Saltan las reseñas negativas

<p align="center">
  <img alt="Antes y después de un listing de ejemplo en amz_es. Las estrellas pasan de 4,5 a 4,2, la cuota de 1 estrella en ratingDistribution pasa del 4 por ciento al 11 por ciento, y aparecen dos ids de ejemplo, REXAMPLE001 y REXAMPLE002, con 1,0 y 2,0 estrellas. Fixture, no reseñas reales." src="assets/case-reviews.png" width="100%">
</p>

**Qué se vigila.** `ratingDistribution` en el detalle, las cadenas `star` y `rating` y, si las reseñas están activas, los `reviewId` nuevos de `amzReviewV2`.

**API y repos.** El detalle para la distribución. [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`) para las filas. [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) y [voc-insight](https://github.com/pangolinfo/voc-insight) cuando el paso siguiente es voz del cliente y no otro diff de precio.

**Qué muestra el ejemplo.** En `amz_es`, la cuota de 1 estrella sube del 4 % al 11 % (la alerta por defecto es una subida de 5 puntos o más). Las estrellas pasan de 4,5 a 4,2. El recuento pasa de (320) a (328). Dos reseñas nuevas del fixture, `REXAMPLE001` y `REXAMPLE002`, se leen como 1 y 2 estrellas. Los títulos son de relleno.

**Qué puede mirar un vendedor después.** Lee esas reseñas de 1 y 2 estrellas antes de reescribir el listing o contestar en público. El salto de la distribución se ve aunque la llamada de reseñas esté apagada. Encenderla añade ids, títulos y fechas, al coste de créditos documentado. La sugerencia no es un juicio de política y no significa que una reseña vaya a retirarse.

Las mismas cinco comprobaciones usan `site` `amz_br` y un código postal como `03001-000` cuando la tienda es amazon.com.br. Los nombres de campo no cambian con el marketplace.

## Salida de ejemplo

<p align="center">
  <img alt="Captura de la terminal de python -m amazon_competitor_monitor demo. El informe está marcado como fixture de ejemplo, no como resultado real de Amazon. Cinco ASIN de ejemplo: movimiento de oferta destacada en amz_us, bajada de precio en amz_uk, otro vendedor nuevo en amz_de, ranking peor en amz_jp y subida de la cuota de 1 estrella en amz_es. Cada cambio tiene una línea Next con un paso sugerido. No se envió nada." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Tarjetas de resumen del mismo comando demo, marcadas como fixture. Cinco ASIN de ejemplo muestran un cambio de oferta destacada, una bajada de precio en el Reino Unido con un precio de lista nuevo, un vendedor nuevo en Alemania, un ranking peor en Electronics y una subida de la cuota de 1 estrella más dos ids de reseña baja." src="assets/screenshot-report.png" width="100%">
</p>

El texto está en [`examples/sample-report.md`](examples/sample-report.md). Para regenerarlo:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## Data Tracker {#tracker}

| | Este repositorio | AMZ Data Tracker |
| --- | --- | --- |
| Qué es | Un runner abierto que ejecutas tú | Un producto alojado en la cuenta de Pangolinfo |
| Qué obtienes | Lista, descarga programada, instantáneas, diffs por campo, alertas a tu correo, tu chat o tu webhook | Objetos de seguimiento, tareas, historial, exportación |
| Gráficos y un espacio de equipo | Los montas sobre los archivos de instantánea si los necesitas | Parte del producto. La guía en chino describe la exportación a Excel y JSON, y el historial en la página de detalle |
| Créditos | `pointCost` de la Scraper API | La FAQ de Tracker documenta 1,5 créditos por página |

Guías que se abrieron al escribir este archivo:

- [Guía de inicio](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [Objetos de seguimiento](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [Tareas](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [Preguntas frecuentes](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [Planes en inglés compartidos por la API y Tracker](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) y la [página de skills en chino](https://docs.pangolinfo.com/cn-help-center/skills)

## Preguntas {#faq}

<details>
<summary>¿Qué es el monitoreo de competidores en Amazon con Pangolinfo?</summary>

<p>Es una comprobación programada de ASIN de la competencia mediante campos estructurados: precio, precio tachado, stock, estrellas, vendedor, ranking de más vendidos, ofertas de otros vendedores y reseñas. Pangolinfo devuelve esos campos en JSON a partir de un ASIN. Este repositorio los guarda, los compara con la instantánea anterior, resume qué se movió, manda una alerta y añade un paso siguiente.</p>
</details>

<details>
<summary>¿Por qué no usar changedetection.io u otro detector de cambios de página?</summary>

<p>Esas herramientas miran una página. Las preguntas de competencia van de ofertas y campos. Un diff de página mezcla diseño, anuncios y la entrega de un código postal con el precio, y no te da filas de otros vendedores ni <code>isFeatured</code>. Los proxies y los selectores también se quedan contigo, y el selector se puede romper. Aquí la lista son ASIN y el análisis se queda en la API.</p>
</details>

<details>
<summary>¿Debo pegar una URL de producto de Amazon en un vigilante de páginas?</summary>

<p>No. Deja las URL de producto de Amazon fuera de los vigilantes de HTML. Pon el ASIN y el código <code>site</code> en esta lista. Si ya tienes una URL de producto, la API de detalle la acepta como <code>url</code> de la petición. Este programa sigue sin descargar ese HTML.</p>
</details>

<details>
<summary>¿En qué se diferencia de bajarme yo el HTML de Amazon?</summary>

<p>Si te bajas el HTML tú, te quedas con los proxies, los bloqueos, las sesiones de código postal y un analizador que se rompe cuando se mueve el marcado. Ese trabajo lo haces tú, y aun así puede no aguantar. El cliente oficial envía un token Bearer a <code>https://scrapeapi.pangolinfo.com</code> y lee JSON documentado. La visión general dice que los proxies, el acceso a la página, el código postal y el análisis se resuelven de ese lado.</p>
</details>

<details>
<summary>¿Qué llamadas hace este repositorio?</summary>

<p><code>POST /api/v1/scrape</code> con <code>amzProductDetail</code> y, si los activas, <code>amzReviewV2</code>, <code>amzKeyword</code> y <code>amzBestSellers</code>. Los otros vendedores usan <code>POST /api/v1/scrape/follow-seller</code>. Reseñas, palabra clave y más vendidos siguen apagados hasta que los enciendas. Las páginas de referencia están en la sección de endpoints.</p>
</details>

<details>
<summary>¿Cómo me llega la alerta?</summary>

<p>Activa uno o varios de webhook, correo, Feishu o Lark, WeCom, o una URL opcional de Apprise. Mira la sección Alertas. El texto dice qué se vigilaba, qué campos cambiaron, un resumen corto y una sugerencia. Si no hay cambio no sale nada, y <code>demo</code> no envía. Las URL y las contraseñas van en el entorno, no en git.</p>
</details>

<details>
<summary>¿Puede publicar en WeChat personal?</summary>

<p>No por una API oficial de WeChat personal ni de cuenta oficial. Este repo puede publicar en un bot de grupo de WeCom, en un webhook genérico que ya tengas en marcha, o en una URL de Apprise que configures. Esas son las opciones realistas.</p>
</details>

<details>
<summary>¿Las sugerencias significan que Amazon va a hacer algo?</summary>

<p>No. Una sugerencia es una primera mirada para quien vigila el ASIN: comparar la oferta destacada, decidir si aguantas o igualas un precio, leer las reseñas bajas nuevas antes de contestar en público. No es política oficial y no promete el resultado.</p>
</details>

<details>
<summary>¿Cómo escala más allá de un puñado de ASIN?</summary>

<p>Cada ASIN extra es la misma petición, no un selector nuevo. Los créditos se suman a las tarifas documentadas por llamada, y lo que hay que cuadrar es <code>pointCost</code>. Este runner es síncrono y secuencial, lo que encaja con una Action diaria. La API asíncrona es la vía documentada cuando hacen falta callbacks y más concurrencia. AMZ Data Tracker es el sitio alojado para una lista compartida grande.</p>
</details>

<details>
<summary>¿Cuál es la diferencia entre este repo de GitHub y AMZ Data Tracker?</summary>

<p>Este repo es el runner de referencia abierto. Tracker es el producto de objetos de seguimiento, tareas programadas, historial y exportación. Usa el repo para ver la API y el diff, o para ejecutar tu propio trabajo y avisar a tu correo o a tu chat. Usa Tracker cuando el equipo necesita el espacio de trabajo.</p>
</details>

<details>
<summary>¿Cómo lo ejecuto en local?</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> no necesita clave y no envía nada. Para una ejecución real, copia <code>.env.example</code> y <code>config/watchlist.example.json</code>, pon el token, sustituye los ASIN y pon <code>example</code> en false. Añade variables de canal solo para las alertas que quieras.</p>
</details>

<details>
<summary>¿Qué pasa en GitHub Actions si todavía no he añadido una clave de API?</summary>

<p>El flujo de monitor escribe que falta el secreto y sale con código 0. No llama a la API y no envía avisos. Pasa lo mismo si falta <code>config/watchlist.json</code>. El flujo de pruebas no necesita clave.</p>
</details>

<details>
<summary>¿Cómo veo que se movió la Buy Box?</summary>

<p>Mira <code>isFeatured</code> en las filas de follow seller y el <code>seller</code> del detalle al lado. Pon <code>our_seller</code> con tu nombre de vendedor si quieres que la alerta hable de una pérdida de la oferta destacada. En la respuesta documentada no hay un campo buy box aparte.</p>
</details>

<details>
<summary>¿Puedo vigilar amazon.es, amazon.com y otros marketplaces?</summary>

<p>Sí, con los códigos <code>site</code> documentados: <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code>, <code>amz_br</code>. Pasa un código postal que coincida con el marketplace cuando necesites un texto de entrega estable. El host de la tienda (amazon.es, amazon.com y los demás) es como hablan los vendedores del mercado. El campo de la petición es <code>site</code>, salvo que pases tu propia <code>url</code>.</p>
</details>

<details>
<summary>¿Dónde están los gráficos históricos y la exportación a Excel?</summary>

<p>En AMZ Data Tracker. Este runner guarda instantáneas SQLite y JSON de los trabajos que ejecutas. No dibuja gráficos y no trae un exportador de hojas de cálculo.</p>
</details>

## Proyectos relacionados

| Proyecto | Qué es |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Ejemplos oficiales y el parser abierto de páginas de palabra clave junto a la API alojada |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Ejemplos de la API de follow seller |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Servidor MCP para investigar reseñas de Amazon |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Puente MCP hacia las herramientas de Amazon de Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Skill de voz del cliente sobre la recogida de reseñas |
| [pangolinfo.com](https://www.pangolinfo.com) | Sitio del producto |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | Referencia de la API |
| [Documentación para agentes](https://docs.pangolinfo.com/llms.txt) | Índice de la documentación oficial |

## Licencia

[MIT](LICENSE). Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

Los fixtures de ejemplo y las capturas de este repositorio se generan a partir de esos fixtures. No son resultados en vivo del marketplace.
