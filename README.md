# Olist Intelligence

**Quais pedidos merecem atenção no momento da aprovação?** Este projeto independente usa dados públicos de comércio eletrônico brasileiro para avaliar dois riscos, atraso na entrega e nota de uma ou duas estrelas.

A calibração ajudou a estimar o risco de nota baixa. Para atrasos, piorou o erro. Por isso, o simulador usa uma estratégia diferente para cada previsão e mantém ambas em caráter experimental.

[Guia técnico](GUIA.md) · [Arquitetura](docs/arquitetura.md) · [Resultados do teste](calibracao.json) · [Escopo](PRD.md)

![Painel com vendas, pedidos entregues, ticket médio e atrasos](docs/painel.png)

## O que os dados mostram

- **99.441 pedidos analisados** em cinco tabelas. As 96.478 entregas somaram R$ 13.221.498,11 em mercadorias, sem frete. Esse valor descreve a base histórica.
- **6.532 atrasos em 96.394 entregas elegíveis** (6,78%). A análise logística excluiu 84 entregas com datas ausentes ou inconsistentes.
- **93.358 clientes com entregas**. O K-Means reproduziu a divisão entre compra única e múltiplos pedidos (índice de Rand ajustado de 1). Uma regra de contagem mantém essa segmentação no painel.

Fontes dos cálculos · [Logística](resultados.json) e [análise comercial](comercial.json).

## Como os modelos foram avaliados

Comparei regressão logística, duas configurações LightGBM e uma referência histórica. Usei atributos disponíveis na aprovação, validação por tempo e TreeSHAP para interpretar os modelos. A base final não permite confirmar se houve revisões posteriores dos atributos.

A comparação abaixo usa aprovações de **1 a 15 de agosto de 2018**, após calibração em junho. O Brier mede o erro quadrático das probabilidades. Valores menores são melhores.

| Risco | Pedidos avaliados | Brier original | Brier calibrado | Escolha no simulador |
|---|---:|---:|---:|---|
| Nota baixa | 4.292 | 0,11043 | 0,10651 | Calibrado |
| Atraso | 4.246 | 0,07111 | 0,07323 | Original |

A queda relativa de **3,55%** no erro para notas baixas manteve a mesma ordenação de risco. A frequência de atrasos passou de 0,45% em junho para 8,01% na quinzena de teste. Essa variação exige acompanhamento antes de considerar alertas automáticos.

Os resultados dependem de entrega ou resposta observada em até 30 dias. A janela curta e a ausência de um piloto impedem conclusões sobre economia ou impacto em clientes.

## Reutilização

[Conecte seus dados e chame a API de outro projeto](docs/reutilizacao.md).

As estimativas do simulador são condicionadas a entregas ou primeiras avaliações observadas em até 30 dias. Pedidos sem esse desfecho ficaram fora da avaliação. Agosto orientou a escolha da versão servida. Avalie essa escolha novamente com outro período ou acervo.

## Executar localmente

Com Docker Compose v2, execute na raiz do projeto

```sh
docker compose up --build -d --wait --wait-timeout 60
```

Abra o [painel](http://127.0.0.1:8000/painel/) ou a [documentação da API](http://127.0.0.1:8000/docs). Os modelos e agregados já acompanham o projeto. No simulador, o exemplo preenchido retorna aproximadamente 6,87% de risco de atraso e 10,37% de nota baixa. A aplicação não tem autenticação. Mantenha o acesso local.

Para verificar a aplicação com Python 3.12 e depois encerrar o serviço, execute

```sh
python smoke.py
docker compose down
```

Para reproduzir a análise, instalar sem Docker ou substituir os dados, consulte o [guia](GUIA.md). Para rodar os testes em ambiente virtual Python 3.12 com OpenMP, use

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
```

## Dados e atribuição

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), disponibilizado pela Olist sob [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). As transformações incluem integração, agregação e treinamento. Os agregados derivados são compartilhados sob a mesma licença. O ZIP original fica fora do repositório. O projeto não representa a Olist. O código não possui licença própria definida.

## Avaliação posterior da versão publicada

Execute `python avaliar_versao.py olist.zip` para avaliar o pacote de inferência já publicado, sem retreino, nas aprovações de 16 a 31 de agosto de 2018. Essa janela é posterior à usada para escolher o simulador.

| Alvo | Rótulos observados / elegíveis | Brier publicado | Brier da árvore original |
|---|---:|---:|---:|
| Nota baixa | 2.239 / 2.256 | 0,07078 | 0,07826 |
| Atraso | 2.238 / 2.256 | 0,03159 | 0,03159 |

A redução de Brier para notas baixas foi de 9,56% em relação à árvore sem calibração. Para atrasos, o pacote preserva a árvore original. O resultado usa o mesmo acervo histórico e a condição de desfecho observado em 30 dias. Não representa validação em outra empresa nem um efeito operacional. [Ver relatório](resultados-validacao-posterior.json).
