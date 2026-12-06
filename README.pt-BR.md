<!--
monitoramento de concorrentes Amazon, rastreamento de preço, Buy Box, vendedores, ranking de mais vendidos, avaliações negativas, API estruturada em vez de vigiar HTML, Pangolinfo, lista de ASIN, amazon.com.br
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

<p align="center">Acompanhe ASINs por preço, oferta em destaque, outros vendedores, ranking e avaliações, na API estruturada oficial da Pangolinfo.</p>

<p align="center">
  <a href="#why">Por que não vigiar a página</a> ·
  <a href="#scope">O que é este repo</a> ·
  <a href="#compare">Comparação</a> ·
  <a href="#api">APIs e campos</a> ·
  <a href="#architecture">Arquitetura</a> ·
  <a href="#run">Como rodar</a> ·
  <a href="#cases">Casos</a> ·
  <a href="#tracker">Data Tracker</a> ·
  <a href="#faq">Perguntas</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/license-MIT-2B4BD3"></a>
  <a href="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml"><img alt="Status dos testes no GitHub Actions" src="https://github.com/pangolinfo/amazon-competitor-monitor/actions/workflows/test.yml/badge.svg"></a>
</p>

Quem pesquisa monitoramento de concorrentes na Amazon costuma querer resposta para poucas perguntas. O concorrente baixou o preço? A Buy Box mudou de mão? Entrou vendedor novo no mesmo ASIN? O ranking piorou? As avaliações de 1 e 2 estrelas dispararam?

