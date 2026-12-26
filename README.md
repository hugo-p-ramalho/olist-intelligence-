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

## Fase 3 | Risco na aprovação
Atualize as dependências com `python -m pip install -r requirements.txt` e rode `python previsao.py olist.zip`. Consulte [métricas, cortes, UFs e TreeSHAP](previsao.json). O comando retreina em memória. Para outra fonte, adapte prepare e ajuste windows. As listas seguem a ordem treino, validação e teste.

Assumimos que preço, frete, UF e dia prometido já eram conhecidos na aprovação. A base final não permite verificar revisões desses campos. Incluímos também hora e dia da semana da aprovação. Excluímos 794 pedidos sem aprovação, prazo válido ou valores de itens. Treino com acompanhamento encerrado antes de maio de 2018, validação nas aprovações de maio e teste em julho. Abril e junho permitem maturar rótulos. A janela fixa de 30 dias reduz viés de acompanhamento desigual, mas exclui entregas muito tardias. Os números não são diretamente comparáveis à fase 1.

- Atraso considera apenas entregas confirmadas dentro da janela e posteriores ao dia prometido como positivas. Das 6.164 aprovações elegíveis de julho, 5.957 tiveram entrega observável em 30 dias.
- Nota baixa significa 1 ou 2 na primeira resposta, com desempate por ID. Houve 547 pedidos com múltiplos registros na base. Em julho, 5.993 de 6.164 tiveram resposta válida em 30 dias. A ausência de respostas pode enviesar a estimativa.

Escolhemos pela precisão média (AP) em maio e maximizamos F1 no mesmo mês. A referência prevê a prevalência de treino e alerta todos no próprio limiar. O LightGBM de 7 folhas por árvore atingiu AP de 5,15% contra 2,37% para atrasos. O de 23 folhas obteve 12,69% contra 10,25% para notas baixas. TreeSHAP indica maior contribuição absoluta média do prazo e do frete, respectivamente, em log-odds. São associações, sem interpretação causal.

Ambos pioraram o Brier contra a referência. Os intervalos de 95% da diferença ficaram acima de zero em 500 reamostragens pareadas de pedidos, sem modelar dependência temporal. Não automatizar alertas. Em atrasos, apenas 70 de 1.419 alertas acertaram. Investigar mudança temporal, recalibrar em janela independente e avaliar custos em novos dados antes de um piloto. Julho já foi utilizado para teste.

## Fase 4 | Calibração fora do tempo
Execute `python calibracao.py olist.zip` para reproduzir [o relatório](calibracao.json). As listas seguem treino, calibração e teste. Recriamos as árvores da fase 3 com os mesmos dados e hiperparâmetros. Ajustamos uma regressão logística sobre a margem de cada árvore em junho. Julho ficou fora do ajuste e do teste. O acompanhamento de 30 dias de junho terminou antes de agosto. A fonte contém entregas e respostas até outubro, mas isso não garante cobertura completa.

De 1 a 15 de agosto de 2018 houve 4.347 aprovações elegíveis. O Brier mede o erro quadrático das probabilidades. Menor é melhor.

| Alvo | Positivos / observados | Taxa fixa de junho (Brier) | Original (Brier) | Calibrado (Brier) |
|---|---:|---:|---:|---:|
| Atraso | 340 / 4.246 | 0,07938 | 0,07111 | 0,07323 |
| Nota baixa | 522 / 4.292 | 0,10739 | 0,11043 | 0,10651 |

Para notas baixas, o risco médio passou de 16,87% para 12,06%, próximo dos 12,16% observados. Avaliar em piloto sem intervenção. Para atrasos, a frequência mudou de 0,45% em junho para 8,01% no teste. O ajuste estimou 3,44%. Rejeitar esse ajuste e investigar a variação temporal. A ordenação por risco permaneceu igual nos dois casos.

O campo passou exige que ambos os intervalos de 95% da diferença de Brier (calibrado menos referência) fiquem abaixo de zero. Usamos 2.000 reamostragens pareadas por dia de aprovação. Apenas 15 dias e possível dependência entre dias limitam a generalização. Os resultados são condicionais a entrega ou resposta observada em 30 dias. Não automatizar decisões nem reutilizar os limiares anteriores nas probabilidades recalibradas.

## Fase 5 | API experimental local
O ZIP já contém as árvores e os parâmetros de calibração. Não é preciso baixar a base para consultar a API. Use Python 3.12 e, no Linux, o runtime OpenMP (libgomp). Na pasta extraída execute

