# Investigação de desempenho do confronto 20k

Data 11/12/2026. Escopo autorizado pelo PO em engenharia B após a run [48828949587/1](https://github.com/lucianox777/Jornada/actions/runs/48828949587). O [mandato temático](Estudo_Limiar_Inferior_38_20261208.md#mandato-de-investigação-de-desempenho-após-b10) permanece canônico. Estado IMPLEMENTADO e MEDIDO localmente, sem novo aceite científico, ativação ou despacho A/P5.

## Evidência e contabilidade

Artefato 16566866394, ZIP original preservado em [48828949587-1.zip](evidence/V9_Limiar_Inferior_38/48828949587-1.zip), SHA-256 `d99fb781eb8f0f3f0829529648946826c90785be744bcaa8a1806c8e996ab918`. Origem vinculada à run, tentativa 1 e SHA `d0f0d87930f645ef385baea178cd35a4ecff0531`. A run falhou por timeout de 220 minutos no passo físico. B1–B10 da referência permanecem íntegros. Não há recibo de B11 concluído ou do braço experimental. Uma operação de B11 pode ter sido iniciada antes da interrupção; os marcos históricos não determinam sua fase final.

Débito efetivo 13.239 segundos, 3h40min39s. A acumulada 29h09min13s, saldo global 18h50min47s e P5 2h56min21s. Reserva anterior de 234 minutos encerrada pelo custo efetivo. Nenhuma nova reserva A/P5. As regressões de engenharia e CI são contabilizadas separadamente em B.

Os resultados desfavoráveis continuam disponíveis no ZIP. Em B10 a referência tem 4.425 origens INDEFINIDA de 28.965, 16 falsos vínculos de 21.040 versões-fonte aceitas, 16 falsos pares de versões e 577 bases divididas. FDR observado por versão-fonte 0,07605%, por pares 0,07108%. A barreira estatística permanece INDETERMINADA por dependência dinâmica. Valores pontuais não certificam segurança. Não existe comparação entre os dois braços desta tentativa.

## Reconciliação das janelas

[Tempos históricos autenticados](evidence/V9_Limiar_Inferior_38/48828949587-timing.json).

| Corte | Intervalo entre marcadores publicados | Janela interna salva | Fora da janela |
|---|---:|---:|---:|
| B9 | 2.110,526 s | 320,262 s | 1.790,264 s |
| B10 | 2.967,246 s | 408,914 s | 2.558,332 s |

A janela interna era fechada antes de criação/duplicação retrospectiva, serialização progressiva e cálculo da próxima admissão. O avaliador histórico varria todas as primeiras publicações para cada evento, horizonte e grupo e repetia a contagem. Sua complexidade quadrática foi reproduzida fora da custódia. A ausência de estado privado histórico e marcos impede atribuir quantitativamente todo o resíduo de B9/B10 a esse cálculo. A correção não reescreve os tempos antigos.

A nova janela do pai tem fases disjuntas para HTTP, Processor, diagnóstico SQL, autorização, Runner, validação de publicação, snapshot, normalização, qualidade, integridade, métricas de criação e recibos. A soma confere com o total. A serialização final e o callback do recibo ficam entre a janela salva e o marcador publicado. A admissão seguinte usa o tempo completo após esse callback. Fase em andamento e recursos parciais são preservados antes de cada operação demorada.

Os subtempos da sonda separam carregamento, replay independente do calibrador, classificação e censo. São subconjuntos da chamada Runner e não devem ser somados novamente ao total. A fase histórica read-silver-graph incluía o replay independente; a nova separação exige essa ressalva em comparações. O Processor reutiliza os marcos SQL e o evento pós-commit existentes, com limites de observação por lote. Não subtrai polling para fabricar tempo interno.

## Otimização e equivalência do avaliador

Um índice por pessoa-base com ordinais ordenados permite contar publicações de contrapartes no intervalo correto, com busca binária e exclusão da própria origem. Ele é reutilizado entre os horizontes do mesmo corte. Denominadores, multiplicidades, grupos e limites temporais são preservados.

A referência exata anterior está em `tests/scripts/fixtures/threshold_creation_metrics_d0f0d879.py`. Testes confrontam todos os campos dos dezesseis horizontes e grupos, incluindo os extremos temporais e a publicação própria. O benchmark confronta digests das duas implementações, três repetições por tamanho.

| Bases no painel sintético | Histórico, mediana | Indexado, mediana |
|---|---:|---:|
| 200 | 0,296 s | 0,00494 s |
| 400 | 1,154 s | 0,00955 s |
| 800 | 4,779 s | 0,01949 s |
| 1.600 | 19,291 s | 0,04094 s |

[Resultados completos](evidence/V9_Limiar_Inferior_38/creation-metrics-benchmark-31709.json). O painel indexado adicional mediu 0,299/0,704/1,666/4,981 s para 10k/20k/40k/100k bases, três origens por base e dezesseis horizontes. [Recibo](evidence/V9_Limiar_Inferior_38/creation-metrics-large-panel-31709.json). Esse ensaio puro do avaliador não usa modelo, SQL, publicação, população científica ou custódia. Não é execução de escala do produto.

## Perfil físico local

Duas trajetórias B1–B16 completas, seed 31709, população sintética fora da custódia de 160 e 1.000 bases, fixture de engenharia eb07231b. Tempos completos da chamada 212,066 e 389,835 s, incluindo instalação, verificações e limpeza. Os tempos da trajetória não equivalem à soma dos cortes. Query Store habilitado somente na base descartável, sem plano forçado, exportando hashes, contadores e operadores estimados. SQL limitado a dois CPUs e 2.304 MB, contêiner de 3.072 MB e host compartilhado. Query Store adiciona sobrecarga. São entradas prospectivas de diagnóstico, não equivalência individual entre tamanhos ou certificação do #38.

[Resumo por fase/corte](evidence/V9_Limiar_Inferior_38/sql-profile-31709-summary.json) e [contadores completos comprimidos](evidence/V9_Limiar_Inferior_38/sql-profile-31709.json.gz). O driver reproduzível está em `tests/lower38/profile_growth.py`. Instalação e limpeza utilizam o helper existente com rede isolada, sem portas publicadas. Os recursos SQL e arquivos privados temporários foram eliminados ao término. JornadaLocal, NAS e IBGE não foram modificados.

| Fase Runner, 16 cortes | Leituras lógicas, 160 bases | Leituras lógicas, 1.000 bases |
|---|---:|---:|
| Manutenção/consulta de blocking | 1.781.169 | 8.552.218 |
| Leitura Silver | 284.266 | 3.327.891 |
| Vínculo corrente | 232.733 | 1.260.434 |
| Contagem independente de candidatos | 13.631 | 1.406.256 |
| Leitura de candidatos | 21.158 | 2.783.560 |
| identity_map | 22.015 | 235.408 |

São deltas aproximados de estatísticas de instruções SQL, potencialmente aninhadas, não tempo exclusivo ou leituras de disco. Operadores de planos estimados não demonstram por si só varredura evitável. Consultas desaparecidas ou contadores regressivos reprovam o perfil.

No painel 1.000, o estoque cresce de 500 bases em B4 para 1.000 em B12 e há reavaliações distintas. O Runner observado passa de 7,709 para 11,661 s. Em B16 há 1.076 pessoas candidatas, 1.289 registros comparados, 463 pontuáveis e 685 pessoas sem evidência pontuável. O aumento não pode ser isolado como efeito do estoque, pois o universo de trabalho também mudou. Nenhuma evidência incompleta foi convertida em ausência de candidato.

Os marcos SQL do Processor registram 3,127 e 2,956 s de reserva até atualização final em B4/B12, contra observação externa de 7,199/3,174 s. Não são tempos exclusivos de CPU nem prova geral de proporcionalidade. O replay independente do calibrador é diagnosticado separadamente. O cálculo puro de score é pequeno no histórico B10, 0,653 s, frente a 143,094 s lendo candidatos e 95,711 s nas duas manutenções V9 de blocking.

A inspeção localizou consultas independentes de pertinência, contagem e hidratação por observação, além da reconciliação completa do índice com inserções individuais. A verificação independente detecta perda de cobertura e referências ausentes. Não foi removida, compartilhada cegamente nem substituída por cache não autenticado. Não se demonstrou nesta investigação que qualquer varredura específica possa ser eliminada preservando todos esses controles. Esses caminhos ficam identificados para otimização SQL com contraprovas próprias. A correção integrada se restringe ao avaliador e à instrumentação, sem mudança em `Solution/src`, schema, modelo, limiares ou decisões.

## Previsões condicionais, sem admissão

[Memória de cálculo](evidence/V9_Limiar_Inferior_38/forecast-after-48828949587.json), reproduzível por `tests/lower38/forecast_performance.py`. Base observada de dez cortes da referência soma 37,920 minutos na janela interna antiga. Não mede a duração do confronto completo após a correção.

Hipóteses explícitas de planejamento: repetir o formato de oito cortes por grupo de 10k, ambos os braços com o custo da referência, cortes futuros nunca abaixo da janela B10, vinte minutos técnicos para preparo/encerramento e margem de 25%. Sensibilidades adicionais multiplicam pelo estoque relativo ao B10 e pelo volume avaliado, retendo 2.094 reavaliações por grupo anterior. Os pacotes e os efeitos da política experimental podem contrariar essas hipóteses. Custos residuais não medidos do avaliador não estão certificados por esse cálculo.

| Bases por braço | Sem crescimento adicional | Proporcional ao estoque residente | Estoque e avaliações crescentes |
|---|---:|---:|---:|
| 20k | 222,0 min | 236,4 min | 236,5 min |
| 40k | 494,6 min | 767,9 min | 869,9 min |
| 100k | 1.312,5 min | 4.244,0 min | 9.021,2 min |

Esses valores são sensibilidades condicionais, não intervalos de confiança, limites matemáticos ou nova lei de crescimento. Mesmo a hipótese sem crescimento fica acima dos 176,35 minutos P5 restantes para 20k; 40k/100k excedem também o job de 330 minutos. Não há admissão ou promessa de viabilidade. Não foi medida uma trajetória otimizada completa com #38. Não é válido projetar o ganho isolado do avaliador como igual redução do confronto, nem antecipar melhora de qualidade ou custo do braço experimental.

## Validação e limites

Regressões locais focadas preservam o estoque, contagens, recursos, reconciliação temporal e referência histórica. A sonda opt-in compilou sem avisos. Os 32 cortes físicos locais concluídos sustentam a instrumentação e a coleta agregada em engenharia. Os gates da candidata e pós-merge/Diagnostics completam a integração protegida e devem ser vinculados no checkpoint #1851.

Os aceites das etapas 3 e 4 continuam preservados. TEST lacrado. Nenhuma nova medição A/P5 ou execução científica 20k. A barreira estatística parcial continua indeterminada. Nova medição para quantificar a duração efetiva exige decisão do PO e reconciliação de orçamento; a engenharia equivalente permitida não autoriza esse consumo.

## Continuidade SQL em engenharia B — 12/12/2026

Referência protegida 949eb4339, sem reabrir a #2072. Entradas sintéticas prospectivas seladas antes das variantes, seed 31709, fora da custódia científica. Cada comparação conserva todos os dezesseis cortes das etapas 3/4, os censos, as decisões individuais em precisão integral, os cinco estoques e os controles de autorização/publicação. A normalização de papéis só aceita os empates exatos previamente autorizados. Os recibos desfavoráveis e as falhas instrumentais permanecem em [sql-engineering](evidence/V9_Limiar_Inferior_38/sql-engineering/).

A candidata preserva a consulta produtora e a conferência independente do universo. A segunda consulta reexecuta a união original, retorna o conjunto completo e calcula COUNT_BIG no SQL; troca de UUID com contagem igual é recusada. Os atributos Gold são hidratados uma vez por UUID autenticado no mesmo SNAPSHOT, remontando todos os slots originais. A reutilização de entradas integralmente idênticas dura apenas a chamada. Nenhum denominador, escore, participação de versão ou verificação independente é removido. A manutenção V9 usa inserções e exclusões em lotes delimitados, na transação original, com CheckConstraints e FireTriggers.

O transporte concatenado de dezesseis consultas heterogêneas provocou recompilações e foi rejeitado. A assinatura de parâmetros por observação voltou a ser estável. A alternativa PAGE/índice por valor também não foi adotada: seus custos não melhoraram consistentemente os dois braços. Não há alteração de DDL canônico nesta candidata.

| Painel 4k, soma B1–B16 | Referência etapa 3 / 4 | Hidratação e lotes etapa 3 / 4 |
|---|---:|---:|
| Chamada completa, s | 984,01 / 928,30 | 807,51 / 824,16 |
| Leitura Gold, s | 242,209 / 143,906 | 125,036 / 79,174 |
| Blocking antes da leitura, s | 90,593 / 100,101 | 75,319 / 85,152 |
| Blocking na publicação, s | 122,977 / 137,574 | 87,386 / 105,165 |

As fases internas são subconjuntos da chamada; não somar novamente os níveis. A etapa 4 da candidata criou 432 identidades pelo inferior e consumiu dezesseis concessões pelo Runner. Todas as variantes físicas terminaram equivalentes, sem converter a fixture em prova científica do #38. Os recursos são do host compartilhado: picos SUM_RSS aproximadamente 1,87/1,98 GB na referência e 2,02/2,18 GB na candidata, não memória exclusiva do processo. Query Store pode perder metadados entre leituras; somente deltas completos entram nos totais, e os demais ficam INCOMPLETOS, nunca zero.

A previsão vinculada ao build de hidratação 04 aplica o pior quociente de cada fase entre os dois braços, preserva o custo histórico das fases não alteradas, inclui as verificações antes fora da janela, encerramento e margem de 25%. Resultado condicional para os dois braços: 20k 188,27–199,74 min; 40k 408,33–706,54 min; 100k 1.109,95–7.235,65 min. O saldo P5 de 176,35 min não admite sequer o cenário mais favorável de 20k. São sensibilidades de planejamento, não intervalos de confiança ou leis de crescimento. O controle difere do #38, os estoques maiores não foram medidos e a hipótese de custos iguais dos braços não garante a trajetória real.

A análise identificou ainda o digest físico do blocking como consumidor relevante: 24,90 milhões de leituras lógicas e 117,59 s de CPU em 106 execuções nos doze cortes com delta completo da referência etapa 3. A candidata seguinte transmite o mesmo JSON SQL ordenado e calcula o mesmo SHA-256 sobre UTF-16LE em fluxo delimitado, sem reserialização. Oráculo SQL original, Unicode, nulos e rollback já passaram; o efeito sobre o runtime completo está em avaliação. O microbenchmark mostrou menor tempo e IO SQL, com maior CPU no cliente. Não se atribui ao novo código a previsão do build 04 nem se declara economia total de CPU.

A/P5: débito novo zero, saldo 2h56min21s. Todo trabalho desta seção é engenharia B; nenhuma campanha científica foi despachada. JornadaLocal, NAS e IBGE permanecem preservados; TEST lacrado.

## Runtime final e painel progressivo de 8k

O runtime final usa RPC unitário com dois SELECTs independentes e reutiliza somente consultas e bindings textuais exatamente iguais no mesmo SNAPSHOT. Observações brutas diferentes continuam sendo pontuadas, classificadas e contabilizadas separadamente. A prova SQL do conjunto e COUNT_BIG não recebe UUIDs ou contagens do produtor. Bindings não suportados seguem sem essa reutilização. A [fundamentação e os controles](Estudo_Limiar_Inferior_38_20261208.md#continuidade-da-engenharia-sql-após-a-2072) registram o escopo e as alternativas rejeitadas.

Doze trajetórias finais de 160, 4.000 e 8.000 bases completaram 192 cortes. Todos os confrontos individuais, censos, métricas e cinco estoques foram equivalentes, sob as normalizações técnicas previamente autorizadas. A auditoria dirigida conferiu 746/654 observações pelo leitor canônico original. A etapa 4 de 8k produziu 860 criações pelo inferior e dezesseis concessões consumidas pelo Runner em cada runtime. São provas de engenharia com fixture eb07231b; os aceites anteriores com #38 permanecem preservados.

| Painel 8k, soma B1–B16 | Referência etapa 3 / 4 | Candidata etapa 3 / 4 |
|---|---:|---:|
| Chamada completa, s | 1.753,19 / 2.374,98 | 1.241,64 / 1.338,55 |
| Leitura Gold, s | 414,851 / 852,433 | 95,358 / 136,289 |
| Blocking antes da leitura, s | 177,557 / 225,374 | 119,213 / 140,086 |
| Blocking na publicação, s | 266,730 / 333,598 | 149,350 / 174,415 |
| Ledger progressivo, s | 58,455 / 77,404 | 53,227 / 69,239 |
| Leitura Silver, s | 8,444 / 7,580 | 8,652 / 8,128 |
| Origens seguras, s | 8,117 / 8,206 | 6,963 / 6,583 |

Não há melhora universal: Silver ficou ligeiramente mais lento nesse painel. Os planos já encontram os índices de origem corrente e CPF/UUID do identity_map; não se adicionou índice redundante a partir de contagens heurísticas. A variação observada de Silver/origens não sustenta atribuição causal exclusiva. Os planos e deltas completos/incompletos estão preservados nos recibos.

[Recibo 8k](evidence/V9_Limiar_Inferior_38/sql-engineering/lookup-8000-equivalent.json.gz), [resumo por fase/corte](evidence/V9_Limiar_Inferior_38/sql-engineering/lookup-8000-summary.json.gz), [dimensões seladas dos pacotes](evidence/V9_Limiar_Inferior_38/sql-engineering/lookup-8000-package-dimensions.json) e [custos com denominadores](evidence/V9_Limiar_Inferior_38/sql-engineering/lookup-8000-cut-costs.json.gz). As 8.000 bases correspondem a 18.618 versões-pessoa de entrada, incluindo confirmações; não equivalem ao mesmo número de observações físicas ou decisões probabilísticas. As tabelas distinguem pacote novo, estoque completo/parcial, avaliadas e os cinco censos. Pacotes maiores e composições diferentes entre painéis impedem inferir uma lei de crescimento apenas pela comparação das somas.

O microbenchmark de hash mostrou igualdade com o SQL original até 128k chaves, inclusive Unicode, nulos, precisão de datas e surrogate armazenado em SQL. O teste físico RF1936 confirmou oráculo, triggers e rollback. O hash em fluxo reduz IO SQL, mas aumenta CPU cliente; essa transferência de custo não é declarada economia de CPU total. O teste de leitura síncrona não mostrou benefício e foi descartado. Lotes homogêneos maiores e índices/compressão também ficaram fora do runtime final. Todos os resultados desfavoráveis continuam versionados.

## Previsão e decisão de admissão

A fórmula v2 mantém a margem vigente e explicita o encerramento: `(trabalho dos dois braços + preparo) × 1,25 + 15 min`. O preparo tem piso de cinco minutos e considera duas caudas de chamada escaladas pelo tamanho, incluindo diagnósticos locais adicionais. O [preparo histórico autenticado](evidence/V9_Limiar_Inferior_38/sql-engineering/historical-preparation-and-closure.json) registra 24 s antes do passo físico e limite superior de 142 s na preparação interna até B1, já incluindo avaliação fora da primeira janela. Um único runner não garante o tempo futuro de cache/rede; os três segundos finais de uma falha não substituem a reserva de quinze minutos. Quatro testes conferem a aritmética e impedem que uma cauda grande consuma essa reserva.

| Bases por braço | Previsão pelo painel 8k, ambos os braços | Limitação |
|---|---:|---|
| 20k | 157,32–166,52 min | Cabe no cenário desse painel; falta confirmação com #38 |
| 40k | 340,49–579,47 min | Supera 330 min/job e o saldo P5 |
| 100k | 899,14–5.808,02 min | Supera os limites; nenhuma viabilidade demonstrada |

[Previsão 8k v2](evidence/V9_Limiar_Inferior_38/sql-engineering/forecast-lookup-8000-v2.json.gz). O método foi pré-declarado para o maior painel completo; não seleciona o painel pelo tempo favorável. A [sensibilidade 4k v2](evidence/V9_Limiar_Inferior_38/sql-engineering/forecast-lookup-4000-v2.json.gz) permanece em 169,42–179,24 min e ultrapassa P5 no cenário conservador. Não ocultar essa diferença nem declarar garantia orçamentária. São extrapolações condicionais de um vencedor de controle para #38, não intervalos estatísticos, certificação de risco ou conclusão física de escala. As previsões v1 permanecem históricas e são sucedidas pela fórmula explícita v2.

A folga do maior painel é aproximadamente 9min50s frente a 2h56min21s. A validação operacional com #38 exige decisão específica de nova medição e sua admissão, sem reutilizar permissões restritas de tentativas encerradas. Nenhuma campanha foi despachada. Para 40k/100k, rever desenho, custos de prefixo/custódia e orçamento antes de qualquer decisão; não reduzir universo, proteções ou cobertura para caber.

Os painéis finais somam 10.334,606 s de janelas locais (2h52min14,606s), sem duplicar fases internas. O [inventário parcial de chamadas locais](evidence/V9_Limiar_Inferior_38/sql-engineering/local-call-inventory-partial.json) inclui também protótipos, deduplicando cópias; não substitui o contador global B e exclui compilações, testes componentes, CI e custos sem janela registrada. SUM_RSS compartilhado da candidata 8k chegou a 3,03 GB. Materiais individuais temporários, SQL e contêineres exclusivos foram descartados, com raiz privada vazia ao encerrar.

Regressões: 2.523 testes C# unitários sem skips; controles Python de previsão, comparação e Query Store; oráculos SQL físicos e os painéis completos. CI candidata, squash protegido, pós-merge e Diagnostics devem ser vinculados ao SHA integrado no checkpoint. A/P5 segue com novo débito/reserva zero, saldo 2h56min21s; A acumulada 29h09min13s e saldo global 18h50min47s. #38, parâmetros, critérios, JornadaLocal, NAS e IBGE preservados; TEST lacrado.
