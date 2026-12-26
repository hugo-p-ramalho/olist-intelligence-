# Olist Intelligence | Primeira entrega
[Plano do produto](PRD.md) · [Resultados](resultados.json)

Dos 99.441 pedidos, 96.394 tinham status entregue, datas completas e sequência válida para análise. Houve 6.532 atrasos. Os outros 3.047 ficaram fora do cálculo.

A taxa geral do treino (7,56%) superestimou a frequência observada em maio e junho de 2018 (4,03%). O erro de Brier, média dos quadrados das diferenças entre probabilidade e evento, foi 0,03990 com a taxa geral e 0,04016 por UF. Quanto menor, melhor. Manter a taxa geral como referência. A diferença em uma janela não demonstra superioridade estatística.

## Reproduzir
Baixe o ZIP de [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) e respeite a licença CC BY-NC-SA 4.0. Dados originais da Olist. Este repositório contém apenas cálculos agregados e código.
SHA-256 do ZIP usado nesta execução: 967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784.

Em ambiente virtual Python 3.11 ou 3.12, execute

```sh
python -m pip install -r requirements.txt
python -m unittest
python pipeline.py olist.zip --inicio 2018-05-01 --fim 2018-07-01
```

Renomeie o arquivo baixado para olist.zip ou passe o caminho real. O início é inclusivo e o fim exclusivo. O treino exige entrega e prazo anteriores ao início. A avaliação usa a data de aprovação e o desfecho final conhecido. UF inédita recebe a média global. Reserve julho e agosto para checagem posterior, verificando maturidade das entregas.

Para outra fonte, adapte a leitura em run e forneça a integrate duas tabelas com as colunas indicadas em read. Use IDs como texto e datas ISO no mesmo horário local. A carga manual recalcula cada snapshot completo em memória. Em caso de erro, confira chaves e datas e reexecute com o ZIP íntegro. Para nova edição confira a cobertura temporal antes de comparar. Não há monitoramento automático.

## Fase 2 | Vendas e retenção
Execute `python comercial.py olist.zip` para reproduzir [o relatório mensal e os segmentos](comercial.json). Para outras fontes, adapte load e mantenha uma linha por pedido com valores em centavos. A saída usa reais, exceto a série mensal em centavos. Meses das bordas podem estar incompletos.

Itens e pagamentos foram somados separadamente antes da junção. Dos 96.478 pedidos entregues, 84 ficaram fora da análise logística anterior por critérios de datas. Mercadorias somaram R$ 13.221.498,11 sem frete. Entre pedidos com pagamento, 569 diferiram de itens mais frete, com saldo líquido de R$ 2.831,48 a mais em pagamentos. Um pedido sem pagamento registrado ficou fora da comparação. Investigar antes de usar para contabilidade.

A referência RFM é o dia seguinte à última compra entregue observada. Usamos dias desde a compra, número de pedidos e soma das mercadorias por cliente, com log1p e padronização. Entre 2 e 5 grupos, a maior silhueta em amostra fixa de 2.000 clientes foi 0,7144 para dois grupos. O índice de Rand ajustado foi 1 entre três sementes e contra a regra de múltiplos pedidos. Preferir a regra simples. Estabilidade temporal ainda desconhecida.

Dos 93.358 clientes, 2.801 tiveram vários pedidos, inclusive no mesmo dia. Entre 75.387 com pelo menos 90 dias observáveis desde a primeira compra registrada, 978 voltaram entre os dias 1 e 90 (1,30%). A janela termina na última data de compra com entrega confirmada. Atrasos no fim da base podem reduzir a taxa. Testar uma campanha de segunda compra com grupo de controle e margem incremental antes de expandir.
