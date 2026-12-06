<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <b>Português (Brasil)</b>
</p>

<h1 align="center">Monitor de concorrentes na Amazon</h1>

<p align="center">Tracker open source em Python e GitHub Actions para preço, Buy Box, hijacker, BSR e avaliações negativas na Amazon, pela API de ASIN estruturada da Pangolinfo.</p>

<p align="center">
  <a href="#quick-start">Começo rápido</a> ·
  <a href="#why-structured-asin-apis-beat-html-watchers">Por que a API</a> ·
  <a href="#what-it-detects">O que detecta</a> ·
  <a href="#alerts--channels">Alertas</a> ·
  <a href="#api-endpoints--architecture">API e arquitetura</a> ·
  <a href="#self-hosted-repo-vs-amz-data-tracker">Tracker</a> ·
  <a href="#faq">Perguntas</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="Status dos testes no GitHub Actions" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

A maioria de quem vende na Amazon precisa de cinco respostas diretas. O concorrente baixou o preço? Você perdeu a Buy Box (featured offer)? Entrou um hijacker novo (follow seller) no anúncio? O Best Sellers Rank (BSR) piorou? As avaliações de 1 e 2 estrelas dispararam?

Apontar um vigia de HTML genérico, como o [changedetection.io](https://github.com/dgtlmoon/changedetection.io), para a URL de um produto da Amazon não se sustenta. Proxy, seletor e anti-bot ficam com você, e a próxima mudança de layout derruba tudo mesmo assim. O alerta só diz que a página mudou: um carrossel, ou o texto de entrega de outro CEP.

Este repositório segue o caminho estruturado. Ele consulta a [Scraper API da Pangolinfo](https://www.pangolinfo.com/) no horário, grava snapshots em SQLite e JSON, compara os campos que importam e manda alertas para Slack/webhook, e-mail, Feishu/Lark, WeCom ou Apprise. Sem HTML da Amazon, sem pacote de terceiro no caminho padrão, licença MIT.

<p align="center">
  <img alt="Diagrama de uma checagem de concorrente na Amazon. Uma lista com ASIN, código do site, CEP e nome do vendedor vai para a Pangolinfo em scrapeapi.pangolinfo.com. A API estruturada devolve JSON de preço, estrelas, vendedor, BSR, ofertas de follow seller e avaliações. O monitor compara com o snapshot anterior, escreve um resumo curto, envia um alerta nos canais ligados e acrescenta um próximo passo. Sem mudança, não envia nada. Os rótulos são de exemplo. O monitor não baixa HTML da Amazon." src="assets/hero.png" width="100%">
</p>

---

## Começo rápido {#quick-start}

Precisa de **Python 3.11+**. O caminho padrão não instala pacote de terceiro (Apprise é opcional).

### 1. Rode a demo offline

Veja o diff e o texto do alerta com as fixtures locais. Não chama a API e não envia aviso:

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

### 2. Rode uma checagem de verdade

O token sai de [tool.pangolinfo.com](https://tool.pangolinfo.com/) ou de `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. O [plano Free](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) inclui 60 créditos. Confira cada cobrança com o `pointCost` da resposta.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Coloque PANGOLINFO_API_KEY no .env
# Edite config/watchlist.json com ASINs reais e "example" em false
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

> **Padrão cauteloso:** Se `PANGOLINFO_API_KEY` estiver vazio, `run` sai com código `0` e não chama a API. Alvos com `"example": true` são pulados, então o exemplo do repositório não gasta crédito (para forçar, `--allow-examples`). O primeiro snapshot que der certo é a linha de base e não dispara alerta.

### 3. Compare snapshots ou rode os testes

```bash
# Compara dois snapshots locais
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json

# Testes unitários
PYTHONPATH=src python -m unittest discover -s tests -v
```

Instalação editável, se quiser: `pip install -e .` (Apprise: `pip install -e '.[apprise]'`).

### 4. Agende com GitHub Actions

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) roda todo dia às `06:00 UTC` e também pode ser disparado na mão. Adicione `PANGOLINFO_API_KEY` e os segredos de notificação nas configurações do repositório. O job lê `config/watchlist.json`. Esse caminho está no `.gitignore`, e o exemplo commitado continua com `"example": true`: não é o arquivo que a Action carrega. Se faltarem a chave ou `config/watchlist.json`, o workflow sai com `0` e não chama a API. O Apprise só é instalado no job quando `APPRISE_URLS` está definido.

Segredos opcionais do Actions: `WEBHOOK_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`, `SMTP_STARTTLS`, `SMTP_SSL`, `FEISHU_WEBHOOK_URL`, `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`, `WECOM_WEBHOOK_URL`, `WECOM_MENTIONED`, `APPRISE_URLS`, `NOTIFY_PLUGINS`.

---

## Por que APIs de ASIN estruturadas vencem vigias de HTML {#why-structured-asin-apis-beat-html-watchers}

A página de produto da Amazon é uma vitrine que se mexe, não uma ficha estável. O prazo de entrega muda com o CEP e o carrossel não para. As ofertas de follow seller são linhas (`condition`, `price`, `shipsFrom`, `soldBy`, `isFeatured`). Um diff do HTML inteiro não isola essas linhas com clareza.

Com a [Amazon Scraper API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) da Pangolinfo, proxy, anti-bot, CEP e a leitura do layout ficam do lado da API. Você manda um ASIN e um código de marketplace e recebe JSON no mesmo formato.

<p align="center">
  <img alt="Comparação entre um vigia genérico de HTML e este monitor de ASIN." src="assets/comparison.png" width="100%">
</p>

| | Vigia de HTML genérico (ex.: changedetection.io) | Este monitor |
| --- | --- | --- |
| **O que você configura** | URL do produto e seletores CSS frágeis ou passos de navegador | ASIN, código `site` (ex.: `amz_us`), CEP opcional |
| **O que o alerta quer dizer** | O markup mudou (muitas vezes anúncio, banner ou layout) | Um campo se moveu: preço, preço riscado, estoque, Buy Box, hijacker / follow seller, BSR, avaliações |
| **Proxy e parsing** | Você mantém; quebra quando a Amazon muda o HTML | A API da Pangolinfo cuida disso |
| **Buy Box** | O texto que o seletor ainda acerta | `isFeatured` numa linha de follow seller. Não existe um campo Buy Box separado |
| **Falhas em que dá para ramificar** | Um timeout, ou um hash que pode incluir página de bloqueio | `9200` timeout, `9204` não encontrado, `9206` redirecionamento |
| **Mais um ASIN** | Outro adaptador de página e mais trabalho de proxy | O mesmo formato de pedido JSON nos 13 marketplaces da Amazon |
| **Depois da mudança** | Um diff cru ou um hash | Um resumo curto, os campos que mudaram e um próximo passo |

---

## O que detecta: preço, Buy Box, hijacker, BSR e avaliações negativas {#what-it-detects}

As figuras e os exemplos vêm das fixtures locais em [`examples/fixtures/cases`](examples/fixtures/cases) (ASINs como `B0EXAMPLE1`), não de anúncios ao vivo. O próximo passo é um recado para triagem, não uma política oficial da Amazon.

### 1. Buy Box (featured offer) perdida para um hijacker

<p align="center">
  <img alt="Antes e depois: em amz_us, Northline Home perde a oferta em destaque a US$ 29,99 e Harbor Goods assume a US$ 24,99." src="assets/case-featured-offer.png" width="100%">
</p>

- **O que é vigiado:** `seller`, `price` e as linhas de follow seller (`isFeatured`, `soldBy`, `price`) de `amzProductDetail` e da [Follow Seller API](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI).
- **O que aconteceu:** Em `amz_us`, Harbor Goods fica com `isFeatured` a `$24.99` e Northline Home continua listada a `$29.99`.
- **Próximo passo:** Compare preço, prazo de envio e métricas de vendedor com a linha nova antes de igualar ou segurar. Defina `our_seller` se quiser o alerta escrito como perda da Buy Box.

### 2. Queda de preço e preço riscado

<p align="center">
  <img alt="Antes e depois: em amz_uk, Thames Lighting cai de £34,99 para £27,50 e aparece List Price £39,99." src="assets/case-price-drop.png" width="100%">
</p>

- **O que é vigiado:** `price` e `strikethroughPrice` (`List Price`, `UVP`, `Statt`) de `amzProductDetail`.
- **O que aconteceu:** Em `amz_uk`, Thames Lighting continua em destaque, o preço cai de `£34.99` para `£27.50` e surge `List Price £39.99`.
- **Próximo passo:** Veja se a queda é a oferta em destaque ou uma linha de follow seller, e leia `strikethroughPrice` antes de tratar como um corte que vai ficar.

### 3. Aparece um hijacker / follow seller novo

<p align="center">
  <img alt="Antes e depois: Nordlicht Markt aparece em amz_de a 21,99€, condição New, sem ser a oferta em destaque." src="assets/case-new-seller.png" width="100%">
</p>

- **O que é vigiado:** Identidades de follow seller (`soldBy`, `options`, `shipsFrom`) e o preço de cada linha.
- **O que aconteceu:** Em `amz_de`, Nordlicht Markt entra a `21,99€` (New) e fica abaixo de Beispiel Handel (`24,99€`) sem levar `isFeatured`.
- **Próximo passo:** Leia condição, envio e preparação antes de reagir. Uma oferta mais barata nem sempre ganha a Buy Box.

### 4. O BSR piora

<p align="center">
  <img alt="Antes e depois: o BSR de Electronics em amz_jp sai de #1.240 para #4.890." src="assets/case-bsr.png" width="100%">
</p>

- **O que é vigiado:** `bestSellersRankItems[].text`, com `bestSellersRank` se essa lista não vier.
- **O que aconteceu:** Em `amz_jp`, Electronics vai de `#1,240` para `#4,890` (número maior é rank pior). Preço e vendedor ficam quietos.
- **Próximo passo:** Confirme a categoria e olhe as avaliações recentes antes de mexer em anúncio. Mantenha o mesmo `zipcode` entre as rodadas para o texto de entrega continuar comparável.

### 5. Avaliações negativas sobem

<p align="center">
  <img alt="Antes e depois: em amz_es a fatia de 1 estrela vai de 4% para 11%, com dois IDs novos de avaliação baixa." src="assets/case-reviews.png" width="100%">
</p>

- **O que é vigiado:** `ratingDistribution`, `star`, `rating` e, com avaliações ligadas, `reviewId` novos da [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`).
- **O que aconteceu:** Em `amz_es`, a fatia de 1 estrela salta de `4%` para `11%` (limiar padrão: `+5` pontos percentuais), as estrelas vão de `4.5` para `4.2` e aparecem duas avaliações baixas.
- **Próximo passo:** Leia as avaliações novas de 1 e 2 estrelas antes de editar o anúncio ou responder em público. O salto da distribuição aparece mesmo com `amzReviewV2` desligado. Ligado, entram ids, títulos e datas.

### Exemplo de CLI e do relatório

<p align="center">
  <img alt="Saída de terminal de python -m amazon_competitor_monitor demo." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Cartões de resumo gerados pelo mesmo comando demo." src="assets/screenshot-report.png" width="100%">
</p>

O texto completo está em [`examples/sample-report.md`](examples/sample-report.md). Para gerar de novo: `PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md`.

---

## Configuração da lista {#watchlist-configuration}

O formato está em `config/watchlist.example.json`. Segredo não entra na lista. O carregador recusa chave de API, token, URL de webhook e senha nesse JSON, inclusive valores de Feishu, WeCom e Apprise. Deixe isso no `.env` ou nos segredos do GitHub Actions.

Cada alvo tem `id`, `asin` (10 letras ou dígitos), `site`, `zipcode` opcional e `our_seller` opcional (comparado com `soldBy` e com o `seller` do detalhe do produto). Os interruptores cobrem detalhe do produto, follow seller, avaliações, palavra-chave e Best Sellers. Avaliações começam desligadas (`page_count` de 1 a 10, `filter_by_star` como `critical` ou `one_star`). Palavra-chave e Best Sellers ficam desligados até você ativar, e aí cada um precisa de `content` ou de uma `url`.

Os limiares ficam ao lado dos alvos: `negative_review_percentage_points` (padrão `5`) e `new_critical_reviews` (padrão `2`).

Os snapshots vão para `data/monitor.sqlite3` e `data/snapshots/` (os dois estão no gitignore).

---

## Alertas e canais {#alerts--channels}

Sem mudança, nada é enviado. Dá para ligar um canal ou vários ao mesmo tempo. Se `config/notify.json` não existir, um canal liga quando as variáveis de ambiente dele estão definidas. Copie `config/notify.example.json` para `config/notify.json` quando quiser uma lista explícita. Nesse arquivo, `enabled: false` continua desligado mesmo que a variável de ambiente exista. O arquivo cita nomes de variável, como `url_env` e `password_env`. O carregador recusa URL ou senha em texto cru.

O texto do alerta fica em inglês, o mesmo do relatório da CLI.

| Canal | Variáveis de ambiente | O que vai na mensagem |
| --- | --- | --- |
| **Webhook / Slack** | `WEBHOOK_URL` | JSON com `text` legível (o Slack mostra), uma lista plana `changes` e `alerts` agrupados (`watched`, `fields`, `summary`, `suggestions`). |
| **E-mail (SMTP)** | `SMTP_HOST`, `SMTP_FROM`, `SMTP_TO` (em geral também `SMTP_USERNAME` e `SMTP_PASSWORD`) | O mesmo alerta legível. A porta padrão é `587` com STARTTLS. Para TLS implícito, muitas vezes na `465`, use `SMTP_SSL=true` e `SMTP_STARTTLS=false`. Se o SMTP estiver pela metade, a execução para antes de qualquer chamada à API. |
| **Feishu / Lark** | `FEISHU_WEBHOOK_URL` (opcionais `FEISHU_WEBHOOK_SECRET` e `FEISHU_KEYWORD`) | Texto do bot personalizado. Em `notify.json`, `lark` é alias de `feishu`. Este repositório corta o corpo em 15.000 bytes. É um teto de segurança daqui, não um limite oficial do Feishu. O texto completo continua no stdout e no JSON do webhook. |
| **WeCom (企业微信)** | `WECOM_WEBHOOK_URL` (opcional `WECOM_MENTIONED`, userids ou `@all`) | Texto do bot de grupo, dentro do limite de 2048 bytes. Em `notify.json`, `wechat_work` é alias de `wecom`. |
| **Apprise** | `APPRISE_URLS` | Ponte opcional para Discord, Telegram, Teams, PagerDuty e outras URLs que o Apprise já entende. Instale com `pip install -e '.[apprise]'`. |

WeChat pessoal não é canal aqui. Não há API oficial de WeChat pessoal para chamar. Use um bot de grupo do WeCom, uma ponte de webhook que você já rode, ou o Apprise.

Se um canal falha, os outros ainda são tentados e o processo sai com código diferente de zero. O snapshot já foi gravado, então essa mesma mudança não é detectada de novo na rodada seguinte.

### Um canal seu

Não precisa mexer no diff. Coloque um módulo no `PYTHONPATH` e liste em `NOTIFY_PLUGINS` (separado por vírgula):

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

## Endpoints da API e arquitetura {#api-endpoints--architecture}

<p align="center">
  <img alt="Diagrama de arquitetura do monitor de referência." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Fluxo de uma passagem agendada." src="assets/flowchart.png" width="100%">
</p>

**URL base:** `https://scrapeapi.pangolinfo.com` · **Cabeçalho:** `Authorization: Bearer <token>`

| Tarefa | Endpoint | Parser | Créditos JSON documentados |
| --- | --- | --- | --- |
| Detalhe do produto | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Follow sellers | `POST /api/v1/scrape/follow-seller` | `parserType` `amzFollowSeller` na resposta | 1 |
| Avaliações *(opcional)* | `POST /api/v1/scrape` | `amzReviewV2` | 5 na visão geral; 5 por página quando `pageCount` está definido |
| Palavra-chave *(opcional)* | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Best Sellers *(opcional)* | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

O pedido de follow seller não envia `parserName`. Ele envia `bizContext.asin` mais `site`, ou `follow_seller_url` quando você passa a URL do site. Não manda uma URL de produto `/dp/` para esse endpoint. O detalhe do produto envia `parserName` `amzProductDetail` com `format: "json"`, usando `site` e o ASIN em `content`, ou uma `url` sua.

Confira cada cobrança com `pointCost` na resposta. O preço dos planos fica na [página de cobrança](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans).

**Marketplaces (13):** `amz_us`, `amz_uk`, `amz_de`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`. CEPs de exemplo na documentação, não uma lista fechada: `10041` (EUA), `W1S 3AS` (Reino Unido), `80331` (DE), `100-0004` (JP), `28001` (ES), `03001-000` (BR).

**Erros:** `9204` (o ASIN não está naquele marketplace) e `9206` (redirecionamento) são registrados e não são tentados de novo. Uma seção que falhou não entra no diff como se o anúncio tivesse esvaziado. `9200` (timeout) e uma conexão caída são tentados mais uma vez. `1004` (token inválido) e `2001` (sem créditos), junto com os outros códigos de conta que o cliente já trata como fatais, param a rodada.

**Campos guardados:** O detalhe do produto guarda `asin`, `title`, `price`, `strikethroughPrice`, `star`, `rating`, `brand`, `seller`, `shipper`, `delivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution`, `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems`. As linhas de follow seller guardam `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured` (`isFeatured` pode faltar quando a linha não é a destacada). As avaliações guardam `reviewId`, `star`, `title`, `date`, `purchased`. Corpo e autor da avaliação ficam de fora de propósito.

Este runner faz chamadas síncronas, o que cabe numa lista agendada. Para mais de 100 pedidos ao mesmo tempo, a Pangolinfo documenta uma [API assíncrona](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI). Palavra-chave e Best Sellers cobrem a única página que uma chamada devolve. Não percorrem `nextPage`. Veja [busca por palavra-chave](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search) e [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers).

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

`B0EXAMPLE1` é um id de fixture deste repositório, não um ASIN à venda.

---

## Repositório self-hosted e o AMZ Data Tracker {#self-hosted-repo-vs-amz-data-tracker}

Este repositório é um runner open source que você opera. Se o time quer um espaço hospedado, com histórico, gráficos, listas compartilhadas e exportação para Excel ou JSON, o produto é o **AMZ Data Tracker**. Ele divide os planos de cobrança com a Scraper API.

| | Este repositório | AMZ Data Tracker |
| --- | --- | --- |
| **Onde roda** | Sua máquina ou o GitHub Actions | Hospedado na Pangolinfo |
| **O que você recebe** | Lista, busca agendada, diffs em SQLite/JSON, alertas nos seus canais | Objetos vigiados, tarefas agendadas, histórico, exportação do time |
| **Gráficos e Excel** | Você monta em cima dos snapshots, se precisar | Já vêm no produto |
| **Créditos** | `pointCost` da Scraper API (detalhe e follow seller estão documentados a 1 crédito cada) | 1,5 crédito por página, segundo a FAQ do Tracker |

**Tracker e skills:** [Guia inicial (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide) · [Lista (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement) · [Tarefas (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement) · [FAQ (ZH)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq) · [Planos compartilhados (EN)](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) · [Daily Competitor Radar (EN)](https://docs.pangolinfo.com/en-help-center/skills) · [Skills (ZH)](https://docs.pangolinfo.com/cn-help-center/skills)

---

## Perguntas frequentes {#faq}

<details>
<summary>Por que não usar o changedetection.io ou outro vigia de HTML para preço na Amazon?</summary>
<p>Essas ferramentas comparam o markup da página, então anúncio, carrossel e texto de entrega por CEP caem no mesmo alerta que o preço. Também não devolvem as linhas de follow seller nem <code>isFeatured</code>, e proxy e seletor continuam com você. Este monitor manda um ASIN e um código <code>site</code> para a Pangolinfo e lê JSON.</p>
</details>

<details>
<summary>Como monitoro mudança de Buy Box e hijacker no anúncio?</summary>
<p>Ligue follow seller em <code>config/watchlist.json</code> e ponha o nome da loja em <code>our_seller</code>. O monitor olha <code>isFeatured</code> ao lado do <code>seller</code> do detalhe do produto. Ele avisa quando outro vendedor fica com a oferta em destaque, ou quando um hijacker novo (follow seller) aparece no ASIN.</p>
</details>

<details>
<summary>Quais marketplaces da Amazon são aceitos?</summary>
<p>Os 13 códigos documentados para essas chamadas: <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code> e <code>amz_br</code>. Passe um <code>zipcode</code> do marketplace quando quiser texto de entrega estável.</p>
</details>

<details>
<summary>Quantos créditos de API cada checagem agendada custa?</summary>
<p>Detalhe do produto e follow seller estão documentados a 1 crédito de JSON cada, então um par bem-sucedido são 2 créditos por ASIN antes das chamadas opcionais. Avaliações são 5 na visão geral da API, e 5 por página quando <code>pageCount</code> está definido. Palavra-chave e Best Sellers são 1 cada. Confira a cobrança com <code>pointCost</code> na resposta. O plano Free está documentado em 60 créditos.</p>
</details>

<details>
<summary>Dá para avisar no Slack, no Feishu, no WeCom ou no WeChat pessoal?</summary>
<p>Slack usa <code>WEBHOOK_URL</code>. E-mail, Feishu/Lark, um bot de grupo do WeCom e o Apprise (Discord, Telegram, Teams e outros) são os outros caminhos prontos. WeChat pessoal não tem API oficial aqui. Use um bot de grupo do WeCom, uma ponte de webhook que você já rode, ou o Apprise.</p>
</details>

<details>
<summary>Este repositório do GitHub ou o AMZ Data Tracker?</summary>
<p>Este repo se você quer um job em Python no seu horário, snapshots em disco e alertas na sua caixa ou no seu chat. O AMZ Data Tracker se o time quer o espaço hospedado, o histórico, os gráficos e a exportação para Excel ou JSON.</p>
</details>

---

## Projetos relacionados {#related-projects}

| Projeto | O que é |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Exemplos oficiais da Scraper API e o parser aberto de página de palavra-chave |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Exemplos da API de follow seller |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Servidor MCP para pesquisa de avaliações da Amazon |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Ponte MCP para as ferramentas de Amazon da Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Skill de voz do cliente em cima da coleta de avaliações |
| [pangolinfo.com](https://www.pangolinfo.com) · [Documentação da API](https://docs.pangolinfo.com) · [llms.txt](https://docs.pangolinfo.com/llms.txt) | Site oficial, referência da API e o índice da documentação para agentes |

## Licença {#license}

[MIT](LICENSE) © 2026 PANGOLIN INFO TECH PTE. LTD.