Um detector genérico de mudança de site, como o [changedetection.io](https://github.com/dgtlmoon/changedetection.io), olha HTML. A URL, o proxy e o seletor ficam com você, e o alerta quer dizer que a página mudou. Pode ter mudado um carrossel, um bloco de recomendados ou o prazo de entrega de outro CEP. A [Pangolinfo](https://www.pangolinfo.com) devolve, para um ASIN, preço, preço riscado, estoque, estrelas, vendedor, BSR, ofertas de outros vendedores e avaliações em JSON. Este repositório guarda esses campos e compara um snapshot com o anterior.

<p align="center">
  <img alt="Diagrama do monitoramento de concorrentes na Amazon. Uma lista de ASINs e códigos de site vai para scrapeapi.pangolinfo.com. A API estruturada devolve JSON com preço, estrelas, vendedor, ranking e ofertas de outros vendedores. Esses campos viram snapshot, diff e webhook. O rodapé diz que o monitor não baixa o HTML da Amazon." src="assets/hero.png" width="100%">
</p>

## Por que não vigiar a página {#why}

Colocar a URL do produto da Amazon num vigia de página parece rápido no primeiro dia e vira manutenção depois.

A ficha não é um registro estável. O texto de entrega depende do CEP. Cupom e recomendação mudam sem a oferta que importa mudar. Quando a Amazon mexe no HTML, o seletor é seu para consertar. Outros vendedores são linhas: condição, preço, entrega, quem envia, quem vende e se aquela linha é a oferta em destaque. Um diff da página inteira não entrega essas linhas.

A [visão geral da API](https://docs.pangolinfo.com/en-api-reference/amazonApi/overview) descreve o outro caminho: você manda um ASIN, uma palavra-chave ou uma URL de produto e recebe JSON estruturado. A mesma página diz que a Pangolinfo cuida de proxy, acesso à página, CEP e parsing. O pedido continua `amzProductDetail`, ou o endpoint de follow seller, quando o layout muda.

A diferença nas três perguntas que o vendedor faz:

- **Eficiência.** Cada checagem é uma chamada JSON documentada. Detalhe do produto e follow seller estão a 1 crédito cada no JSON. Você não baixa a ficha inteira para tirar o preço de um seletor CSS. Mais um concorrente é mais um ASIN no mesmo formato de pedido.
- **Confiabilidade.** A resposta traz `code`, `message` e `pointCost`. `9204` significa que o ASIN não existe naquele marketplace e não deve ser tentado de novo no escuro. `9206` significa redirecionamento; este programa não busca sozinho o ASIN de destino. `9200` é timeout. Um alerta de “a página mudou” não separa esses casos, e uma página de bloqueio parece mudança de conteúdo.
- **Escala.** Detalhe, follow seller, keyword e Best Sellers documentam os mesmos 13 códigos de site, entre eles `amz_br`, `amz_us`, `amz_mx`, `amz_es`, `amz_de`, `amz_uk` e `amz_jp`. A [API assíncrona](https://docs.pangolinfo.com/en-api-reference/amazonApi/amazonAsyncAPI) é o caminho documentado com callback para alta concorrência; o índice da documentação descreve cargas com mais de 100 pedidos simultâneos por conta. Este repositório faz as chamadas síncronas, o tamanho de uma lista agendada.

Na amazon.com.br o código é `amz_br`. Um CEP de exemplo na documentação é `03001-000`.

<p align="center">
  <img alt="Comparação entre um vigia genérico de HTML e o monitoramento de ASIN com a API estruturada da Pangolinfo. À esquerda, URL de produto, mudança de marcação, seletores por página e proxies seus. À direita, ASIN mais código de site, e a comparação de preço, estoque, vendedor, BSR e linhas de outros vendedores com isFeatured. Não há nota de velocidade nem percentual de disponibilidade." src="assets/comparison.png" width="100%">
</p>

## O que é este repo {#scope}

É a implementação de referência aberta: lista, API oficial, snapshots em SQLite e JSON, diff por campo, webhook e uma GitHub Action. Licença MIT. Roda na sua máquina ou no Actions.

Não é um SaaS hospedado e não substitui o [AMZ Data Tracker](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide). Listas compartilhadas, histórico de tarefas, gráficos e exportação ficam nesse produto. A documentação de cobrança em inglês descreve os planos como compartilhados pela Scraper API e pelo AMZ Data Tracker. Quando este arquivo foi escrito, não havia um guia inicial do Tracker em inglês; os guias em chinês abaixo são os que respondiam.

Você precisa de um token da Pangolinfo. O console é [tool.pangolinfo.com](https://tool.pangolinfo.com/). O mesmo token de longa duração sai de `POST https://scrapeapi.pangolinfo.com/api/v1/auth`. As [regras de cobrança](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans) documentam um plano Free de 60 créditos. O JSON de detalhe e o follow seller estão a 1 crédito cada, então um par bem-sucedido são 2 créditos antes de avaliações, keyword ou Best Sellers opcionais. Confira com o `pointCost` da resposta. O preço dos planos fica na página de cobrança.

## Comparação {#compare}

| | Vigia de HTML | Este monitor |
| --- | --- | --- |
| O que você configura | Uma URL e, muitas vezes, um seletor CSS ou um passo de navegador | Um ASIN, um `site` documentado e um CEP opcional |
| O que o alerta significa | O HTML vigiado mudou | Um campo documentado mudou: preço, preço riscado, estoque, estrelas, quantidade de avaliações, vendedor, BSR, outras ofertas, mistura de avaliações |
| Parsing e proxies | Você mantém | A Pangolinfo mantém, como a visão geral da API descreve |
| Buy Box | O texto que o seu seletor ainda acerta | `isFeatured` numa linha de follow seller. No dia a dia do vendedor, isso é a Buy Box |
| O próximo ASIN | Outro adaptador de página | O mesmo `parserName` e o mesmo endpoint |
| Com o que dá para ramificar uma falha | Timeout ou mudança de hash, inclusive página de bloqueio | Valores de `code` como `9200`, `9204` e `9206` |
| Histórico, gráficos, exportação do time | O que você construir | AMZ Data Tracker para o fluxo hospedado. Este repo guarda os snapshots das execuções que você roda |

## APIs e campos {#api}

URL base: `https://scrapeapi.pangolinfo.com`. Cabeçalhos: `Authorization: Bearer <token>` e `Content-Type: application/json`.

| Tarefa | Pedido | Parser | Créditos JSON documentados |
| --- | --- | --- | --- |
| Detalhe do produto | `POST /api/v1/scrape` | `amzProductDetail` | 1 |
| Outros vendedores | `POST /api/v1/scrape/follow-seller` | no exemplo de resposta, `parserType` `amzFollowSeller` | 1 |
| Avaliações, opcional | `POST /api/v1/scrape` | `amzReviewV2` | 5 na visão geral; a página de avaliações também fala em 5 por página quando `pageCount` está definido |
| Keyword, opcional | `POST /api/v1/scrape` | `amzKeyword` | 1 |
| Best Sellers, opcional | `POST /api/v1/scrape` | `amzBestSellers` | 1 |

O detalhe usa `format: "json"`. Passe `site` mais `content` (o ASIN), ou uma `url` sua. `bizContext.zipcode` é opcional e precisa bater com o marketplace. A referência lista exemplos como `10041` (EUA), `W1S 3AS` (Reino Unido), `80331` (Alemanha), `100-0004` (Japão), `28001` (Espanha) e `03001-000` (Brasil). Não é uma lista fechada.

Follow seller manda `bizContext.asin` e `site` ou uma `url` do site. Este programa manda `site`, a menos que você defina `follow_seller_url`. Ele não manda uma URL `/dp/` para esse endpoint.

Códigos de site documentados para detalhe, follow seller, keyword e Best Sellers: `amz_us`, `amz_de`, `amz_uk`, `amz_jp`, `amz_fr`, `amz_it`, `amz_es`, `amz_ca`, `amz_au`, `amz_mx`, `amz_sa`, `amz_ae`, `amz_br`.

Campos do detalhe gravados quando vêm na resposta: `asin`, `title`, `price`, `strikethroughPrice` (`key`, `value`, `tip` opcional), `star`, `rating`, `brand`, `seller` (`name`, `id`, `link`, `hasLink`), `shipper`, `delivery.deliveryTime`, `delivery.fastestDelivery`, `inStock`, `followSeller`, `sales`, `ratingDistribution` (`star`, `percentage`), `category_name`, `parentAsin`, `bestSellersRank`, `bestSellersRankItems` (`link`, `text`). `bestSellersRankItems` aparece no exemplo oficial de resposta, ao lado do texto `bestSellersRank`.

Linhas de follow seller: `options`, `price`, `delivery`, `shipsFrom`, `soldBy`, `hasSoldByLink`, `isFeatured`. A documentação diz que `isFeatured` pode ser omitido quando a linha não é a oferta em destaque. O nome do campo neste repo continua `isFeatured`.

Das avaliações o snapshot guarda `reviewId`, `star`, `title`, `date` e `purchased`. O texto, o nome do autor e o avatar ficam de fora de propósito.

`9204` e `9206` são registrados e não são tentados de novo. Uma seção que falhou não entra no diff como se o anúncio tivesse esvaziado. `9200` e uma conexão caída são tentados mais uma vez. `1004` (token) e `2001` (créditos) param a execução.

```bash
curl -X POST "https://scrapeapi.pangolinfo.com/api/v1/scrape" \
  -H "Authorization: Bearer $PANGOLINFO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "site": "amz_br",
    "content": "B0EXAMPLE2",
    "parserName": "amzProductDetail",
    "format": "json",
    "bizContext": {"zipcode": "03001-000"}
  }'
```

`B0EXAMPLE2` é um id das fixtures deste repo, não um ASIN à venda. O curl do guia de detalhe também usa uma URL `/dp/`; as duas formas estão documentadas. Keyword e Best Sellers: [busca por keyword](https://docs.pangolinfo.com/en-api-reference/amazonApi/keyword-search), [Best Sellers](https://docs.pangolinfo.com/en-api-reference/amazonApi/best-sellers). Essas checagens cobrem a única página que um pedido devolve. `nextPage` não é percorrido.

## Arquitetura {#architecture}

<p align="center">
  <img alt="Arquitetura da implementação de referência. Uma watchlist JSON entra num runner que pula alvos de exemplo e a falta de chave de API. O cliente envia um token Bearer para scrapeapi.pangolinfo.com. Os parsers são amzProductDetail, o endpoint de follow seller, amzReviewV2, amzKeyword e amzBestSellers. Os snapshots vão para SQLite e JSON. O diff gera um relatório em texto e um webhook." src="assets/architecture.png" width="100%">
</p>

<p align="center">
  <img alt="Fluxo de uma passada agendada: carregar a watchlist e pular alvos de exemplo, sair com código 0 se a chave faltar, buscar detalhe e follow seller com avaliações opcionais, gravar SQLite e JSON, e mandar o webhook só se um campo mudou. 9204 e 9206 não são tentados de novo, 9200 é tentado uma vez, e 1004 ou 2001 param a execução." src="assets/flowchart.png" width="100%">
</p>

## Como rodar {#run}

Python 3.11 ou mais novo. Sem pacotes de terceiros.

```bash
git clone https://github.com/pangolinfo/amazon-competitor-monitor.git
cd amazon-competitor-monitor
PYTHONPATH=src python -m amazon_competitor_monitor demo
```

`demo` compara as fixtures marcadas e não chama a API. O relatório é dado de exemplo.

```bash
cp .env.example .env
cp config/watchlist.example.json config/watchlist.json
# Coloque o token no .env. No watchlist.json, ASINs reais e example em false.
PYTHONPATH=src python -m amazon_competitor_monitor run --config config/watchlist.json
```

Se `PANGOLINFO_API_KEY` estiver vazio, `run` termina com código 0 e não chama a API. Alvos com `"example": true` são pulados do mesmo jeito, para o exemplo do repositório não gastar crédito. `--allow-examples` libera isso e pode gerar um `9204` cobrado num ASIN inventado.

```bash
PYTHONPATH=src python -m amazon_competitor_monitor diff \
  --before examples/fixtures/cases/02-price-drop/before.json \
  --after examples/fixtures/cases/02-price-drop/after.json
```

Testes:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Também dá para `pip install -e .` e depois `amazon-competitor-monitor demo`.

## Lista

O formato está em `config/watchlist.example.json`. Segredo não entra nesse arquivo. O carregador recusa `api_key` e `webhook_url`. O token vai em `PANGOLINFO_API_KEY` e o aviso em `WEBHOOK_URL`.

Cada alvo tem `id`, `asin` (10 letras ou dígitos), `site`, `zipcode` opcional, `our_seller` opcional (comparado com `soldBy` e com o nome do vendedor no detalhe) e chaves de detalhe, follow seller, avaliações, keyword e Best Sellers. Avaliações começam desligadas. `page_count` vai de 1 a 10. `filter_by_star` aceita os valores documentados, inclusive `critical` e `one_star`. Keyword e Best Sellers, quando ligados, precisam de `content` ou de uma `url` que você informe.

Alertas:

- `negative_review_percentage_points` (padrão 5): alta da faixa de 1 ou 2 estrelas em `ratingDistribution`.
- `new_critical_reviews` (padrão 2): essa quantidade de `reviewId` novos cujo texto `star` lê como 2 ou menos.

O webhook é um POST HTTP com JSON. O corpo tem `text` (um incoming webhook do Slack consegue mostrar), `changes`, `example` e `change_count`. Sem mudança, nada é enviado. Este repo não manda e-mail.

Os snapshots ficam em `data/monitor.sqlite3` e `data/snapshots/`. `data/` está no gitignore.

## GitHub Actions

[`.github/workflows/test.yml`](.github/workflows/test.yml) roda os testes.

[`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) roda todo dia às 06:00 UTC e também na mão. Se o segredo `PANGOLINFO_API_KEY` faltar, ou se faltar `config/watchlist.json`, o job sai com código 0 sem chamar a API. O exemplo no git permanece `example: true`. A Action lê `config/watchlist.json`. Segredo opcional: `WEBHOOK_URL`.

## Casos {#cases}

Todos os números abaixo são uma **fixture de exemplo** em [`examples/fixtures`](examples/fixtures/cases). ASINs como `B0EXAMPLE1` e os nomes de vendedor foram criados para o teste de diff. Não são anúncios ao vivo nem resultado de loja.

### A oferta em destaque foi para outro vendedor

<p align="center">
  <img alt="Antes e depois de um exemplo em amz_us. Antes, Northline Home é a oferta em destaque a 29,99 dólares. Depois, Harbor Goods fica em destaque a 24,99 dólares e Northline Home continua listada a 29,99. A nota sugere comparar preço e entrega com a oferta que agora está em destaque. Fixture, não um anúncio ao vivo." src="assets/case-featured-offer.png" width="100%">
</p>

**O que se acompanha.** O seu nome de vendedor, `seller` e `price` do detalhe, e as linhas de follow seller, em especial `isFeatured`, `soldBy` e `price`.

**API e repositórios.** Detalhe (`amzProductDetail`) e [Follow Seller](https://docs.pangolinfo.com/en-api-reference/amazonFollowSellerAPI/amazonFollowSellerAPI). Relacionados: [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) e [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**O que o exemplo mostra.** Em `amz_us`, a linha em destaque passa de Northline Home a US$ 29,99 para Harbor Goods a US$ 24,99. Northline Home continua na lista a US$ 29,99. Vendedor e preço do detalhe acompanham a oferta em destaque.

**O que um vendedor pode fazer em seguida.** Comparar preço, entrega e quem envia com a linha que agora tem `isFeatured`, antes de mexer no preço. Buy Box e oferta em destaque são a mesma conversa; o campo em que dá para ramificar se chama `isFeatured`.

### Um concorrente baixa o preço

<p align="center">
  <img alt="Antes e depois em amz_uk. Thames Lighting continua em destaque. O preço cai de 34,99 libras para 27,50 e surge um List Price de 39,99 libras em strikethroughPrice. Fixture." src="assets/case-price-drop.png" width="100%">
</p>

**O que se acompanha.** `price` e `strikethroughPrice` no detalhe, e a linha de follow seller do mesmo vendedor.

**API e repositórios.** `amzProductDetail`. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api). [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) se um agente for chamar o mesmo parser via MCP.

**O que o exemplo mostra.** Em `amz_uk`, Thames Lighting continua em destaque. O preço cai de £ 34,99 para £ 27,50. `strikethroughPrice` sai de vazio para `List Price £39.99`. `List Price` é o rótulo em inglês da descrição do campo; a documentação também cita UVP e Statt.

**O que um vendedor pode fazer em seguida.** Ler o preço atual e o riscado juntos antes de acompanhar a queda. Um preço de lista que aparece não é, sozinho, o desconto que vale anunciar.

Na amazon.com.br a mesma checagem usa `site` `amz_br` e um CEP como `03001-000`. O preço volta como texto do marketplace; os nomes dos campos não mudam.

### Entra um vendedor novo

<p align="center">
  <img alt="Antes e depois em amz_de. Antes só Beispiel Handel a 24,99 euros, em destaque. Depois aparece Nordlicht Markt a 21,99 euros, condição New, sem ser a oferta em destaque. Fixture." src="assets/case-new-seller.png" width="100%">
</p>

**O que se acompanha.** A identidade das ofertas (`soldBy`, `options`, `shipsFrom`) e o `price` de cada linha.

**API e repositórios.** API de follow seller. [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api).

**O que o exemplo mostra.** Em `amz_de`, Beispiel Handel continua em destaque a 24,99 €. Nordlicht Markt aparece a 21,99 €, condição New, e não está em destaque.

**O que um vendedor pode fazer em seguida.** Ler preço, condição e entrega dessa linha antes de tratar como Buy Box perdida. Uma oferta mais barata pode estar no ASIN sem carregar `isFeatured`.

### O ranking piora

<p align="center">
  <img alt="Antes e depois em amz_jp. bestSellersRankItems sai da posição 1.240 em Electronics para 4.890. O preço continua 2.480 ienes e o vendedor não muda. Número maior é posição pior. Fixture." src="assets/case-bsr.png" width="100%">
</p>

**O que se acompanha.** `bestSellersRankItems[].text` (e `bestSellersRank` se a lista não vier). O texto ao vivo é o que o parser daquele marketplace devolve. Esta fixture usa frases de exemplo em inglês.

**API e repositórios.** `amzProductDetail`. `amzBestSellers` opcional se você também quiser a posição numa página de mais vendidos que você nomear. [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api), [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp).

**O que o exemplo mostra.** Em `amz_jp`, a linha de Electronics vai de #1.240 para #4.890. Número maior é posição pior. Na fixture o preço e o vendedor não mudam, então o alerta é o ranking.

**O que um vendedor pode fazer em seguida.** Confirmar a categoria no texto do ranking e olhar preço e avaliações recentes antes de mexer em anúncio. O CEP muda o texto de entrega e deve ficar igual entre as execuções que você compara.

### Avaliações negativas sobem

<p align="center">
  <img alt="Antes e depois em amz_es. As estrelas vão de 4,5 para 4,2. A fatia de 1 estrela em ratingDistribution vai de 4 por cento para 11 por cento. Surgem dois ids de exemplo, REXAMPLE001 e REXAMPLE002, com 1,0 e 2,0 estrelas. Fixture, não avaliações reais." src="assets/case-reviews.png" width="100%">
</p>

**O que se acompanha.** `ratingDistribution`, `star` e `rating` no detalhe e, com avaliações ligadas, os `reviewId` novos de `amzReviewV2`.

**API e repositórios.** O detalhe para a distribuição. A [API de avaliações](https://docs.pangolinfo.com/en-api-reference/amazonReviewAPI/amazonReviewAPI) (`amzReviewV2`) para as linhas. [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) e [voc-insight](https://github.com/pangolinfo/voc-insight) quando o próximo passo é voz do cliente, não mais um diff de preço.

**O que o exemplo mostra.** Em `amz_es`, a fatia de 1 estrela sobe de 4% para 11% (o alerta padrão é uma alta de 5 pontos ou mais). As estrelas vão de 4,5 para 4,2. A contagem, de (320) para (328). Duas avaliações de fixture, `REXAMPLE001` e `REXAMPLE002`, leem como 1 e 2 estrelas. Os títulos são marcadores.

**O que um vendedor pode fazer em seguida.** Ler essas avaliações de 1 e 2 estrelas antes de reescrever o anúncio ou responder em público. O salto da distribuição aparece mesmo com a chamada de avaliações desligada. A chamada acrescenta ids, títulos e datas, no custo de créditos documentado para avaliações.

## Saída de exemplo

<p align="center">
  <img alt="Captura de terminal do comando python -m amazon_competitor_monitor demo. O relatório está marcado como fixture, não como resultado ao vivo da Amazon, e lista 14 mudanças em cinco ASINs de exemplo: oferta em destaque em amz_us, queda de preço em amz_uk, vendedor novo em amz_de, BSR pior em amz_jp e alta de avaliações de 1 estrela em amz_es." src="assets/screenshot-cli.png" width="100%">
</p>

<p align="center">
  <img alt="Cartões gerados pelo mesmo comando demo, marcados como fixture. Cinco ASINs de exemplo: troca da oferta em destaque, queda de preço no Reino Unido com preço de lista novo, vendedor novo na Alemanha, posição pior em Electronics e alta da fatia de 1 estrela com dois ids de avaliação baixa." src="assets/screenshot-report.png" width="100%">
</p>

O texto está em [`examples/sample-report.md`](examples/sample-report.md).

```bash
PYTHONPATH=src python -m amazon_competitor_monitor demo --out examples/sample-report.md
```

## Data Tracker {#tracker}

| | Este repositório | AMZ Data Tracker |
| --- | --- | --- |
| O que é | O runner aberto que você executa | O produto hospedado na conta Pangolinfo |
| O que você recebe | Lista, coleta agendada, snapshots, diff por campo, webhook | Objetos de acompanhamento, tarefas, histórico, exportação |
| Gráficos e espaço do time | Você constrói em cima dos snapshots se precisar | Parte do produto. O guia em chinês descreve exportação Excel e JSON, e histórico no detalhe da tarefa |
| Créditos | `pointCost` da Scraper API | A FAQ do Tracker documenta 1,5 crédito por página |

Guias que respondiam quando este arquivo foi escrito:

- [Guia inicial (chinês)](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/beginnerGuide)
- [Objetos de acompanhamento](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/watchlistMmanagement)
- [Tarefas](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/trackerMmanagement)
- [Perguntas](https://docs.pangolinfo.com/cn-help-center/amz-data-tracker-guide/faq)
- [Planos em inglês, compartilhados pela API e pelo Tracker](https://docs.pangolinfo.com/en-help-center/amz-billing-subscription/basePlans)
- [Daily Competitor Radar](https://docs.pangolinfo.com/en-help-center/skills) e a [página de skills em chinês](https://docs.pangolinfo.com/cn-help-center/skills)

## Perguntas {#faq}

<details>
<summary>O que é monitoramento de concorrentes da Amazon com a Pangolinfo?</summary>

<p>É o acompanhamento programado de ASINs de concorrentes por campos estruturados: preço, preço riscado, estoque, estrelas, quantidade de avaliações, vendedor, ranking, ofertas de outros vendedores e avaliações. A Pangolinfo devolve esses campos em JSON. Este repositório guarda e diz o que mudou.</p>
</details>

<details>
<summary>Por que não usar o changedetection.io ou outro detector de mudança de página?</summary>

<p>Essas ferramentas olham uma página. Pergunta de concorrência é sobre oferta e campo. Um diff de página mistura layout, anúncio e o texto de entrega de um CEP com o preço, e não entrega linhas de outros vendedores nem <code>isFeatured</code>. Proxy e seletor continuam seus. Aqui a lista é de ASIN e o parsing fica na API.</p>
</details>

<details>
<summary>Coloco a URL do produto da Amazon num vigia de página?</summary>

<p>Não. Deixe a ficha da Amazon fora de vigias de HTML. Coloque o ASIN e o <code>site</code> nesta lista. Se você já tem a URL do produto, a API de detalhe aceita isso como <code>url</code> do pedido. Este programa não baixa esse HTML por conta própria.</p>
</details>

<details>
<summary>Qual a diferença de eu mesmo raspar o HTML da Amazon?</summary>

<p>Um scraper próprio carrega proxy, bloqueio, sessão de CEP e um parser que quebra quando o layout muda. O cliente oficial manda um token Bearer para <code>https://scrapeapi.pangolinfo.com</code> e lê o JSON documentado. A visão geral diz que proxy, acesso, CEP e parsing ficam desse lado.</p>
</details>

<details>
<summary>Quais endpoints este repo chama?</summary>

<p><code>POST /api/v1/scrape</code> com <code>amzProductDetail</code> e, se você ligar, <code>amzReviewV2</code>, <code>amzKeyword</code> e <code>amzBestSellers</code>. Outros vendedores usam <code>POST /api/v1/scrape/follow-seller</code>. As páginas de referência estão na seção de endpoints.</p>
</details>

<details>
<summary>Como isso aguenta mais do que um punhado de ASINs?</summary>

<p>Cada ASIN a mais é o mesmo pedido, não um seletor novo. Os créditos somam nas tarifas documentadas e <code>pointCost</code> é o número para conferir. Este runner é síncrono e sequencial, o tamanho de uma Action diária. A API assíncrona é o caminho documentado quando você precisa de callback e mais concorrência. O AMZ Data Tracker é o lugar hospedado para uma lista grande e compartilhada.</p>
</details>

<details>
<summary>Qual a diferença entre este GitHub e o AMZ Data Tracker?</summary>

<p>O repo é o runner de referência aberto. O Tracker é o produto de objetos de acompanhamento, tarefas agendadas, histórico e exportação. Use o repo para ver a API e a lógica do diff, ou para rodar o seu job. Use o Tracker quando o time precisa do espaço de trabalho.</p>
</details>

<details>
<summary>Como rodo na minha máquina?</summary>

<p><code>PYTHONPATH=src python -m amazon_competitor_monitor demo</code> não precisa de chave. Para uma execução de verdade, copie <code>.env.example</code> e <code>config/watchlist.example.json</code>, coloque o token, troque os ASINs e ponha <code>example</code> em false.</p>
</details>

<details>
<summary>O que acontece no GitHub Actions se eu não coloquei a chave?</summary>

<p>O workflow de monitor escreve que o segredo falta e sai com código 0. Não chama a API. O workflow de testes não precisa de chave.</p>
</details>

<details>
<summary>Como eu vejo que a Buy Box mudou?</summary>

<p>Olhe <code>isFeatured</code> nas linhas de follow seller e o <code>seller</code> do detalhe. Defina <code>our_seller</code> com o seu nome de vendedor se quiser o alerta escrito como perda da oferta em destaque. Na resposta documentada não existe um campo separado de buy box.</p>
</details>

<details>
<summary>Dá para acompanhar a amazon.com.br e outros marketplaces?</summary>

<p>Dá, com os <code>site</code> documentados: <code>amz_br</code>, <code>amz_us</code>, <code>amz_mx</code>, <code>amz_es</code>, <code>amz_uk</code>, <code>amz_de</code>, <code>amz_jp</code>, <code>amz_fr</code>, <code>amz_it</code>, <code>amz_ca</code>, <code>amz_au</code>, <code>amz_sa</code>, <code>amz_ae</code>. Um CEP compatível com o marketplace mantém o texto de entrega estável. amazon.com.br é como o vendedor chama a loja. O campo do pedido é <code>site</code>, a menos que você passe a sua própria <code>url</code>.</p>
</details>

<details>
<summary>Onde ficam o gráfico histórico e a exportação para Excel?</summary>

<p>No AMZ Data Tracker. Este runner guarda snapshots SQLite e JSON dos jobs que você executa. Ele não desenha gráfico e não traz exportador de planilha.</p>
</details>

## Projetos relacionados

| Projeto | O que é |
| --- | --- |
| [amazon-scraper-api](https://github.com/pangolinfo/amazon-scraper-api) | Exemplos oficiais e o parser aberto de página de keyword ao lado da API hospedada |
| [amazon-follow-seller-scraper-api](https://github.com/pangolinfo/amazon-follow-seller-scraper-api) | Exemplos da API de outros vendedores |
| [amazon-reviews-mcp](https://github.com/pangolinfo/amazon-reviews-mcp) | Servidor MCP para pesquisa de avaliações da Amazon |
| [amazon-data-mcp](https://github.com/pangolinfo/amazon-data-mcp) | Ponte MCP para as ferramentas Amazon da Pangolinfo |
| [voc-insight](https://github.com/pangolinfo/voc-insight) | Skill de voz do cliente em cima da coleta de avaliações |
| [pangolinfo.com](https://www.pangolinfo.com) | Site do produto |
| [docs.pangolinfo.com](https://docs.pangolinfo.com) | Referência da API |
| [Índice para agentes](https://docs.pangolinfo.com/llms.txt) | Índice da documentação oficial |

## Licença

[MIT](LICENSE). Copyright 2026 PANGOLIN INFO TECH PTE. LTD.

As fixtures e as capturas deste repositório saem dessas fixtures. Não são resultados ao vivo do marketplace.
