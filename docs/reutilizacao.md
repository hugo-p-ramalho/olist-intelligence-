# Integrar ao seu projeto

## Painel com dados próprios

Prepare um CSV UTF-8 com uma linha por pedido entregue. Use identificadores de cliente estáveis, UF brasileira, datas locais AAAA-MM-DD e valores em centavos. O importador remove espaços externos dos IDs de pedido e cliente antes de verificar duplicatas e recorrência. O arquivo [de exemplo](../exemplos/entregas.csv) é sintético. Se a origem tiver itens individuais, agregue os valores antes da exportação.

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

A rota de dados expõe apenas os agregados previstos pelo contrato e exige uma linha por combinação de mês e UF. Se o arquivo estiver ausente, ilegível ou incompatível, a rota responde 503 sem revelar o caminho no servidor.

## API em outro projeto

Use [o cliente Python](../exemplos/cliente_api.py) ou envie JSON a POST /v1/previsoes. Configure OLIST_API_KEY no servidor e nos clientes via gerenciador de segredos ou ambiente. Com OLIST_REQUIRE_KEY=1 o servidor recusa iniciar sem chave. Envie X-API-Key e use HTTPS para chamadas pela rede. A API continua experimental. Configure controles de acesso para todo o serviço antes de usar dados internos, inclusive nos arquivos do painel.

OLIST_MODEL_PATH aponta para um pacote confiável no formato de modelos-v1.json. Ele precisa conter as duas árvores LightGBM e os parâmetros slope e offset para cada alvo. As árvores devem usar os atributos descritos na arquitetura, com preços em centavos e dummies de UF com prefixo customer_state_. Use 1 e 0 para manter o escore original ou parâmetros ajustados em uma janela independente. O código de modelos.py mostra o formato e a verificação de paridade. Adapte o treinamento aos seus rótulos e dados. A importação de CSV gera indicadores. Treinamento e validação de novos modelos são passos separados.

Para uso empresarial, monte os artefatos próprios na infraestrutura privada. Os dados públicos da Olist têm licença não comercial. Os modelos incluídos são exemplos treinados naquela base. O repositório ainda não tem uma licença de código definida pelo titular.

## Padrão dos cinco projetos

Cada projeto deve oferecer um contrato de entrada documentado, adaptador para outra fonte, exemplo sintético, configuração externa e um ponto de integração apropriado ao uso, como função Python, CLI ou API. A demonstração deve funcionar separada dos dados privados. Entregue também instruções de execução, validação e atualização.

### Docker Compose e dados próprios

O Compose encaminha OLIST_API_KEY e OLIST_REQUIRE_KEY. Defina ambos antes de iniciar para proteger a rota de previsão. Aplique a configuração de acesso do proxy ao painel se ele exibir dados internos.

Para usar artefatos próprios, crie um arquivo Compose complementar com o conteúdo abaixo. Substitua os arquivos pelos seus artefatos já validados. Dê ao usuário do contêiner leitura dos arquivos montados.

```yaml
services:
  app:
    environment:
      OLIST_PANEL_DATA: /dados/agregados.json
      OLIST_MODEL_PATH: /dados/modelos.json
    volumes:
      - ./local/agregados.json:/dados/agregados.json:ro
      - ./local/modelos.json:/dados/modelos.json:ro
```

Inicie com `docker compose -f compose.yaml -f compose.local.yaml up --build`. O cliente Python deve receber a URL final da API. A chave fica restrita à requisição original.

A API valida os atributos obrigatórios, os nomes das colunas e os parâmetros finitos de calibração antes de carregar um pacote de modelos. Falhas de contrato são reportadas na inicialização. Previsões e dados do painel incluem Cache-Control: no-store. Para dados internos, mantenha o controle de acesso do painel no proxy.

### Validar com histórico externo

Use um CSV anonimizado com o [contrato de exemplo](../exemplos/validacao-externa.csv). Inclua todos os pedidos elegíveis do período e um ID estável sem informação pessoal. Preencha atraso com 1 se o pedido foi entregue depois do dia prometido e com 0 se foi entregue no prazo. Preencha nota_baixa com 1 para primeira nota 1 ou 2 e com 0 para notas 3 a 5. Deixe vazio quando o respectivo desfecho não foi observado nos primeiros 30 dias. Não transforme rótulo ausente em 0. Escolha uma janela posterior ao treino e mantenha o arquivo local.

```sh
python validar_externo.py exemplos/validacao-externa.csv --observados-ate 2025-03-01
```

A data informada é o último dia completamente observado na fonte extraída. O comando exige uma janela de acompanhamento encerrada e devolve uma versão de modelo, cobertura de rótulos, contagens, Brier e precisão média por alvo. A precisão média fica nula quando não houver as duas classes. O exemplo é sintético e verifica o fluxo. Para avaliar o desempenho externo, substitua-o por um histórico real autorizado e preserve a escolha de período e modelo antes de observar os resultados.
