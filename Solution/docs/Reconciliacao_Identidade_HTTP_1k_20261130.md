# Censo de identidade da §4.3 no E2E HTTP 1k

**Decisão do PO de 30/11/2026.** Reconciliar os recibos existentes da seed 355 e acompanhar a execução integral pré-registrada em 7298902949. A proporção de origens INDEFINIDAS é diagnóstica. Permanecem vigentes o vencedor #38, os critérios de aceite e a política D. Este registro mede o comportamento operacional em DEV com dados sintéticos.

**MEDIDO e conferido na candidata #1970.** Run 46561154255/1, SHA `e6eda417762dd524d473abc9552b90438613ee1b`, artefato 15446685065. O SHA-256 do ZIP baixado coincide com o digest do GitHub, `d70bbbf3fb3ff5e147247664b18020588137a55d1b73f04bcb2c5c2b6854b0d2`. Os recibos de censo, estados, FN, grafo consumido, escores e decisões se referem ao primeiro FULL publicado na mesma coorte. [Tentativa](https://github.com/lucianox777/Jornada/actions/runs/46561154255/attempts/1) · [Artefato agregado](https://github.com/lucianox777/Jornada/actions/runs/46561154255/artifacts/15446685065)

## Pessoas, origens e versões

| Unidade | Antes ou universo | Depois do primeiro FULL |
|---|---:|---|
| Pessoa-base do gabarito | 1.000 | 485 integralmente resolvidas, 0 parcialmente resolvidas, 515 sem resolução |
| Origem persistente por gestor | 1.957 | 673 REFERENCIA (34,39%) e 1.284 INDEFINIDA (65,61%) |
| Versão-fonte nas duas ondas | 2.349 | 821 resolvidas e 1.528 sem resolução |
| Versão sem CPF avaliada pelo Runner | 2.034 | 191 associações existentes, 315 novas identidades e 1.528 decisões INDEFINIDA |
| Pessoa publicada em Gold e Serving | 1.769 em cada superfície após o FULL | 485 UUIDs de referência com ao menos uma versão resolvida |

Antes do FULL havia 258 origens REFERENCIA e 1.699 PROVISORIA. As 258 referências permaneceram. Das provisórias, 415 chegaram a REFERENCIA e 1.284 a INDEFINIDA. As 315 versões com CPF tiveram identificação determinística. O censo por gestor contou 673 projeções de pessoas de referência nas quatro visões.

A classificação por pessoa-base pode ser reconstruída sem microdados. O censo registra zero fusões e zero pessoas-base divididas entre UUIDs resolvidos. Assim, os 485 UUIDs com versões resolvidas representam 485 bases distintas. Uma base parcialmente resolvida produziria ao menos um FN com um extremo RESOLVIDO. O diagnóstico enumera todos os 1.842 FN e nenhum par traz esse extremo em `byLeaderReasonPair`. Logo, as 485 bases são integralmente resolvidas. Como verificação independente da conta, a distribuição de FN por tamanho da base corresponde a 187, 156, 95, 38, 13 e 2 bases sem resolução de tamanhos 2 a 7, respectivamente (pares divididos por n(n−1)/2). São 491 bases com 1.504 versões. As 24 versões sem resolução restantes são de bases unitárias, totalizando 515. [Censo](../scripts/v9-e2e-1k-identity-census.py) · [Diagnóstico de FN](../scripts/v9-e2e-1k-fn-oracle.py)

## Pares de versões e denominadores

A comparação cobre todos os pares não ordenados de versões distintas. Verdadeiro significa pertencer à mesma pessoa-base do gabarito. Predito positivo exige um UUID de referência comum e ambos os extremos resolvidos. Esse universo inclui versões de ondas diferentes, do mesmo gestor e pares que não passaram pelo blocking.

| Medida | Numerador e denominador | Resultado |
|---|---|---:|
| TP | 563 pares recuperados entre 2.405 verdadeiros | 563 |
| FP | 0 pares de bases distintas entre os 563 publicados | 0 |
| FN | 1.842 pares ausentes entre os 2.405 verdadeiros | 1.842 |
| Recall | TP / (TP + FN) = 563 / 2.405 | 23,4096% |
| FDR observado por par | FP / (TP + FP) = 0 / 563 | 0% |
| FPR observado por par | FP / (FP + TN) = 0 / 2.755.321 | 0% |

O universo tem 2.349 × 2.348 / 2 = 2.757.726 pares. Subtraindo 2.405 positivos verdadeiros restam 2.755.321 negativos verdadeiros no gabarito. Todos são TN nesta tentativa. As taxas descrevem apenas esta coorte.

## Candidatos, escores, abstenções e FN

O oráculo independente confirmou as 1.702 arestas Silver consumidas, suas 3.404 direções pontuadas, 1.299 grupos, 159 pessoas-candidatas no contador do oráculo, 297 escores por registro Gold e o rank e a decisão R1 das 2.034 observações. A igualdade entre o grafo efetivo e o replay independente foi verificada nos recibos `actual-graph`, `membership` e `scalar`. O campo `candidateEdgeScoreOracleVerified=false` no recibo de identidade delimita o que aquele censo isoladamente verifica.

