<!--
monitoramento de concorrentes na Amazon, rastreamento de preço, Buy Box, oferta em destaque, outros vendedores, follow seller, ranking de mais vendidos, BSR, avaliações negativas, preço riscado, dado estruturado por ASIN em vez de vigiar HTML, alerta de queda de preço, Pangolinfo
-->

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <b>Português (Brasil)</b>
</p>

<h1 align="center">Monitor de concorrentes na Amazon</h1>

<p align="center">Checagens periódicas de ASIN na API da Pangolinfo. Quando preço, oferta, ranking ou avaliação se mexe, você recebe um resumo curto e uma sugestão do que olhar em seguida.</p>

<p align="center">
  <a href="#why">Por que não vigiar a página</a> ·
  <a href="#scope">O que é este repo</a> ·
  <a href="#compare">Comparação</a> ·
  <a href="#api">APIs</a> ·
  <a href="#architecture">Arquitetura</a> ·
  <a href="#run">Como rodar</a> ·
  <a href="#alerts">Alertas</a> ·
  <a href="#cases">Casos</a> ·
  <a href="#tracker">Data Tracker</a> ·
  <a href="#faq">Perguntas</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="Status dos testes no GitHub Actions" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Quem procura monitoramento de concorrentes na Amazon costuma querer umas respostas diretas. Alguém baixou o preço. Você perdeu a oferta em destaque, a linha que o pessoal chama de Buy Box. Apareceu outro vendedor no ASIN. O ranking de mais vendidos piorou. As avaliações de 1 e 2 estrelas subiram de repente.

