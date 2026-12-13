# Representatividade da carga e prontidão do confronto 20k

**DECISÃO DO PO, 12/12/2026, engenharia B.** Continuidade da #2077, baseline protegida `4c15462c2dc6330ff2186f0017a2f5aa72f7face`, Source `2d310112dc6896176f622b580959f9e601778668`. Objetivo: explicar diferenças de carga/custo, localizar operações remanescentes e concluir por A (correção equivalente integrada e plano fundamentado), B (transferência ao #38 incerta e menor medição/decisão necessárias) ou C (bloqueio com evidências/autorizações mínimas). Uma melhoria isolada ou PR aberta não encerra a rodada.

Não há autorização de campanha/retry científico, consumo/realocação A/P5, acesso local ao pacote #38, TEST ou HML/PROD. Preservar #2076/#2077, critérios, modelo, limiares, margem, política, permissões, isolamentos e todas as evidências/FAILs. B14 permanece indeterminado. Saldo oficial reutilizado: A 30h39min38s, global 17h20min22s, P5 2h23min35s, reserva zero. Engenharia B tem contabilização própria; subtotal hospedado conhecido #2074–#2077 15h04min16s, parcial quanto ao histórico global.

## Limite e pré-registro imutável

Início UTC **2026-12-13T01:57:20.709240+00:00**, correspondente a **12/12/2026 22h57min20s BRT**. Janela única de seis horas, sem renovação; terminar novos ensaios antes de faltar margem de quinze minutos para preservar evidências/limpar. Até dezesseis percursos físicos medidos, incluindo referência preparatória e qualquer interrupção/reprovação. População máxima 8.000 bases, nunca versões no lugar de bases. Cada início/fim é registrado no inventário local; geração/preparo de um percurso que falhe também consome sua posição. Gates de integração são separados, obrigatórios e contabilizados, sem dispensa para caber na janela.

## Matriz curta pré-declarada

Modelo de controle eb07231b/recibo 93bb45f3, superior 0,95, inferior 0,05 e margem 0,5, sem nova frequência/modelo ou gabarito no decisor. Mesmos bytes de modelo por comparação. Sem abertura do #38; nenhuma variação de snapshot foi autorizada por inferência sobre seu tamanho. Snapshot de controle tem 45.402 bytes; tamanho e cardinalidades dos dicionários do #38 continuam desconhecidos nos metadados disponíveis. Sua política nominal histórica é AbstainCandidate, ContextPopulation 11911337, UnpublishedOccurrenceCount 20; isto não informa tamanho ou incidência de abstenção.

| Caso | Desenho | Percursos iniciais | Hipótese |
| --- | --- | ---: | --- |
| L4K64 | 8k bases totais; B1 4k referências CPF, B2 64 consultas dirigidas; restantes completam 16 entregas | 1 referência B1–B16 + 1 atual B1–B2 | Estoque maior com publicações mantidas, comparável ao S512/P64 no mecanismo; não reexecutar os pequenos |
| L4K760 | Mesmo estoque/atributos e 760 consultas em B2 | 1 referência B1–B16 + A/B/B/A B1–B2 | Publicações maiores com estoque mantido; A anterior à #2077, B atual; persistência do ganho com estoque/ledger maiores |
| G8K | Gerador existente seed 31709, dois grupos de 4k, quatro gestores, duas ondas, 16 entregas | 1 referência B1–B16 + 1 atual B1–B16 | Diversidade real dos pedidos/candidatos, reavaliações, versões, histórico e evidência incompleta; separar registros abstidos de candidatos sem registro seguro |

Nove percursos iniciais. Até seis posições adicionais, apenas se o perfil sustentar **uma** otimização residual: A/B/B/A contra a master #2077 no caso pertinente, mais até dois controles de falha realmente afetados; uma posição restante para impedimento/preparo. Todos contam no mesmo teto 16, sem aumentar timeout. Não executar um percurso sem margem conservadora de 35 minutos e quinze de encerramento, ou previsão maior já medida; os timeouts de produto continuam intocados. Não combinar exaustivamente fatores nem repetir os 96 cortes/controles válidos.

Mesma materialização selada, ordem, política, estado inicial e recursos por comparação. Referência preparatória obrigatória para admitir a etapa experimental; nenhuma dispensa de cobertura. O perfil parcial é engenharia sem novo ETAPA_3/4_PASS científico. Casos incompletos mantêm candidatos e denominadores e não viram ausência de candidato. Nenhuma aprovação por INSERT/concessão artificial.

Recursos mantidos: engine Linux existente, SQL descartável 2 CPUs/3072 MiB, SQL memory 2304 MiB, Query Store 128 MiB, aplicação no namespace de rede exclusivo e sem conexão persistente. JornadaLocal/NAS/IBGE preservados. A campanha histórica usava hosted_pilot sem caps Docker explícitos; isso difere da configuração local, e seus picos RSS/disco eram do host, não uso exclusivo do SQL. Hardware efetivo e memória SQL histórica não são inferidos desses picos.

Métricas por corte: versões/origens/Gold/ledger, novas observações e reavaliações, publicações inferiores, candidatos por observação e conjuntos distintos, registros seguros/pontuáveis, candidatos sem registros versus com registros não pontuáveis, fases parentais e subfases não aditivas, CPU/leituras/esperas/planos e instruções dominantes. Texto SQL/dados/IDs privados permanecem somente na área temporária; registros públicos usam códigos fechados, hashes, contagens e digests. Separar instrumentação de trabalho funcional. Aquecimento/ordem/caches/interferência são registrados, sem conclusão causal a partir de uma execução.

Qualquer otimização precisa de equivalência individual/agregada de campos, candidatos, LogOdds/ranking, decisões, concessões/publicações, estoques e denominadores, apenas com normalizações aprovadas. Isolamentos, verificações independentes, constraints/triggers/permissões e falha fechada preservados. Mudança persistente de schema, contrato, privilégio ou semântica vai ao PO antes de ampliar escopo.

## Entrega e previsão

Confrontar os novos recibos com P760/S512/U32, perfis 4k/8k anteriores e B9–B13 históricos, distinguindo medido/diferente/desconhecido. Não chamar perfis antigos de novas medições. Não transferir ganho percentual local ao pipeline #38 inteiro. B14–B16 ausentes não valem zero. Previsão completa inclui geração/preparo, dois braços, Processor/Runner/publicação, avaliador/verificações/instrumentação, 25% e encerramento, com hipóteses/incertezas explícitas. Se insuficiente, propor a menor medição governada, sua pergunta, desenho, limites/custo/reserva — **não executar**. Não repartir jobs ou reaproveitar estado de tentativas sem desenho próprio de custódia.

Documento temático, índice e resumo da #1851 serão sincronizados; histórico e aceites anteriores preservados. Alterações admissíveis só serão concluídas após integração protegida e pós-merge/Diagnostics/gates pertinentes. Mesmo um resultado favorável não autoriza outro 20k.