```sh
python -m pip install -r requirements.txt
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Consulte http://127.0.0.1:8000/docs para testar no Swagger UI (recursos via CDN), /openapi.json para o contrato e /health para a versão carregada. Exemplo sintético em outro terminal

```sh
curl -X POST http://127.0.0.1:8000/v1/previsoes -H 'Content-Type: application/json' -d '{"mercadorias_centavos":12990,"frete_centavos":1590,"uf":"SP","aprovacao":"2018-08-01T14:30:00","promessa":"2018-08-13"}'
```

```json
{"versao":"v1-9704e52ec63d","uso":"experimental","atraso_original":0.06868083462240712,"nota_baixa_calibrada":0.10370232745787543}
```

Informe totais inteiros em centavos, UF de destino, aprovação local sem fuso e dia prometido. Erros de contrato retornam 422. O primeiro risco usa a árvore original para atraso entre entregas observadas em 30 dias. O segundo usa Platt para notas 1–2 entre primeiras respostas em 30 dias. Ambos refletem dados históricos da Olist. Não use para decisões automáticas.

A API não persiste pedidos, não requer migrações e não possui autenticação ou isolamento por empresa. Mantenha em localhost. Chamadas simultâneas compartilham os modelos e a inferência é serializada por processo. Rode `python -m unittest` para testar. Para recriar o pacote com a base original, rode `python modelos.py olist.zip` em uma cópia do projeto. O comando substitui modelos-v1.json após conferir paridade. Reinicie a API. A versão combina o esquema e um prefixo SHA-256 do conteúdo. Para outras bases revise atributos, cortes, configurações e decisões de calibração antes de exportar.

## Fase 6 | Painel executivo
Com o servidor da fase 5 em execução, acesse http://127.0.0.1:8000/painel/ pelo navegador. Basta o pacote do projeto com as dependências instaladas. O painel usa HTML, CSS e JavaScript locais. O simulador chama a API da mesma origem. O servidor deve permanecer em localhost.

- Visão geral filtra por ano da compra e UF de destino. Selecione a métrica mensal, use Tab para conferir barras individuais e baixe o recorte em CSV com valores em centavos. A taxa de atraso usa apenas entregas com datas válidas, conforme a fase 1. Meses sem registros são omitidos.
- Clientes mostra o histórico completo por frequência de pedidos. A segmentação global evita contar clientes mais de uma vez entre meses ou estados.
- Simulador recebe totais em reais, converte para centavos e exibe estimativas experimentais. As limitações da fase 4 permanecem.

Para regenerar os agregados use `python painel_dados.py olist.zip` e recarregue a página. Teste com `python -m unittest`. A reconciliação pressupõe que comercial.json e resultados.json correspondem à mesma fonte. A troca dos agregados não retreina os modelos.

## Fase 7 | Docker e integração contínua
Na pasta extraída, com Docker Compose v2 e acesso à internet para o primeiro build, execute

```sh
docker compose up --build -d --wait --wait-timeout 60
docker compose ps
python smoke.py
```

Abra http://127.0.0.1:8000/painel/ e consulte /health. O teste HTTP usa Python 3.12 sem bibliotecas externas e confere a versão distribuída, painel, duas previsões e uma entrada inválida. Se trocar modelos, valide e atualize a referência em smoke.py. Para parar use `docker compose down`. Se a porta estiver ocupada defina OLIST_PORT no ambiente antes de executar Compose e o teste.

A imagem roda como usuário sem privilégios. O Compose restringe a porta ao host local e mantém o sistema de arquivos somente leitura. Não há base bruta na imagem. Para redes com CA própria, use uma cadeia pública confiável em PEM durante o build com `docker build --secret id=ca_bundle,src=/caminho/ca.pem -t olist-intelligence:local .` e depois `docker compose up --no-build -d --wait`.

### Verificação e reversão
- Antes de atualizar, guarde a imagem local validada com `docker tag olist-intelligence:local olist-intelligence:anterior`, registre a versão de /health e preserve o pacote anterior com seu smoke.py e compose.yaml.
- Depois da atualização, execute os testes acima. Se falharem, examine `docker compose logs --tail 40` e suspenda a entrega.
- Para reverter, restaure os arquivos anteriores no mesmo diretório, defina OLIST_TAG=anterior no ambiente e execute `docker compose up --no-build -d --wait --force-recreate`. Confirme a versão registrada e repita o smoke.py anterior. Não há migração de banco.
- O fluxo em .github/workflows/ci.yml prevê testes, build, validação HTTP e ZIP do código por três dias no GitHub Actions. Requer Actions habilitado e pode consumir cota. Falhas bloqueiam o ZIP. Não publica imagens nem faz deploy. O ZIP requer build local.