Apontar um vigia genérico de página para a URL de um produto da Amazon não serve bem para isso. Uma ferramenta como o [changedetection.io](https://github.com/dgtlmoon/changedetection.io) olha HTML. Proxy, seletor e bloqueio ficam com você, e mesmo assim pode quebrar quando o layout mudar. O alerta só diz que a página mudou. Pode ser um carrossel, uma fileira de recomendação ou o texto de entrega de outro CEP.

Este repositório vai por outro caminho. Ele usa a API da [Pangolinfo](https://www.pangolinfo.com/) para trazer, por ASIN, preço, preço riscado, estoque, estrelas, vendedor, ranking de mais vendidos, ofertas de outros vendedores e avaliações. De tempos em tempos busca esses campos dos alvos configurados, guarda e compara com o snapshot anterior. Quando um campo muda, escreve um resumo curto, manda um alerta nos canais que você ligou e acrescenta uma sugestão inicial do que fazer com aquele tipo de mudança. Não baixa o HTML da Amazon. Você roda por conta própria. Não é um produto hospedado e não substitui o [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide).

<p align="center">
  <img alt="Esquema de uma checagem de concorrentes na Amazon. Uma lista com ASIN de exemplo, código de site, CEP e nome do vendedor vai para scrapeapi.pangolinfo.com. A API estruturada devolve JSON de preço, estrelas, vendedor, ranking, ofertas de outros vendedores e avaliações. O monitor compara com o snapshot anterior, escreve um resumo curto, manda um alerta nos canais ligados e acrescenta um próximo passo. Sem mudança, nada é enviado. O rodapé diz que o HTML da Amazon não é baixado." src="assets/hero.png" width="100%">
</p>

## Por que não vigiar a página {#why}

Jogar a URL de um produto da Amazon num vigia de página parece rápido. Manter isso honesto é o que demora.

A página do produto é uma vitrine renderizada, não um registro estável. O texto de entrega segue o CEP. Cupom, carrossel e recomendação mudam mesmo quando a oferta que importa não mexeu. Quando a Amazon reorganiza a marcação, o seletor é você quem conserta, e pode não aguentar. Outros vendedores são linhas: condição, preço, entrega, quem envia, quem vende e se aquela linha é a oferta em destaque. Um diff da página inteira não entrega essas linhas.

A [visão geral da API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) descreve o outro formato. Você manda um ASIN, uma palavra-chave ou uma URL de produto e recebe JSON estruturado. A mesma página diz que a Pangolinfo cuida de proxy, acesso à página, CEP e parsing. Quem escolhe o ASIN e lê o resultado é você. Se o HTML mudar, o pedido continua `amzProductDetail`, e os outros vendedores continuam no endpoint de follow seller.

Nas três coisas que o vendedor pergunta, a diferença é essa:

- **Trabalho.** Cada checagem é uma chamada JSON documentada. Detalhe do produto e follow seller estão listados a 1 crédito cada no JSON. Você não baixa o documento inteiro do produto para tirar o preço de um seletor CSS de novo. Outro concorrente é outro ASIN no mesmo formato de pedido.
- **O que quebra.** A resposta traz `code`, `message` e `pointCost`. `9204` quer dizer que o ASIN não existe naquele marketplace. Tentar de novo no escuro não resolve. `9206` quer dizer que o ASIN redirecionou. Este programa não segue o destino sozinho. `9200` é timeout e é tentado mais uma vez. Um alerta verde de «a página mudou» não separa esses casos, e uma página de bloqueio pode parecer mudança de conteúdo.
- **Até onde vai.** As referências de detalhe, follow seller, palavra-chave e mais vendidos documentam os mesmos 13 códigos de marketplace, de `amz_us` e `amz_uk` até `amz_jp`, `amz_de`, `amz_es` e `amz_br`. A [API assíncrona](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) é o caminho documentado de callback para muita concorrência. O índice da documentação descreve isso para cargas com mais de 100 pedidos simultâneos por conta. Este repositório faz as chamadas síncronas, o tamanho certo para uma lista agendada. Não é aquela frota hospedada.

<p align="center">
  <img alt="Comparação entre um vigia genérico de HTML e este monitor por ASIN. A coluna de HTML aponta para a URL do produto e reage a marcação, banners e layout. Seletores e proxies ficam com você. A coluna da API aponta para um ASIN mais um código de site e compara preço, estoque, vendedor, ranking e linhas de outros vendedores, inclusive isFeatured. Depois de uma mudança, o HTML entrega um hash se você ligou um alerta. Este monitor entrega um resumo, os campos que mudaram e um próximo passo. Não há nota de velocidade nem percentual de disponibilidade." src="assets/comparison.png" width="100%">
</p>

## O que é este repo {#scope}

É a implementação de referência aberta: lista, API oficial, snapshots em SQLite e JSON, diff por campo, alertas nos canais que você configurar e uma GitHub Action. Licença MIT. Roda na sua máquina ou no Actions.

Não é um produto hospedado e não substitui o AMZ Data Tracker. Listas compartilhadas, histórico de tarefas, gráficos e exportação para Excel ou JSON ficam nesse produto. A documentação de cobrança em inglês descreve os planos como compartilhados pela Scraper API e pelo AMZ Data Tracker. Quando este README foi escrito, não havia um guia de início em inglês para o Tracker. Os links abaixo são os guias em chinês que abriram.

Você precisa de um token da Pangolinfo. O console é [tool.pangolinfo.com](https://tool.pangolinfo.com/). O token também sai de `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. O guia de autenticação descreve isso como uma credencial Bearer de longa duração. As [regras de cobrança](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) documentam um plano Free de 60 créditos. O JSON de detalhe e o follow seller estão documentados a 1 crédito por pedido, então um par bem-sucedido são 2 créditos antes de avaliações, palavra-chave ou mais vendidos opcionais. Confira com o `pointCost` da resposta. O preço dos planos fica na página de cobrança para este README não congelar uma tabela que vai envelhecer.

## Comparação {#compare}

| | Vigia de página HTML | Este monitor |
| --- | --- | --- |
| O que você configura | Uma URL e, muitas vezes, um seletor CSS ou um passo de navegador | Um ASIN, um código `site` documentado e um CEP opcional |
| O que o alerta significa | A marcação vigiada mudou | Um campo documentado mudou: preço, preço riscado, estoque, estrelas, contagem de avaliações, vendedor, ranking, ofertas de outros vendedores, mistura de reviews |
| Parsing e proxies | Ficam com você, e o seletor ainda pode quebrar | Ficam com a Pangolinfo, como a visão geral descreve. Você escolhe os alvos e lê o alerta |
| Buy Box | O texto que o seu seletor ainda acerta | `isFeatured` numa linha de follow seller. Vendedor costuma chamar essa linha de Buy Box |
| O próximo ASIN | Outro adaptador de página | O mesmo `parserName` e o mesmo endpoint |
| A falha que dá para separar | Timeout ou mudança de hash, inclusive página de bloqueio | Valores `code` como `9200`, `9204` e `9206` |
| Depois de uma mudança | A notificação que você mesmo encaixou | Um resumo, os campos que mudaram e uma sugestão, nos canais que você ligou |
| Histórico, gráficos, exportação de time | O que você construir | AMZ Data Tracker para o fluxo hospedado. Este repo guarda os snapshots das execuções que você roda |

## APIs e campos {#api}

URL base: `https://scrapeapi.pangolinfo.com`. Cabeçalho: `Authorization: Bearer <token>` e `Content-Type: application/json`.

| Tarefa | Pedido | Parser | Créditos JSON documentados |
| --- | --- | --- | --- |
| Detalhe do produto | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Outros vendedores | `POST /api/v1/scrape/follow-seller` | `parserType` de exemplo na resposta: `amzFollowSeller` | 1 |
| Avaliações, desligadas por padrão | `POST /api/v1/scrape` | `amzReviewV2` | 5 na visão geral; a página de reviews também fala em 5 por página quando `pageCount` está definido |
| Palavra-chave, desligada por padrão | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Mais vendidos, desligado por padrão | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

O detalhe é chamado com `format: "json"`. Passe `site` mais `content` (o ASIN), ou passe a sua `url`. `bizContext.zipcode` é opcional e precisa bater com o marketplace. A referência lista CEPs de exemplo como `10041` (EUA), `W1S 3AS` (Reino Unido), `80331` (Alemanha), `100-0004` (Japão), `28001` (Espanha) e `03001-000` (Brasil). São exemplos da documentação, não uma lista fechada.

Follow seller manda `bizContext.asin` e `site` ou uma `url` do site. Este programa usa `site`, a menos que você defina `follow_seller_url`. Ele não manda uma URL `/dp/` para esse endpoint.

Códigos de marketplace documentados para detalhe, follow seller, palavra-chave e mais vendidos: `amz_us`, `amz_de`, `amz_uk`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`.

Campos do detalhe que este programa guarda, quando a resposta traz: `asin`, `title`, `price`, `strikethroughPrice` (`key`, `value`, `tip` opcional), `star`, `rating`, `brand`, `seller` (`name`, `id`, `link`, `hasLink`), `shipper`, `delivery.deliveryTime`, `delivery.fastestDelivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution` (`star`, `percentage`), `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems` (`link`, `text`). `bestSellersRankItems` está no exemplo oficial de resposta, ao lado da string `bestSellersRank`.

Linhas de follow seller: `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured`. A documentação diz que `isFeatured` pode ser omitido quando a linha não é a oferta em destaque. Vendedor chama essa oferta de Buy Box. O nome do campo neste repo continua `isFeatured`.

Das avaliações ficam `reviewId`, `star`, `title`, `date` e `purchased`. Texto, nome do autor e avatar ficam de fora de propósito.

`9204` e `9206` são registrados e não são tentados de novo. Uma seção que falhou não é comparada como se o anúncio tivesse esvaziado. `9200` e uma conexão caída são tentados mais uma vez. `1004` (token) e `2001` (créditos), junto com os outros códigos de conta no cliente, param a execução.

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

`B0EXAMPLE1` é um id de fixture deste repo, não um ASIN à venda. O curl do guia de detalhe usa uma URL no formato `/dp/`. As duas formas estão documentadas. Palavra-chave e mais vendidos: [busca por palavra-chave](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search), [mais vendidos](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers). Uma checagem de palavra-chave ou de mais vendidos aqui cobre só a página que uma chamada devolve. Não percorre `nextPage`.

## Arquitetura {#architecture}

<p align="center">
  <img alt="Arquitetura da implementação de referência. Uma lista JSON entra num runner que pula alvos de exemplo e a falta de chave de API. O cliente envia um token Bearer para scrapeapi.pangolinfo.com. Os parsers são amzProductDetail, o endpoint de follow seller, amzReviewV2, amzKeyword e amzBestSellers. Os snapshots vão para SQLite e JSON. O diff gera um relatório em texto e alertas por webhook, e-mail, Feishu ou WeCom, com resumo e próximo passo." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Fluxo de uma passada agendada. Carregar a lista e pular alvos de exemplo. Sem a chave, sair com código 0 e sem pedido. Buscar detalhe e follow seller, com avaliações opcionais. Gravar SQLite e JSON. Se um campo mudou, enviar resumo e próximo passo nos canais ligados. 9204 e 9206 não são tentados de novo, 9200 é tentado uma vez, e 1004 ou 2001 param a execução." src="assets/flowchart.png" width="100%">
</p>

## Como rodar {#run}

Python 3.11 ou mais novo. No caminho padrão não há pacote de terceiros. Apprise só é importado se você ligar esse canal.

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` compara os fixtures rotulados e imprime o mesmo tipo de resumo e de próximo passo que um alerta levaria. Não chama a API e não manda e-mail, chat nem webhook.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Coloque o token no .env. No watchlist.json, ASINs reais e example em false.
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

Se `PANGOLINFO_API_KEY` estiver vazio, `run` sai com código 0 e não chama a API. Alvos com `"example": true` são pulados do mesmo jeito, então o exemplo que vem no repo não gasta crédito sem querer. `--allow-examples` tira essa trava e pode gerar um `9204` cobrado num ASIN falso.

Para comparar dois snapshots que você já tem:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json
```

Testes:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Instalação opcional: `pip install -e .` e depois `amazon-competitor-monitor demo`. Apprise só se quiser esse canal: `pip install -e '.[apprise]'`.

## Lista

O formato está em `config/watchlist.example.json`. Segredo não entra nesse arquivo. O carregador recusa `api_key`, `webhook_url`, senha de SMTP e as URLs dos bots de chat. Isso fica no ambiente. Veja `.env.example`.

Cada alvo tem `id`, `asin` (10 letras ou dígitos), `site`, `zipcode` opcional, `our_seller` opcional (comparado com `soldBy` e com o nome do vendedor no detalhe) e chaves para detalhe, follow seller, avaliações, palavra-chave e mais vendidos. Avaliações começam desligadas. `page_count` vai de 1 a 10. `filter_by_star` aceita os valores documentados, inclusive `critical` e `one_star`. Palavra-chave e mais vendidos precisam de `content` ou de uma `url` que você passe quando estiverem ligados.

Dois limiares ficam ao lado dos alvos:

- `negative_review_percentage_points` (padrão 5): alta da fatia de 1 ou 2 estrelas em `ratingDistribution`.
- `new_critical_reviews` (padrão 2): essa quantidade de ids de review novos cujo texto `star` lê como 2 ou menos.

Os snapshots ficam em `data/monitor.sqlite3` e `data/snapshots/`. `data/` está no gitignore. O primeiro snapshot que dá certo é a base. Não há com o que comparar, então não há alerta.

## Alertas {#alerts}

Uma mudança é um campo documentado que se move entre dois snapshots bem-sucedidos. O alerta diz qual ASIN estava sendo visto, quais campos mudaram, um resumo curto e uma sugestão inicial para aquele tipo de mudança.

A sugestão existe para você decidir o que olhar em seguida: a oferta em destaque que você perdeu, uma queda de preço do concorrente, um vendedor novo, um ranking pior, um salto de avaliações baixas, uma mudança no texto de estoque e os outros tipos que o diff já emite. É um primeiro olhar. Não é um julgamento de política da Amazon e não promete que igualar o preço ou responder uma avaliação vá funcionar.

Sem mudança, nada é enviado. `demo` nunca envia. Os testes usam transportes falsos e fixtures rotulados. A GitHub Action não envia a menos que você adicione secrets, e ainda sai com código 0 sem chamar a API quando falta a chave ou `config/watchlist.json`.

Dá para ligar um canal ou vários ao mesmo tempo. Os segredos ficam no ambiente ou nos secrets do GitHub Actions, não no repositório.

Se `config/notify.json` não existir, um canal liga quando as variáveis dele estão preenchidas. `WEBHOOK_URL` sozinha continua valendo, como no webhook único de antes. Copie `config/notify.example.json` para `config/notify.json` quando quiser uma lista explícita. Nesse arquivo, `enabled: false` fica desligado mesmo se a variável de ambiente tiver valor. O arquivo nomeia as variáveis (`url_env`, `password_env` e as outras). Ele não guarda o segredo. Uma URL ou senha crua no arquivo é recusada.

| Canal | O que você define | O que sai |
| --- | --- | --- |
| Webhook | `WEBHOOK_URL` | JSON. `text` é texto corrido, então um incoming webhook do Slack consegue mostrar. `changes` é a lista plana de campos. `alerts` agrupa cada ASIN com `watched`, `fields`, `summary` e `suggestions` para um CRM ou o seu próprio endpoint. |
| E-mail | `SMTP_HOST`, `SMTP_FROM`, `SMTP_TO`. Em geral também `SMTP_USERNAME` e `SMTP_PASSWORD` | O mesmo texto. A porta padrão é 587 com STARTTLS. Para TLS implícito, muitas vezes a porta 465, use `SMTP_SSL=true` e `SMTP_STARTTLS=false`. Um SMTP pela metade interrompe a execução antes de qualquer busca. |
| Feishu ou Lark | `FEISHU_WEBHOOK_URL` | Texto de bot personalizado. `FEISHU_WEBHOOK_SECRET` opcional se o bot confere assinatura. `FEISHU_KEYWORD` opcional se o bot exige uma palavra no texto. Feishu e Lark usam a mesma carga. Cole a URL de hook que o bot entregou. Em `notify.json` o tipo `lark` é um alias de `feishu`, e `wechat_work` é um alias de `wecom`. |
| WeCom (企业微信) | `WECOM_WEBHOOK_URL` | Texto do bot de grupo. `WECOM_MENTIONED` opcional é uma lista de userid separada por vírgula, ou `@all`. Deixe vazio se não quiser chamar a sala. |
| Apprise | `APPRISE_URLS` | Saída opcional para Discord, Telegram, Microsoft Teams, PagerDuty e outras URLs que o Apprise já aceita. Instale com `pip install 'amazon-competitor-monitor[apprise]'`. Se ficar sem valor, a execução padrão não importa o Apprise. |

WeChat pessoal não é um canal deste repo. Não há aqui uma API oficial de WeChat pessoal nem de conta oficial. Os caminhos realistas são um bot de grupo do WeCom, o webhook genérico apontando para uma ponte que você já rode, ou uma URL do Apprise que você mesmo configure.

O texto de chat é encurtado se fosse estourar o limite do bot. O texto do WeCom fica dentro de 2048 bytes. O relatório na saída padrão e o JSON do webhook guardam o alerta inteiro.

Se um canal falha, os outros ainda são tentados. Depois o processo sai com código diferente de zero. O snapshot já foi gravado, então essa mesma mudança não é detectada de novo na próxima execução. Consertar o canal não faz o alerta ser reenviado sozinho.

Dá para acrescentar outro canal sem reescrever o diff. Coloque no `PYTHONPATH` um módulo que se registra sozinho e nomeie em `NOTIFY_PLUGINS` (separado por vírgula). A CLI importa esses módulos antes de montar a lista de canais.

```python
from amazon_competitor_monitor.notify import register_channel

class CrmChannel:
    name = "crm"

    def __init__(self, token: str):
        self.token = token

    def send(self, message):
        body = message.text()
        payload = message.to_payload()
        # Manda payload para o CRM que você opera. Não registre o token.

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

O texto do alerta fica em inglês, igual ao relatório da linha de comando. Cada README explica o uso no próprio idioma e não traduz cada mensagem seis vezes.

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) roda os testes unitários. Não chama a API e não manda alerta.

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) está agendado para 06:00 UTC e pode ser disparado à mão. Sai com código 0 sem chamar a API quando o secret `PANGOLINFO_API_KEY` falta, e quando `config/watchlist.json` falta. Adicione o secret e deixe uma lista de verdade no runner. O arquivo de exemplo no git continua com `example: true` e não é o arquivo que a Action carrega.

Secrets opcionais, vazios por padrão: `WEBHOOK_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`, `SMTP_STARTTLS`, `SMTP_SSL`, `FEISHU_WEBHOOK_URL`, `FEISHU_WEBHOOK_SECRET`, `FEISHU_KEYWORD`, `WECOM_WEBHOOK_URL`, `WECOM_MENTIONED`, `APPRISE_URLS`, `NOTIFY_PLUGINS`. O Apprise é instalado no job só quando `APPRISE_URLS` está definido. Um secret vazio deixa aquele canal desligado.

## Casos {#cases}

Cada figura abaixo é um **fixture de exemplo** em [`examples/fixtures`](examples/fixtures/cases). Nomes de vendedor e ASINs como `B0EXAMPLE1` foram inventados para os testes do diff. Não são anúncios ao vivo nem números de desempenho.

### A oferta em destaque vai para outro vendedor

<p align="center">
  <img alt="Antes e depois de um anúncio de exemplo nos EUA. Antes, Northline Home é a oferta em destaque a US$ 29,99. Depois, Harbor Goods fica em destaque a US$ 24,99 e Northline Home continua listada a US$ 29,99. A nota diz para comparar preço e entrega com a oferta que agora está em destaque e decidir se iguala, muda o envio ou deixa quieto. Fixture, não um anúncio real." src="assets/case-featured-offer.png" width="100%">
</p>

**O que é vigiado.** O seu nome de vendedor no ASIN, `seller` e `price` do detalhe, e as linhas de follow seller, principalmente `isFeatured`, `soldBy` e `price`.

**API e repositórios.** Detalhe do produto (`amzProductDetail`) e [Follow Seller](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI). Código relacionado: [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) e [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**O que o exemplo mostra.** Em `amz_us`, a linha em destaque passa de Northline Home a US$ 29,99 para Harbor Goods a US$ 24,99. Northline Home continua na lista de ofertas a US$ 29,99. O vendedor e o preço do detalhe acompanham a oferta em destaque.

**O que um vendedor pode olhar depois.** Compare o seu preço, a entrega e o histórico de vendedor com a linha que agora tem `isFeatured`. Depois decida se iguala o preço, muda o envio ou deixa. Igualar não garante que a oferta em destaque volte. Não existe um campo Buy Box separado. O sinal em que dá para ramificar é `isFeatured`. Defina `our_seller` se quiser que o alerta fale de uma perda, e não de uma troca genérica de vendedor.

### Um concorrente corta o preço

<p align="center">
  <img alt="Antes e depois de um anúncio de exemplo em amz_uk. Thames Lighting continua como vendedor em destaque enquanto o preço cai de £ 34,99 para £ 27,50 e um List Price de £ 39,99 aparece em strikethroughPrice. Fixture, não um resultado ao vivo." src="assets/case-price-drop.png" width="100%">
</p>

**O que é vigiado.** `price` e `strikethroughPrice` no detalhe, mais a linha de follow seller do mesmo vendedor, para ver se o preço da oferta anda junto com o anúncio.

**API e repositórios.** `amzProductDetail`. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api). [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) se um agente precisar chamar o mesmo parser de detalhe via MCP.

**O que o exemplo mostra.** Em `amz_uk`, Thames Lighting continua em destaque. O preço cai de £ 34,99 para £ 27,50. `strikethroughPrice` sai de vazio para `List Price £39.99`. A chave `List Price` é o rótulo em inglês na descrição do campo. A documentação também cita UVP e Statt.

**O que um vendedor pode olhar depois.** Veja se a queda é a oferta em destaque, uma mudança de preço riscado ou uma única linha de outro vendedor. Decida se segura, iguala ou espera a próxima execução. Não descreva a diferença como desconto antes de ler `strikethroughPrice` ao lado do preço atual.

### Aparece outro vendedor

<p align="center">
  <img alt="Antes e depois de um anúncio de exemplo em amz_de. Antes só existe Beispiel Handel a 24,99 euros, em destaque. Depois aparece Nordlicht Markt a 21,99 euros, condição New, e não está em destaque. Fixture." src="assets/case-new-seller.png" width="100%">
</p>

**O que é vigiado.** O conjunto de identidades (`soldBy`, `options`, `shipsFrom`) e o `price` de cada linha.

**API e repositórios.** API de Follow Seller. [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**O que o exemplo mostra.** Em `amz_de`, Beispiel Handel continua em destaque a 24,99 euros. Nordlicht Markt aparece a 21,99 euros, condição New, e não está em destaque.

**O que um vendedor pode olhar depois.** Leia o preço, a condição e o envio dessa linha. Uma oferta mais barata pode ficar no ASIN sem levar `isFeatured`. Decida pela linha, não só pelo fato de um vendedor novo ter aparecido.

### O ranking de mais vendidos piora

<p align="center">
  <img alt="Antes e depois de um anúncio de exemplo em amz_jp. bestSellersRankItems sai da posição 1.240 em Electronics para a 4.890. O preço continua 2.480 ienes e o vendedor não muda. Um número de ranking maior é um ranking pior. Fixture." src="assets/case-bsr.png" width="100%">
</p>

**O que é vigiado.** `bestSellersRankItems[].text` (e `bestSellersRank` quando a lista de itens não existe). O texto de ranking numa resposta real é o que o parser devolve para aquele marketplace. Este fixture usa um texto de exemplo em inglês.

**API e repositórios.** `amzProductDetail`. `amzBestSellers` opcional se você também quiser o lugar do ASIN numa página de mais vendidos que você nomear. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api), [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp).

**O que o exemplo mostra.** Em `amz_jp`, a linha de Electronics vai de #1.240 para #4.890. Um número maior é um ranking pior. No fixture o preço e o vendedor não mudam, então o alerta vem do ranking, não de um corte de preço.

**O que um vendedor pode olhar depois.** Confirme a categoria em `bestSellersRankItems` e olhe preço e avaliações recentes antes de mexer em anúncio pago. Este snapshot não diz por que o ranking se moveu. Mantenha o CEP estável entre execuções que você for comparar, porque o texto de entrega depende dele.

### Avaliações negativas sobem

<p align="center">
  <img alt="Antes e depois de um anúncio de exemplo em amz_es. As estrelas vão de 4,5 para 4,2, a fatia de 1 estrela em ratingDistribution vai de 4 por cento para 11 por cento, e aparecem dois ids de exemplo, REXAMPLE001 e REXAMPLE002, com 1,0 e 2,0 estrelas. Fixture, não avaliações reais." src="assets/case-reviews.png" width="100%">
</p>

**O que é vigiado.** `ratingDistribution` no detalhe, as strings `star` e `rating` e, quando as avaliações estão ligadas, os `reviewId` novos de `amzReviewV2`.

**API e repositórios.** O detalhe para a distribuição. [Amazon Review API](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`) para as linhas. [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) e [voc-insight](https://github.com/pangolinfo/voc-insight) quando o passo seguinte é voz do cliente, e não mais um diff de preço.

**O que o exemplo mostra.** Em `amz_es`, a fatia de 1 estrela sobe de 4% para 11% (o alerta padrão é uma alta de 5 pontos ou mais). As estrelas vão de 4,5 para 4,2. A contagem vai de (320) para (328). Duas avaliações novas do fixture, `REXAMPLE001` e `REXAMPLE002`, leem como 1 e 2 estrelas. Os títulos são placeholder.

**O que um vendedor pode olhar depois.** Leia essas avaliações de 1 e 2 estrelas antes de reescrever o anúncio ou responder em público. O salto da distribuição aparece mesmo com a chamada de reviews desligada. Ligar a chamada acrescenta ids, títulos e datas, no custo de crédito documentado. A sugestão não é um julgamento de política e não significa que uma avaliação será removida.

As mesmas cinco checagens usam `site` `amz_br` e um CEP como `03001-000` quando a loja é a amazon.com.br. Os nomes dos campos não mudam por marketplace.

## Saída de exemplo

<p align="center">
  <img alt="Terminal do comando python -m amazon_competitor_monitor demo. O relatório está marcado como fixture de exemplo, não como resultado ao vivo da Amazon. Cinco ASINs de exemplo: movimento da oferta em destaque em amz_us, queda de preço em amz_uk, outro vendedor novo em amz_de, ranking pior em amz_jp e alta da fatia de 1 estrela em amz_es. Cada mudança tem uma linha Next com um passo sugerido. Nada foi enviado." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Cartões de resumo do mesmo comando demo, marcados como fixture. Cinco ASINs de exemplo mostram uma troca de oferta em destaque, uma queda de preço no Reino Unido com preço de lista novo, um vendedor novo na Alemanha, um ranking pior em Electronics e uma alta da fatia de 1 estrela mais dois ids de avaliação baixa." src="assets/screenshot-report.png" width="100%">
</p>

O texto está em [`examples/sample-report.md`](examples/sample-report.md). Para gerar de novo:

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## Data Tracker {#tracker}

| | Este repositório | AMZ Data Tracker |
| --- | --- | --- |
| O que é | Um runner aberto que você executa | Um produto hospedado na conta Pangolinfo |
| O que você recebe | Lista, coleta agendada, snapshots, diff por campo, alertas no seu e-mail, no seu chat ou no seu webhook | Objetos de acompanhamento, tarefas, histórico, exportação |
| Gráficos e um espaço de time | Você monta em cima dos arquivos de snapshot se precisar | Parte do produto. O guia em chinês descreve exportação para Excel e JSON, e o histórico na página de detalhe |
| Créditos | `pointCost` da Scraper API | A FAQ do Tracker documenta 1,5 crédito por página |

Guias que abriram quando este arquivo foi escrito:

- [Guia de início](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [Objetos de acompanhamento](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [Tarefas](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [Perguntas frequentes](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [Planos em inglês compartilhados pela API e pelo Tracker](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) e a [página de skills em chinês](https://docs.pangolinfo.com/cn-help-center/skills)

## Perguntas {#faq}

<details>
<summary>O que é monitoramento de concorrentes na Amazon com a Pangolinfo?</summary>

<p>É uma checagem agendada de ASINs da concorrência por campos estruturados: preço, preço riscado, estoque, estrelas, vendedor, ranking de mais vendidos, ofertas de outros vendedores e avaliações. A Pangolinfo devolve esses campos em JSON a partir de um ASIN. Este repositório guarda, compara com o snapshot anterior, resume o que mudou, manda um alerta e acrescenta um próximo passo.</p>
</details>

<details>
<summary>Por que não usar o changedetection.io ou outro detector de mudança de página?</summary>

<p>Essas ferramentas olham uma página. Pergunta de concorrência é sobre oferta e campo. Um diff de página mistura layout, anúncio e a entrega de um CEP com o preço, e não entrega linhas de outros vendedores nem <code>isFeatured</code>. Proxy e seletor também ficam com você, e o seletor ainda pode quebrar. Aqui a lista é de ASIN, e o parsing fica na API.</p>
</details>

<details>
<summary>Devo colar a URL de um produto da Amazon num vigia de página?</summary>

<p>Não. Deixe URL de produto da Amazon fora de vigia de HTML. Coloque o ASIN e o código <code>site</code> nesta lista. Se você já tem uma URL de produto, a API de detalhe aceita isso como <code>url</code> do pedido. Este programa continua sem baixar esse HTML.</p>
</details>

<details>
<summary>Qual é a diferença de eu mesmo baixar o HTML da Amazon?</summary>

<p>Se você mesmo baixa o HTML, proxy, bloqueio, sessão de CEP e um parser que quebra quando a marcação muda ficam com você. Esse trabalho é seu, e mesmo assim pode não segurar. O cliente oficial manda um token Bearer para <code>https://scrapeapi.pangolinfo.com</code> e lê JSON documentado. A visão geral diz que proxy, acesso à página, CEP e parsing ficam daquele lado.</p>
</details>

<details>
<summary>Quais endpoints este repo chama?</summary>

<p><code>POST /api/v1/scrape</code> com <code>amzProductDetail</code> e, se você ligar, <code>amzReviewV2</code>, <code>amzKeyword</code> e <code>amzBestSellers</code>. Outros vendedores usam <code>POST /api/v1/scrape/follow-seller</code>. Avaliações, palavra-chave e mais vendidos ficam desligados até você ativar. As páginas de referência estão na seção de endpoints.</p>
</details>

<details>
<summary>Como o alerta chega até mim?</summary>

<p>Ligue um ou mais entre webhook, e-mail, Feishu ou Lark, WeCom, ou uma URL opcional do Apprise. Veja a seção Alertas. O texto diz o que estava sendo visto, quais campos mudaram, um resumo curto e uma sugestão. Sem mudança nada sai, e <code>demo</code> não envia. URL e senha ficam no ambiente, não no git.</p>
</details>

<details>
<summary>Dá para mandar no WeChat pessoal?</summary>

<p>Não por uma API oficial de WeChat pessoal ou de conta oficial. Este repo pode mandar para um bot de grupo do WeCom, para um webhook genérico que você já rode, ou para uma URL do Apprise que você configure. Esses são os caminhos realistas.</p>
</details>

<details>
<summary>A sugestão quer dizer que a Amazon vai fazer alguma coisa?</summary>

<p>Não. Uma sugestão é um primeiro olhar para quem está vendo o ASIN: comparar a oferta em destaque, decidir se segura ou iguala um preço, ler as avaliações baixas novas antes de responder em público. Não é política oficial e não promete o resultado.</p>
</details>

<details>
<summary>Como isso aguenta mais do que um punhado de ASINs?</summary>

<p>Cada ASIN a mais é o mesmo pedido, não um seletor novo. Os créditos somam nas tarifas documentadas por chamada, e o que se confere é o <code>pointCost</code>. Este runner é síncrono e sequencial, o que cabe numa Action diária. A API assíncrona é o caminho documentado quando você precisa de callback e de mais concorrência. O AMZ Data Tracker é o lugar hospedado para uma lista compartilhada grande.</p>
</details>

<details>
<summary>Qual é a diferença entre este repo no GitHub e o AMZ Data Tracker?</summary>

<p>Este repo é o runner de referência aberto. O Tracker é o produto de objetos de acompanhamento, tarefas agendadas, histórico e exportação. Use o repo para ver a API e o diff, ou para rodar o seu próprio job e avisar o seu e-mail ou o seu chat. Use o Tracker quando o time precisa do espaço de trabalho.</p>
</details>

<details>
<summary>Como eu rodo localmente?</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> não precisa de chave e não envia nada. Para uma execução de verdade, copie <code>.env.example</code> e <code>config/watchlist.example.json</code>, coloque o token, troque os ASINs e ponha <code>example</code> em false. Acrescente variáveis de canal só para os alertas que você quer.</p>
</details>

<details>
<summary>O que acontece no GitHub Actions se eu ainda não coloquei uma chave de API?</summary>

<p>O fluxo de monitor escreve que o secret está faltando e sai com código 0. Não chama a API e não manda aviso. O mesmo acontece se <code>config/watchlist.json</code> não existe. O fluxo de testes não precisa de chave.</p>
</details>

<details>
<summary>Como eu vejo que a Buy Box mudou?</summary>

<p>Olhe <code>isFeatured</code> nas linhas de follow seller e o <code>seller</code> do detalhe ao lado. Defina <code>our_seller</code> com o seu nome de vendedor se quiser que o alerta fale de perda da oferta em destaque. Na resposta documentada não existe um campo buy box separado.</p>
</details>

<details>
<summary>Dá para monitorar a amazon.com.br, a amazon.com e outros marketplaces?</summary>

<p>Sim, com os códigos <code>site</code> documentados: <code>amz_us</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_es</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_mx</code>, <code>amz_sa</code>, <code>amz_ae</code>, <code>amz_br</code>. Passe um CEP que combine com o marketplace quando precisar de um texto de entrega estável. O host da loja (amazon.com.br, amazon.com e as outras) é como o vendedor fala do mercado. O campo do pedido é <code>site</code>, a menos que você passe a sua própria <code>url</code>.</p>
</details>

<details>
<summary>Onde ficam os gráficos históricos e a exportação para Excel?</summary>

<p>No AMZ Data Tracker. Este runner guarda snapshots SQLite e JSON dos jobs que você roda. Não desenha gráfico e não traz um exportador de planilha.</p>
</details>

## Projetos relacionados

| Projeto | O que é |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Exemplos oficiais e o parser aberto de página de palavra-chave ao lado da API hospedada |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Exemplos da API de follow seller |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Servidor MCP para pesquisa de avaliações da Amazon |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Ponte MCP para as ferramentas de Amazon da Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Skill de voz do cliente em cima da coleta de reviews |
| [pangolinfo.com](https://www.pangolinfo.com) | Site do produto |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | Referência da API |
| [Documentação para agentes](https://docs.pangolinfo.com/llms.txt) | Índice da documentação oficial |

## Licença

[MIT](LICENSE). Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

Os fixtures de exemplo e as capturas neste repositório são gerados a partir desses fixtures. Não são resultados ao vivo do marketplace.
