# Integrar ao seu projeto

## Painel com dados próprios

Prepare um CSV UTF-8 com uma linha por pedido entregue. Use identificadores de cliente estáveis, UF brasileira, datas locais AAAA-MM-DD e valores em centavos. O arquivo [de exemplo](../exemplos/entregas.csv) é sintético. Se a origem tiver itens individuais, agregue os valores antes da exportação.

```sh
mkdir -p local
python importar.py exemplos/entregas.csv --saida local/agregados.json
OLIST_PANEL_DATA=local/agregados.json python -m uvicorn api:app --host 127.0.0.1
```

Abra /painel/. O comando recusa sobrescrever arquivos. Para atualizar, gere outro arquivo, confira os totais e aponte OLIST_PANEL_DATA para ele. Se os cabeçalhos forem diferentes, passe --mapa mapa.json. Por exemplo, um arquivo com id_venda no lugar de pedido usa o mapa abaixo. Campos sem mapeamento mantêm seus nomes. Use --separador ';' se necessário.

```json
{"pedido": "id_venda"}
```

Os agregados não incluem identificadores individuais. Mantenha o painel local ou proteja toda a aplicação com controle de acesso no proxy. A chave da API protege apenas a previsão. O rodapé de atribuição descreve o projeto de demonstração. Ao apresentar dados próprios, identifique a fonte usada.

## API em outro projeto

Use [o cliente Python](../exemplos/cliente_api.py) ou envie JSON a POST /v1/previsoes. Configure OLIST_API_KEY no servidor e nos clientes via gerenciador de segredos ou ambiente. Com OLIST_REQUIRE_KEY=1 o servidor recusa iniciar sem chave. Envie X-API-Key e use HTTPS para chamadas pela rede. A API continua experimental. Configure controles de acesso para todo o serviço antes de usar dados internos, inclusive nos arquivos do painel.

OLIST_MODEL_PATH aponta para um pacote confiável no formato de modelos-v1.json. Ele precisa conter as duas árvores LightGBM e os parâmetros slope e offset para cada alvo. As árvores devem usar os atributos descritos na arquitetura, com preços em centavos e dummies de UF com prefixo customer_state_. Use 1 e 0 para manter o escore original ou parâmetros ajustados em uma janela independente. O código de modelos.py mostra o formato e a verificação de paridade. Adapte o treinamento aos seus rótulos e dados. A importação de CSV gera indicadores. Treinamento e validação de novos modelos são passos separados.

Para uso empresarial, monte os artefatos próprios na infraestrutura privada. Os dados públicos da Olist têm licença não comercial. Os modelos incluídos são exemplos treinados naquela base. O repositório ainda não tem uma licença de código definida pelo titular.

## Padrão dos cinco projetos

Cada projeto deve oferecer um contrato de entrada documentado, adaptador para outra fonte, exemplo sintético, configuração externa e um ponto de integração apropriado ao uso, como função Python, CLI ou API. A demonstração deve funcionar separada dos dados privados. Entregue também instruções de execução, validação e atualização.