- **Publicação por versão.** Das 1.528 abstenções, 1.167 registraram R1 sem indício, 93 candidato Silver não resolvido, 24 evidência abaixo do limiar, 238 propagação da indefinição na origem e 6 candidato sem associação no corte de vigência. As duas últimas categorias descrevem a aplicação da política de publicação.
- **Busca por par verdadeiro perdido.** Dos 1.842 FN, 1.576 tinham aresta Silver verdadeira direta, 22 não tinham essa aresta entre gestores distintos e 244 ligavam versões do mesmo gestor, fora do grafo direto. Nenhuma dessas pessoas-base tinha referência com CPF pré-FULL. Uma aresta encontrada não garante evidência suficiente para a associação.
- **Decisão dos líderes nos extremos dos FN.** Em 1.692 pares, ambos eram R1 sem indício. Em 79, um extremo estava sem indício e o outro tinha candidato Silver não resolvido. Em 42, ambos tinham candidato não resolvido. Em 29, ambos estavam abaixo do limiar. Esses quatro grupos são disjuntos. A decomposição por grafo e a decomposição por decisão descrevem os mesmos 1.842 pares. Os agregados não identificam uma causa contrafactual exclusiva para cada FN.
- **Implementação.** O replay de candidatos, escores e decisões não encontrou divergência nos itens confrontados. O contraste de leitura pós-FULL recuperou 0/1.842 pares. A prova física de um segundo FULL tem recibo próprio na #1971.

## Comparação permitida com a Fase A

Na Fase A.1, o FULL 1k da seed 355 registrou 2.034 elegíveis e 297 escores por registro Gold, iguais aos contadores de mesma unidade neste FULL. No baseline físico 1k com as duas ondas, o relatório registra os mesmos 563 TP, 0 FP e 1.842 FN por par de versões. A comparação demonstra coincidência desses agregados. A Fase A 10k mediu também FDR por versão-fonte aceita (6/4.265), em outro volume e denominador. Não há base para usar essa fração como referência do FDR por par desta execução. [Relatório da Fase A](Relatorio_V9_Ensaio_10k_20261125.md) · [Paridade 1k](https://github.com/lucianox777/Jornada/actions/runs/45731411420)

## Recuperação após POISON em produção

**DECIDIDO pelo PO, bloqueio de produção.** A recuperação da #1970 permanece limitada a DEV. Produção exige a mesma elegibilidade e verificação física do SHA-256 da Bronze, papel operacional de menor privilégio sem alteração direta de tabelas, autorização com referência à correção e auditoria persistentes. A operação deve ser serializada e idempotente sob concorrência, desconexão e reinício, preservar lotes concluídos em entregas multilote e aplicar teto ou escalonamento para autorizações sucessivas. Preservar integralmente as falhas, autorizações, quarentena, recusas de pacotes inválidos e decisões de identidade. O aceite exige testes positivos e negativos com o papel de operador. A interface da #1968 pode ser integrada depois. [Bloqueio de produção #1972](https://github.com/lucianox777/Jornada/issues/1972)

## Verificação na master da #1970

**VALIDADO no escopo funcional 1k do pré-registro 7298902949.** A execução integral 46563050630/1 corresponde à master `2088cde7c73a8a6402c9117ac58aa14e38989823`. O artefato 15447476069 tem SHA-256 `4c5e1aff7088bac72a5127689917d02c1954c6e54df2f044286c7d1a54bca91c` conferido. As dez etapas instrumentadas passaram, inclusive custódia, isolamento e limpeza. A cadeia funcional registra um FULL, oito entregas, 1.000 pessoas-base, 2.349 versões, duas tentativas do lote recuperado e os mesmos dois cortes nas 1.957 origens. A avaliação final do workflow terminou em **FAIL** pelos requisitos de cobertura em aberto, entre eles o segundo FULL e o 10k no mesmo caminho. O recibo conserva ambos os marcos globais em aberto. [Pré-registro](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7298902949) · [Recibo integral](https://github.com/lucianox777/Jornada/actions/runs/46563050630/artifacts/15447476069)

A execução automática física 46562988387/1 no mesmo SHA publicou o censo detalhado. Conferido o SHA-256 `6e5a7da24eb1a69c084ed35b2c927a8aad5acce6100c4fe7eae03a4079db088e` do artefato 15447141676. A comparação com 15446685065 encontrou igualdade completa nos recibos de FN, censo de pessoas e oráculo escalar. Os demais recibos reproduziram os estados, decisões, métricas por par e contagens de arestas, direções, grupos e escores. Os IDs das execuções, os selos das ondas e os digests de grafo e agrupamentos diferem entre as tentativas. Cada oráculo conferiu os objetos da sua própria tentativa. O recibo manual publica um resumo das etapas e o automático preserva os agregados detalhados em execução distinta. [Censo físico da master](https://github.com/lucianox777/Jornada/actions/runs/46562988387/artifacts/15447141676)
