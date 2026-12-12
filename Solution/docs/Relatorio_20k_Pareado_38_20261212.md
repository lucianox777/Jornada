# Confronto pareado 20k com #38 — resultado parcial de 12/12/2026

**MEDIDO, incompleto. Não é aceite integral nem certificação estatística.** A [run 48993654671/1](https://github.com/lucianox777/Jornada/actions/runs/48993654671), no SHA `ed741053620cc7b6bc967cc12d2c28ac60b64c4c`, completou os dezesseis cortes da referência e treze do experimento. O processo filho falhou no Runner de **experimental B14**; B15/B16 não executaram. O upload e a limpeza passaram. A tentativa única autorizada está encerrada; nenhum retry ou outra escala foi despachado.

## Origem, autenticação e integridade

O [pré-registro 7654822472](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7654822472) precede o despacho. A #2074 foi integrada com cinco checks candidatos e cinco pós-merge aprovados. CI 48989965609/1: 16 jobs aprovados, cinco skips por impacto, zero falhas. Diagnostics 48991323757/1 vinculado diretamente à CI original/attempt/SHA; [ZIP preservado](evidence/V9_Limiar_Inferior_38/48991323757-1.zip), SHA-256 `cc33603a23f4f234acd5509d2bae18498874b3339a948371af9a0d6f3b588e3a`. As seis regressões automáticas, inclusive ampla 48989965516, passaram. Windows e validação independente não dispararam neste impacto e não são tratados como novos PASS.

Artefato **16629390867**, nome `threshold-contrast-ed741053620cc7b6bc967cc12d2c28ac60b64c4c-48993654671-1`, [ZIP original preservado](evidence/V9_Limiar_Inferior_38/48993654671-1.zip). Digest calculado diretamente igual ao publicado pelo GitHub: **`189a107f048ea20431f853d18ee931e43853cead2289cac48be8d27db5c1315a`**. O único membro é `threshold-contrast.json`. Origem, run, attempt, SHA, runtime, modelo, configuração e seal foram conferidos; [manifesto de autenticação e contabilização](evidence/V9_Limiar_Inferior_38/48993654671-authentication.json).

- Runtime `95b24dc43f297d0a4f726c75d00112948a485e98`, igual à #2073.
- #38 operacional `6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee`; etapa oficial de custódia aprovada, com envelope e os dois hashes científicos, sem recuperação local do pacote privado.
- Configuração `091f48097072fd396a9c66f1acce08a5554cfb3e53ab2fb8e9d9706ee7358cb0`; inferior 0,05, superior 0,95, margem 0,5.
- Seed 41709; seal agregado `03bed91255425f1a2c0875d92a5b1f90d9f8e236ab60562f77d2313aa61ab7fe`. Uma materialização prospectiva, dois grupos de 10k, mesmas entradas/ordem/gabarito nos dois braços. Não se afirma igualdade física com tentativas históricas de outras chaves efêmeras.

Foram conferidos 29 recibos ordenados, **145 digests** dos cinco estoques, censos/evaluated e o balanço das fases de cada corte. A referência não consumiu autorização inferior; o Runner consumiu as treze concessões correspondentes aos treze recibos experimentais completos. Os controles de publicação, ledger, índice, Gold/Serving e integridade executados antes de cada recibo completo passaram. O conteúdo individual e os estados SQL não foram exportados: a conferência externa autentica os agregados e a procedência, não reabre a custódia.

A referência terminou com 20.000 bases presentes, 38.619 origens e 46.659 versões observadas em Silver. No último corte experimental completo há as mesmas 20.000 bases presentes e 38.619 origens, mas apenas 43.723 versões observadas; a segunda onda não terminou. Bases presentes não equivalem a pessoas-base completas. A massa 20k não contém fatos; a prova factual anterior permanece no 1k e não é novamente atribuída a esta tentativa.

## Falha e limites do diagnóstico

O recibo registra `ENGINEERING_CHILD_FAILED`, stage 4, cut 14, phase `runner`. HTTP, Processor, diagnóstico do Processor e emissão da concessão completaram seus marcos iniciais em B14. Às **14h16min58,586 BRT** entrou a chamada do filho; o erro público `THRESHOLD_CONTRAST_INCOMPLETE` ocorreu às **14h18min59,317**, 120,731 s depois. Essa janela inclui filho e retorno/desmontagem; não prova tempo SQL exclusivo.

A causa raiz específica **permanece indeterminada**. O adaptador do harness grava stderr em `error.private` e exporta diagnóstico de exceção somente no modo local `profile_input`; no modo hospedado, resta apenas o código genérico. Os marcos internos da sonda são serializados depois do retorno bem-sucedido do Runner. Não existe, portanto, evidência preservada da fase interna, número SQL ou guarda que disparou em B14. A proximidade de 120 s e o custo crescente de leitura Gold tornam timeout uma hipótese, não conclusão. Não houve sinal de timeout do job, encerramento por orçamento ou prova de violação de uma regra de identidade. Também não se pode atestar o rollback ou a ausência de publicação parcial de B14 apenas pelo erro do filho.

**Classificação comprovada:** interrupção técnica de um processo filho na janela do Runner, com cobertura incompleta. A separação entre instrumento, runtime e infraestrutura exige evidência adicional. Não é legítimo chamar o job de aprovado, atribuir a falha ao algoritmo, alterar timeouts ou corrigir uma consulta sem confirmação. Os materiais privados foram corretamente descartados; não tentar reconstruí-los de forma não autorizada.

**Próxima proposta técnica, ainda sem nova medição:** em engenharia B, reaproveitar o classificador sanitizado e os marcos existentes para preservar fase/categoria/número SQL permitido/guarda conhecida antes do descarte, sem mensagem, parâmetros, registros, caminhos privados ou credenciais; cobrir falha do filho com contraprova local. Investigar leitura Gold e contexto de candidatos em base sintética descartável, mantendo a conferência independente e provando equivalência de qualquer otimização. Não aumentar timeout ou dispensar guarda para obter PASS. Outra campanha A/P5 exige nova autorização e previsão revisada; o saldo não constitui autorização.

## Comparação no trecho pareado B1–B13

As comparações abaixo usam **B13 de ambos os braços**, mesma população e mesmo ponto de admissão. Os B14–B16 da referência ficam preservados, sem compará-los ao B13 experimental como se fossem o mesmo corte. Os denominadores de elegibilidade podem divergir por propagação anterior à primeira elegibilidade; não foram reduzidos para favorecer o experimento.

| Indicador no B13 | Referência | Experimental | Diferença absoluta | Relativa |
| --- | --- | --- | --- | --- |
| Origens INDEFINIDA | 7077 | 5723 | -1354.000 | -19.13% |
| Aceites fonte | 26825 | 28173 | +1348.000 | +5.03% |
| Falsos aceites fonte | 21 | 10 | -11.000 | -52.38% |
| TP por pares | 31934 | 29340 | -2594.000 | -8.12% |
| FP por pares | 28 | 11 | -17.000 | -60.71% |
| FN por pares | 7767 | 10361 | +2594.000 | +33.40% |
| Bases divididas | 828 | 979 | +151.000 | +18.24% |
| Bases em destinos misturados | 14 | 6 | -8.000 | -57.14% |
| Destinos misturados | 7 | 3 | -4.000 | -57.14% |
| Versões por propagação | 3877 | 4056 | +179.000 | +4.62% |
| Criações acumuladas | 13573 | 16147 | +2574.000 | +18.96% |
| Duplicatas imediatas (todas criações) | 181 | 232 | +51.000 | +28.18% |
| Contrapartes retrospectivas (todas criações) | 8227 | 8084 | -143.000 | -1.74% |

INDEFINIDA: **7.077/38.619 = 18.3252%** contra **5.723/38.619 = 14.8191%**, redução de **3.5060 p.p.**; esse B13 não substitui o indicador pré-registrado no B16, indisponível. Recall por fonte: **20.865/27.214 = 76.6701%** contra **19.348/27.150 = 71.2634%**. Recall por pares: **31.934/39.701 = 80.4363%** contra **29.340/39.701 = 73.9024%**. A redução de pendências veio acompanhada de **151 bases divididas adicionais** e de perda de recall; menos pendências não equivale a melhor consolidação.

FDR observado por fonte: **21/26.825 = 0.0783%** contra **10/28.173 = 0.0355%**. Por pares: **28/31.962 = 0.0876%** contra **11/29.351 = 0.0375%**. As trajetórias dependentes continuam com `STATISTICALLY_INDETERMINATE`; não há aprovação da barreira estatística pelo ponto observado abaixo de 1%.

O ramo inferior registrou **2.578 origens** com primeiro evento `NOVA_IDENTIDADE` até B13, deduplicadas por origem; esse contador não informa a quantidade de UUIDs novos distintos, com **33/2.578 = 1.2801%** duplicatas imediatas e **120/2.578 = 4.6548%** contrapartes retrospectivas. São relógios distintos, não somados como uma taxa única. Ambos os limites superiores permanecem nulos por dependência dinâmica. A referência criou zero pelo ramo inferior, portanto seu FOR desse ramo é não calculável, não zero. **Limitação do relógio do avaliador:** `StockHistory` reconstrói a referência representada a partir do snapshot do corte anterior e registra a primeira publicação por ordinal de corte. Os contadores preservados não provam a ordem individual entre publicações determinísticas do Processor e criação probabilística dentro do mesmo corte. Não interpretar esses valores como uma auditoria de FOR por instante exato; um controle desse caso deve preceder inferência ou certificação futura, sem alterar retroativamente os contadores. O FOR TRAIN de 0,05 não certifica esta trajetória.

| Grupo | Braço em B13 | Pendentes/origens | Recall fonte num/den | FDR fonte FP/aceites | Pares TP/FP/FN | Bases divididas | Criações inferior | Dup. imediatas inferior | Contrapartes posteriores inferior |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | referência | 1759/19357 | 11976/13742 | 11/15306 | 20975/7/2998 | 471 | 0 | 0 | 0 |
| 1 | experimental | 1517/19357 | 11076/13768 | 6/15543 | 19275/7/4698 | 525 | 937 | 14 | 40 |
| 2 | referência | 5318/19262 | 8889/13472 | 10/11519 | 10959/8/4769 | 357 | 0 | 0 | 0 |
| 2 | experimental | 4206/19262 | 8272/13382 | 4/12630 | 10065/4/5663 | 454 | 1641 | 19 | 80 |

As quatorze incidências cruzadas entre grupos do B16 de referência correspondem ao mesmo conjunto de pares incidentes em ambos os grupos; não somar as duas representações. A tabela por grupo acima usa pares internos; o total global também inclui pares entre grupos. Ver [diferenças completas por corte/grupo, com valores absolutos e relativos](evidence/V9_Limiar_Inferior_38/48993654671-paired-differences.json.gz) e [CSV dos 29 cortes](evidence/V9_Limiar_Inferior_38/48993654671-cuts.csv). As séries históricas e os resultados desfavoráveis permanecem íntegros.



Censo acumulado no trecho pareado (incidências por observação/reavaliação, não pessoas-base distintas):

| Unidade | Referência B1–B13 | Experimental B1–B13 |
| --- | --- | --- |
| CandidatePeople | 101444 | 142801 |
| ComparedRecords | 133642 | 124896 |
| PeopleWithoutScoreableEvidence | 2 | 47165 |
| ScoreableRecords | 133640 | 124894 |
| SecureRecords | 133642 | 124896 |
| reevaluations | 33352 | 25195 |
| evaluated | 67826 | 59490 |

Os limiares, escores e denominadores não foram adaptados ao resultado. Pessoas candidatas sem evidência pontuável continuam no censo e não são transformadas em ausência comprovada de candidato.

## Estado das barreiras

| Barreira | Resultado demonstrado |
| --- | --- |
| Origem, hashes, modelo/configuração e custódia | Conferidos; descarte aprovado |
| Censo, concessões e oráculos de publicação/estoque | Aprovados nos 29 cortes completos; B14 experimental não possui recibo final |
| Cobertura integral dos dois braços | REPROVADA/incompleta: faltam recibos experimentais B14–B16 |
| FDR/FOR por limite estatístico | INDETERMINADA na trajetória dependente; valores pontuais não habilitam política |
| Propagação | Contagens e guardas de coerência na origem preservadas; propagação fiel para destino misturado continua erro e aparece nos pares, não é presumida correta |
| Desempenho líquido | Desfavorável no trecho pareado, com custo adicional de Runner e leitura Gold; causa específica do erro não comprovada |

## Desempenho observado, sem dupla contagem

| Corte | Pendentes ref. | Pendentes exp. | Janela completa ref. (s) | Janela completa exp. (s) | Runner ref. (s) | Runner exp. (s) |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | 159 | 2 | 90.477 | 214.175 | 25.956 | 149.271 |
| B2 | 650 | 127 | 76.040 | 388.613 | 39.725 | 351.677 |
| B3 | 1220 | 710 | 79.113 | 276.029 | 41.062 | 237.281 |
| B4 | 1823 | 1539 | 116.653 | 230.166 | 46.867 | 189.706 |
| B5 | 1790 | 1528 | 60.113 | 71.763 | 36.218 | 46.963 |
| B6 | 1782 | 1525 | 60.767 | 73.109 | 36.399 | 48.032 |
| B7 | 1769 | 1521 | 61.946 | 73.324 | 37.079 | 47.828 |
| B8 | 1761 | 1517 | 63.220 | 75.976 | 38.043 | 49.950 |
| B9 | 3052 | 2051 | 97.220 | 747.092 | 52.874 | 701.800 |
| B10 | 4425 | 3049 | 115.457 | 527.272 | 69.143 | 479.688 |
| B11 | 5791 | 4317 | 122.316 | 413.443 | 74.393 | 363.869 |
| B12 | 7120 | 5738 | 135.882 | 366.762 | 85.776 | 315.148 |
| B13 | 7077 | 5723 | 105.682 | 192.965 | 71.607 | 156.935 |
| B14 | 7060 | sem recibo | 104.281 | n/a | 68.685 | n/a |
| B15 | 7044 | sem recibo | 108.758 | n/a | 72.413 | n/a |
| B16 | 7030 | sem recibo | 106.437 | n/a | 70.082 | n/a |

No trecho pareado, a janela completa somou **1.184,886 s** na referência e **3.650,689 s** no experimento (**+208,10%**); Runner inclusivo **655,143 s** contra **3.138,150 s** (**+379,00%**). A leitura Gold marcada no filho somou **61,500 s** contra **409,602 s**. Essas comparações são observacionais, em braços sequenciais, com estoques já diferentes pelo tratamento; não demonstram regressão semântica ou de classe A por si sós. A deterioração material deve ser investigada, sem ocultar o efeito líquido desfavorável.

| Fase parental B1–B13 | Ref. (s) | Exp. (s) | Delta (s) | Relativo |
| --- | --- | --- | --- | --- |
| authorization | 0.012 | 0.745 | +0.734 | +6276.59% |
| canonicalization | 31.260 | 35.180 | +3.920 | +12.54% |
| creation-metrics | 2.557 | 2.967 | +0.410 | +16.03% |
| http | 1.675 | 1.738 | +0.064 | +3.80% |
| integrity | 0.775 | 0.789 | +0.014 | +1.84% |
| processor | 385.752 | 355.479 | -30.273 | -7.85% |
| processor-diagnostics | 0.644 | 0.673 | +0.029 | +4.57% |
| publication-validation | 35.215 | 37.947 | +2.732 | +7.76% |
| quality | 8.193 | 8.519 | +0.326 | +3.98% |
| receipts | 0.012 | 0.025 | +0.013 | +111.68% |
| runner | 655.143 | 3138.150 | +2483.007 | +379.00% |
| snapshot | 63.650 | 68.477 | +4.827 | +7.58% |

As fases parentais são disjuntas e reconciliam exatamente cada corte. Intervalos internos como leitura Gold, publicação e manutenção do índice são **subconjuntos de Runner**, não são somados novamente ao total. O JSON pareado contém todos os intervalos, inclusive publicação/recomposição/indexação e os observadores independentes. No trecho B1–B13, os intervalos com marcadores `full-publication`/`publish-*` somam 315.695/2440.914 s (referência/experimento); os demais intervalos internos observados somam 337.473/695.384 s. Ambos são partições do relógio do filho, com instrumentação incluída, não novas parcelas a adicionar ao tempo parental do Runner. Nos treze cortes pareados, o tempo do Processor caiu de 385,752 para 355,479 s; isso não compensou o acréscimo de Runner/publicação. A referência completou B1–B16 em **1.504,363 s** de janelas de corte, e o experimento acumulou **3.650,689 s** antes da falha; não extrapolar os três cortes ausentes como zero ou como medidos.

Os 29 cortes completos somam **5.155,052 s**; o prefixo medido de B14 soma **15,393 s**. Restam **254,555 s** da duração total do job para preparo, instalação/desmontagem, filho falhado depois do último marco, flush/upload e limpeza. Não atribuir esse resíduo integralmente a SQL, polling, Processor ou B14. `elapsedSeconds=5.422,932` no recibo termina antes do encerramento do job e não substitui o custo oficial de 5.425 s.

Recursos da referência: pico amostrado de RSS somada do host **10.188.013.568 bytes**, volume usado **71.033.454.592 bytes**. Recibo parcial experimental: **10.455.113.728 bytes** de RSS e **71.246.934.016 bytes** de volume. O escopo é `HOST_SUM_PROCESS_RSS_AND_VOLUME_USED`, incluindo processos/volume do runner; não é memória exclusiva do algoritmo e pode somar páginas compartilhadas. A amostragem experimental termina no último marco preservado, antes do erro, e não garante capturar o pico do trecho final.

## Contas reconciliadas e custódia

Job 150693707444: **12h48min37s–14h19min02s BRT**, custo efetivo **1h30min25s (5.425 s)**. A reserva única de 3h54min foi substituída por esse débito; **2h23min35s** não consumidos foram liberados. **A acumulada 30h39min38s; saldo global 17h20min22s; saldo específico P5 2h23min35s; reserva ativa zero.** P5 integra A e não foi descontado outra vez. A realocação prévia de 57min39s não acrescentou horas ao teto global de 48 h.

CI ordinária da #2074 e seu pós-merge: **2h48min21s**, onze runs e 54 jobs deduplicados, em B; [inventário da janela](evidence/V9_Limiar_Inferior_38/engineering-ci-2074.json). É subtotal hospedado desta frente, não total histórico de B ou de trabalho local. Não debitar a espera do `gh run watch` em A/P5. O modelo, configuração e TEST não foram alterados.

Upload do agregado e limpeza `always()` aprovados. A limpeza verificou ausência dos contêineres rotulados da tentativa e eliminação da área privada. Assim foram eliminadas as duas bases descartáveis e as respectivas permissões EXECUTE, inclusive a renovação específica da procedure de conflitos. JornadaLocal, NAS e IBGE não foram usados. Não houve condição comprovada de parada global de segurança/custódia. A máquina DEV não é necessária para manter qualquer tentativa ativa; esta run já terminou.

## Caminho crítico E2E e encaminhamento

| Marco | Evidência/estado preservado | Pendência e próxima ação |
| --- | --- | --- |
| Núcleo e factual DEV/P3 | Aceite excepcional P3 #2029, 206 resíduos de 69.323 diferenças; provas 1k 47429158348 e 47543857379, Apoio AA01/CRA1 até Serving, fato sem atribuição, replay, APIs e busca desabilitada | Não reclassificar os FAILs antigos nem declarar novo aceite global por este 20k. Manter a dispensa e seus limites |
| P4 e fila incremental | #2030 integrada; #1988, #1990 e #2001 encerradas; fila, cursor e recuperação preservados | Sem reabrir o FULL operacional ou o plano antigo |
| Classes A e D | Aceites DEV documentados, inclusive ressalva histórica de 90,678 s da classe A e regra CPF/terceiro destino da classe D | Não usar a medição atual como solução retroativa da ressalva |
| Etapas 3 e 4 do contrato de limiares | Run 48665196999/1, artefato 16465196928, dezesseis cortes por etapa, aceites já formalizados | Sem recertificar FDR/FOR ou ativar política automaticamente |
| Confronto diagnóstico 20k | Referência B1–B16, experimento B1–B13; 29 cortes/145 digests autenticados | Incompleto em B14. Proposta: diagnóstico sanitizado em B, hipótese Gold/SQL a comprovar; nova campanha e eventual readequação da reserva somente por decisão do PO |
| Escopo funcional #1855/#1194 e índice #1936 | Issues ainda abertas; evidências DEV históricas preservadas, inclusive provas operacionais e regressões #2073 | Conciliar critérios institucionais/HML e o inventário de fontes de contrato antes de encerrar; nenhuma lacuna é quitada por uma massa 20k sem fatos |
| Busca semicega | Fora do caminho crítico do integral, configuração desabilitada; marco próprio BUSCA_SEMICEGA_PASS | Habilitação depende de marco/requisitos institucionais e autorização expressa; não é próxima campanha automática |
| P5 40k histórico, 70k/100k e P6 | Piloto 40k histórico preservado; sem nova autorização de escala ou P6 neste mandato | Plano/custo/custódia e autorização específica do PO antes de qualquer despacho |
| HML/produção | Sem autorização; #1972 continua frente própria | Migrações/governança, fonte implantada de contratos, credenciais e demais requisitos de produção continuam bloqueantes |

**Recomendação ao PO:** preservar a política operacional vigente e os aceites já válidos; não concluir o experimento nem decidir adoção pela redução parcial de pendências. O trecho pareado mostra benefício de cobertura e menos falsos pares, mas perda de recall, maior fragmentação e custo líquido muito superior. A relevância conjunta, eventual continuidade/novo despacho e critérios de adoção permanecem reservados ao PO. O confirmatório segue suspenso e TEST lacrado. Não há autorização remanescente para usar o saldo P5 em outra tentativa por inferência.
