# Olist Intelligence
A operação precisa priorizar pedidos com risco de atraso na aprovação. A primeira entrega mede o histórico de pedidos entregues e testa uma referência por UF. A unidade é um pedido. Atraso significa entrega em data posterior ao dia prometido, no calendário da fonte. Pedidos sem entrega confirmada ficam fora desta análise retrospectiva. Essa seleção limita a generalização para pedidos em aberto.

## Aceite da primeira entrega
1. Consultar regras e revisar o desenho com especialista.
2. Registrar escopo, decisão e critérios.
3. Verificar o ZIP público e identificar pedidos e clientes.
4. Integrar por customer_id sem multiplicar pedidos e reconciliar totais.
5. Medir atraso e comparar taxas globais e estaduais em período posterior.
6. Testar limites de data, integridade e repetição. Documentar reprodução.

## Próximas entregas
- Incorporar itens e pagamentos agregados por pedido. Segmentar clientes por customer_unique_id com RFM e avaliar estabilidade do K-Means.
- Avaliar atrasos e notas de 1 ou 2 estrelas separadamente. Auditar avaliações duplicadas e ausentes. Tratar cancelamentos e pedidos abertos separadamente antes de uso operacional.
- Separar validação temporal para ajuste e reservar novo teste. Comparar regressão logística e árvores, medir precisão, recall, calibração e incerteza por UF. Usar apenas atributos conhecidos na aprovação. Explicar previsões com SHAP.
- Entregar painel, API e Docker. Comparar custo de alertas falsos e atrasos perdidos com a política sem intervenção. Exigir piloto controlado antes de afirmar economia.

## Fase 2 | Decisão comercial
Identificar grupos para testar retenção sem duplicar vendas. Verificar fonte, agregar itens e pagamentos, medir vendas e recorrência, comparar segmentações e testar reconciliação. Aceitar somente resultados repetíveis com totais conservados. Não usar os segmentos retrospectivos na previsão de atraso.

## Fase 3 | Priorização na aprovação
Comparar taxa histórica, regressão logística e duas configurações LightGBM. Escolher por precisão média (AP) na validação e ajustar o limiar por F1 sem consultar julho. Medir cobertura, calibração, desempenho por UF e explicar contribuições. Análise exploratória sem implantação.

## Fase 4 | Calibração
Fixar árvores da fase 3, ajustar regressão logística sobre margem em junho e medir Brier contra árvore original e taxa de junho em 1–15 de agosto. Exigir redução contra ambas com intervalo pareado abaixo de zero para recomendar piloto. Sem alteração de limiar ou ajustes após o teste.

## Fase 5 | API local v1
Receber um pedido sem identificação, calcular os dois riscos experimentais e informar versão e limitações. Sem gravação, alertas, autenticação ou exposição externa. Validar paridade com agosto, entradas inválidas, repetição e concorrência. Exportar modelos em formato nativo sem dados de pedidos.

## Fase 6 | Painel executivo
Filtrar vendas e logística por ano da compra e UF. Preservar segmentos históricos em seção separada. Simular pela API local. Conferir reconciliação, navegação por teclado, falhas e telas estreitas.

## Fase 7 | Entrega reproduzível
Construir imagem local sem dados brutos. Expor somente em loopback, testar modelo e painel, impedir empacotamento pelo CI em caso de falha. Sem implantação externa.

## Fase 8 | Portfólio
README com demonstração e resultados, arquitetura, guia de reprodução e preparação local para GitHub. Materiais de candidatura separados. Publicação e execução remota dependem de autorização.
