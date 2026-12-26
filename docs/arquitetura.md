# Arquitetura e reutilização

```mermaid
flowchart TD
  Z[ZIP público da Olist] --> L[pipeline.py]
  Z --> C[comercial.py]
  C --> P[painel_dados.py]
  C --> V[previsao.py]
  V --> K[calibracao.py]
  K --> M[modelos.py]
  M --> B[modelos-v1.json]
  B --> A[FastAPI]
  P --> D[painel/dados.json]
  D --> U[Painel local]
  U -->|POST /v1/previsoes| A
  A -->|Riscos e versão| U
  L --> R[resultados.json]
```

## Contratos

| Camada | Entrada e saída | Controle |
|---|---|---|
| Carga | Pedidos, clientes, itens, pagamentos e avaliações | Agregar itens e pagamentos antes da junção. Escolher primeira resposta por pedido |
| Comercial | Uma linha por pedido entregue, valores em centavos | Usar customer_unique_id para frequência. Reconciliar totais com test_painel.py |
| Previsão | Preço, frete, dia da semana, hora, prazo e UF | Manter a ordem dos atributos do treino. Excluir o desfecho das entradas |
| Exportação | Árvores nativas e parâmetros de calibração | Verificar paridade antes de trocar o arquivo. Identificar versão pelo conteúdo |
| Aplicação | FastAPI serve arquivos locais e recebe um pedido por chamada | Sem gravação de pedidos. Inferência serializada por processo |

## Atualizar outra base

1. Adapte os leitores de pipeline.py, comercial.py e previsao.py. Valide chaves, moeda, datas locais, estados e maturação dos desfechos.
2. Atualize as janelas e refaça a comparação com referências. Escolha novos parâmetros sem consultar o teste final. Reavalie a regra de segmentação.
3. Gere novamente os relatórios, agregados e modelos conforme o [guia](../GUIA.md). Os comandos não atualizam automaticamente as decisões de calibração.
4. Revise os campos em api.py e painel/app.js. Atualize a referência independente de smoke.py após conferir os valores. Execute testes e reconstrua a imagem.

Somente agregados e modelos entram no serviço. A análise original exige o ZIP local. As instruções de reversão estão no guia.
