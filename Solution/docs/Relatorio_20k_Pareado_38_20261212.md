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

## Continuidade em engenharia B: diagnóstico de B14

**Decisão do PO de 12/12/2026, IMPLEMENTAÇÃO em validação; não é nova campanha.** Prevalece a continuidade registrada no [documento temático](Estudo_Limiar_Inferior_38_20261208.md#continuidade-em-b-diagnóstico-de-b14-e-custo-experimental). Baseline protegida `dc50ef2cea86f22909bb60ceaf98fcb5b3d921c5`, runtime `95b24dc43f297d0a4f726c75d00112948a485e98`. O resultado histórico, a qualidade adversa de B13, os 29 cortes/145 digests e a ausência de recibo B14 permanecem inalterados. Não se recuperaram materiais privados descartados.

**Correção comprovável do instrumento.** A sonda grava diário privado progressivo por braço/corte/invocação; o pai recolhe uma segunda representação sanitizada também se o filho falhar, cancelar, exceder seu prazo ou sair abruptamente. São exportados somente operações/categorias/guardas de vocabulário fechado, números SQL explicitamente inventariados, tempos e estados observáveis. Mensagens, SQL, parâmetros, caminhos privados e stderr não são exportados. A lista fixa de números cobre diagnósticos públicos do motor e guardas do fluxo de publicação versionado; números desconhecidos continuam nulos. Falha de coleta é `DIAGNOSTIC_UNAVAILABLE`, não sucesso; confirmação transacional ausente é `INDETERMINADO`. A coleta não bloqueia a limpeza. Interrupção de todo o job antes de upload continua um limite: arquivo privado progressivo não equivale a custódia durável externa.

A leitura Gold distingue planejamento/reuso de pedidos, abertura da consulta, leitura do stream, contagem e conjunto independentes, hidratação, conferência e remontagem. A publicação distingue lock, contagens, integridade, CPF, proposta inferior, publicador progressivo, conflitos, transições e atualização do run, mantendo as fases posteriores de Gold, Serving, índice e commit. Não se alteram SQL funcional, parâmetros, conjunto de candidatos, censos, política, concessão ou isolamento. Sem observador DEV, o lote SQL original conserva seus bytes; o teste correspondente também verifica que `FireInfoMessageEventOnUserErrors` continua falso. Marcadores não são inseridos entre instrução e guarda de `@@ROWCOUNT`.

**Relógios e resíduos.** A primeira implementação revelou chegada agrupada de `InfoMessage`; suas diferenças de chegada não medem duração interna SQL. A v2 preserva também marcos relativos de `SYSUTCDATETIME()` no servidor. Esse relógio não tem garantia monotônica e a resolução observada é mais grossa que a unidade serializada: valor zero não prova ausência de trabalho. Regressão, valor negativo ou salto além da janela parental tornam a decomposição inconclusiva. Tempos SQL são subconjuntos do intervalo de publicação, não parcelas a somar novamente ao Runner. CPU/leituras/esperas do Query Store são diagnósticos aproximados; entradas ausentes ou regressivas são declaradas parciais. O resíduo parental inclui preparo do processo, coleta e trecho sem marco, sem atribuição arbitrária a SQL ou polling.

**Falhas físicas dirigidas, sem o #38.** [Seis controles](evidence/V9_Limiar_Inferior_38/sql-engineering/b14-fault-controls-v2.json.gz), fixture de engenharia `eb07231b`, seed 31709, bases descartáveis. Timeout SQL -2, erro SQL 52982, cancelamento e saída abrupta conservaram a informação disponível e não foram convertidos em rollback presumido. O caso de B2 criou efetivamente pelo inferior, consumiu a concessão pelo Runner, publicou ledger/fila/Gold/Serving e então falhou antes do recibo: o diagnóstico preservou `COMMIT_CONFIRMADO`. O trigger de rollback já existente comprovou separadamente a reversão canônica da publicação positiva e da concessão. Os seis recibos individuais estão verificados; o wrapper externo dessa coleta retornou status 1 apesar do agregado completo e não é registrado como job global aprovado. Não se repetiram os casos válidos apenas para trocar esse status. O controle normal prévio completou B1–B16. Tempo total registrado pelo controlador: 258,591 s, somente B. Descarte confirmado; limpeza não substitui a prova transacional.

**Contraprova temporal.** O novo teste oficial constrói dois históricos possíveis com o mesmo snapshot final do corte: publicação determinística pelo Processor antes da criação pelo Runner, ou ordem inversa. O avaliador histórico, apoiado no snapshot do corte anterior, não distingue os dois. Contadores publicados não foram reescritos. Assim, as 33 duplicações imediatas e 120 contrapartes posteriores em B13 permanecem indicadores com resolução por corte; não são auditoria do instante exato de criação nem autorização para inferência estatística ou tolerância de erro. Uma eventual medição por evento precisará preservar a ordem real de publicações, em escopo próprio, antes de certificar esse indicador.

**Ensaios reutilizados e ambiente.** O primeiro confronto local 160/360/16 completou 64 cortes equivalentes sob a mesma política, incluindo 21 criações inferiores por etapa 4 e os censos integrais. A candidata incluía auditoria extra: seus tempos não demonstram ganho. [Recibo preservado v1](evidence/V9_Limiar_Inferior_38/sql-engineering/b14-instrumentation-v1-160.json.gz). O novo painel 1k foi pré-declarado antes dos resultados; sua comparação de observabilidade não desativa guardas funcionais nem contagem independente e não é permitida no modo hospedado.

Reutilizaram-se também os perfis 4k/8k da #2073, sem repetir regressões ainda válidas do runtime funcional: [8k equivalente](evidence/V9_Limiar_Inferior_38/sql-engineering/lookup-8000-equivalent.json.gz). Esses perfis não possuíam a nova decomposição SQL e seus quocientes condicionais não foram retrospectivamente convertidos em tempos medidos do #38. As mudanças atuais são observacionais; a fixture não recebe certificações científicas do vencedor real. Docker Linux local, 16 CPUs declaradas, memória do engine 8.201.830.400 bytes; cada SQL descartável limitado a 2 CPUs/3.072 MiB, memória SQL 2.304 MiB. O laboratório persistente não participou. Host/volume/RSS são medidas compartilhadas, não uso exclusivo do algoritmo. A ordem fixa das variantes, aquecimento do host e modelos diferentes limitam a atribuição de diferenças de tempo.

### Previsão revisada e condição de continuidade

A tentativa histórica consumiu 5.425 s; as janelas dos 29 cortes somam 5.155,052 s e deixam 269,948 s de resíduo, incluindo preparo/desmontagem e o trecho falhado, sem atribuição exclusiva. Os cortes experimentais completos variaram de 71,763 a 747,092 s. Um cenário que **conserva todo o resíduo** e acrescenta três cortes dentro dessa amplitude resulta em **117,51–159,71 min com margem de 25%**. Preservando mais quinze minutos de encerramento seguro, o envelope completo passa a **132,51–174,71 min**, antes de eventual custo adicional de instrumentação. É cenário de planejamento, não intervalo de confiança ou teto garantido; mantém conservadoramente também o trabalho parcial da chamada falhada. Crescimento do estoque, diferença de modelo, B14 desconhecido e instrumentação nova podem ultrapassar essa faixa. Não se aplica um multiplicador local da fixture ao #38 como se fosse validado.

O cenário superior completo já excede **143,58 min disponíveis em P5**, embora inferior a 330 min por job. Portanto não há previsão robusta para admitir outro 20k no saldo atual, além de não haver autorização de campanha neste mandato. A referência anterior da #2073 para 40k, **340,49–579,47 min**, e 100k, **899,14–5.808,02 min**, continua uma extrapolação condicional do controle 8k, não capacidade medida; seus próprios mínimos ultrapassam 330 min. A execução real incompleta não valida nem reduz esses envelopes. Um futuro plano precisará rever custo completo, estoque/publicação, instrumentação, verificação, encerramento e eventual custódia/retomada, com autorização específica; não cortar cobertura ou dividir estado sem prova.

Nenhuma campanha A/P5 foi disparada. **A acumulada 30h39min38s; global 17h20min22s; P5 2h23min35s; reserva ativa zero.** CI e ensaios desta continuidade pertencem a B, separados do subtotal histórico e sem debitar a espera do terminal em A. A matriz E2E acima permanece vigente; esta engenharia acrescenta diagnóstico e provas de falha, sem quitar a cobertura B14–B16, as condições de adoção, HML/produção ou as issues institucionais.

### Perfil local 1k concluído

**MEDIDO/VALIDADO localmente, sem certificação científica.** Seed 31709, 1.000 bases em dois grupos de 500, 2.364 linhas de versões-pessoa de entrada incluindo confirmações, dezesseis pacotes materializados e selados uma vez antes das variantes. Seis trajetórias completas, **96 cortes**, comparadas sob a mesma política: baseline, candidata instrumentada e candidata sem diagnóstico. Campos, LogOdds, ranking, decisões, concessões, cinco estoques e censos equivalentes individualmente; somente as normalizações de UUID/relógio e permutações em empates exatos já aprovadas. [Recibo integral agregado](evidence/V9_Limiar_Inferior_38/sql-engineering/b14-instrumentation-v2-1000.json.gz) e [custos por fase/corte e cobertura](evidence/V9_Limiar_Inferior_38/sql-engineering/b14-phase-costs-v2-1000.json.gz). Hashes de Runner/Operational.Sql por variante e do manifesto selado estão no recibo. A sonda comum foi compilada antes e permaneceu a mesma durante o confronto; seu digest binário individual não foi capturado nesse recibo. Não foi reconstruído retrospectivamente. A ampliação posterior da lista de números SQL altera somente metadados de falha, sem alterar os percursos positivos medidos.

| Variante | Etapa 3 (s) | Etapa 4 (s) | Cobertura |
| --- | ---: | ---: | --- |
| Baseline dc50ef2ce | 305.896 | 313.898 | 16/16 por etapa |
| Candidata com diagnóstico | 297.388 | 308.905 | 16/16 por etapa |
| Candidata sem diagnóstico (só controle local) | 289.501 | 310.720 | 16/16 por etapa |

A diferença ligada–desligada foi **+7,888 s (+2,72%)** na etapa 3 e **−1,815 s (−0,58%)** na etapa 4. Ordem fixa, uma observação por variante/política, caches do host e variação de preparo impedem atribuir toda a diferença ao instrumento ou inferir overhead negativo. Não é um limite de overhead para o #38. O modo desligado deliberadamente não produz diário; a ausência está marcada, não aprovada como cobertura diagnóstica. Os 32 cortes da candidata ligada preservaram commit e decomposição SQL completos. A soma das seis chamadas foi 1.826,310 s em B, excluindo geração comum e análise externa; não é inventário global de engenharia. Recursos compartilhados: pico amostrado do host de 4.100.767.744 bytes de RSS e 30.645.555.200 bytes de volume usado entre os percursos, não memória exclusiva do Runner.

| Subfase SQL da candidata | Etapa 3 (s) | Etapa 4 (s) |
| --- | ---: | ---: |
| Lock | 0.004145 | 0.004094 |
| Contagens | 0.000000 | 0.008206 |
| Integridade | 0.603817 | 0.529147 |
| Reavaliação CPF | 2.975929 | 2.532148 |
| Proposta inferior | Não aplicável | 0.925857 |
| Publicador progressivo | 7.987488 | 10.884457 |
| Conflitos | 0.180038 | 0.172475 |
| Transições | 0.381393 | 0.344887 |
| Atualização do run | 2.277518 | 1.770340 |

A janela do cliente `publish-progressive-ledger` foi 14,586/17,376 s; os marcos SQL observaram 14,410328/17,171611 s dentro dela. Restam 0,175672/0,204389 s sem atribuição exclusiva, que podem incluir compilação inicial, transporte e coleta. Valores zero têm a limitação de resolução já declarada. O consumo/revalidação da concessão está dentro do publicador inferior; não foi separado como relógio exclusivo. Query Store classifica esse trabalho quando disponível, sem somá-lo ao total parental.

Leitura Gold: 8,058/7,715 s. Abertura/espera da consulta 4,804/4,586 s; planejamento 1,031/0,962 s; stream 0,344/0,312 s; prova independente 1,061/1,103 s; hidratação 0,136/0,133 s; conferência final 0,001/0,002 s; remontagem 0,644/0,579 s; fronteira inicial 0,037/0,038 s. São intervalos de callbacks e consumo do enumerador, não CPU SQL exclusiva. Os resíduos totais entre os diários do filho e suas janelas parentais foram 1,894489/1,842082 s; não os somar outra vez.

O censo acumulado de incidências por observação/reavaliação conservou **8.928/9.684 CandidatePeople**, com **5.697/6.884 PeopleWithoutScoreableEvidence** nas etapas 3/4. SecureRecords e ComparedRecords foram 10.473/9.774; ScoreableRecords 3.782/3.318. Não são pessoas-base distintas. No experimental, o censo por corte foi de 2 a 1.173 incidências e a abertura da consulta de 177 a 395 ms entre B1/B16, com máximos intermediários preservados. Isso localiza custo crescente por universo, mas não prova uma lei de crescimento com pacotes fixos. Nenhum candidato foi eliminado por abstenção.

Query Store de Runner foi completo em 10/16 cortes da etapa 3 e 12/16 da etapa 4; os demais continuam parciais. Nos deltas completos, a consulta hash `94FA8F19A11F46CD`, classificada Silver, acumulou cerca de 33,357/33,628 s de CPU e 1.222.397/1.272.730 leituras lógicas. Planos retidos incluem varreduras de observações/confirmacões e estruturas temporárias; são estimativas retidas, não execução individual comprovada de B14. As somas de esperas observadas foram 27.039/28.021 ms nos intervalos de Runner, compartilhadas e não aditivas ao seu relógio. A localização por módulo/fase dessa consulta ainda não é exclusiva. O custo observado não sustentou alteração funcional de SQL: não se mudou consulta, índice, timeout ou guarda para forçar um ganho.

**Conclusão causal delimitada.** A interrupção histórica não foi reproduzida nesses percursos. Permanecem hipóteses de falha/espera nas consultas de snapshot, hidratação/membership Gold ou publicação, além de infraestrutura; há vários comandos de 120 s. Não se provou qual executou em B14. A nova instrumentação permite distinguir esses pontos numa futura tentativa autorizada; os ensaios sintéticos comprovam a captura, não a causa histórica. A etapa não declara resolvida a escalabilidade do braço real.

### Contraprova adicional: erro dentro do lote SQL

**FALHA instrumental sintética preservada.** O controle de replay/revogação passou, mas o caso positivo com trigger dentro do `UPDATE linkage_run` recusou a primeira captura: SQL 53005, motivo permitido e rollback estavam confirmados, enquanto os marcos SQL não tinham sido observados. [Contraprova reprovada](evidence/V9_Limiar_Inferior_38/sql-engineering/b14-sql-batch-diagnostic-fail.json.gz). O controlador anterior não gravava duração final quando sua asserção falhava; esse tempo é desconhecido no recibo, não zero. Seus quatro controles anteriores continuam válidos. A área privada e os recursos do caso foram eliminados. Não se repetiu a série 1k.

**Correção delimitada.** A captura passa a conferir também as entradas informativas da `SqlException.Errors` no mesmo comando que falhou, aceitando somente severidade zero e marcadores exatos, com deduplicação entre evento e exceção. O erro SQL original é relançado e `FireInfoMessageEventOnUserErrors` permanece falso; não se muda transação, autorização, trigger ou resultado. O controlador local agora persiste seus marcos e a duração também em falha, antes de descartar a área privada. A correção afeta a observabilidade do caminho de erro; as comparações positivas de 96 cortes permanecem aplicáveis, sem repetição. A prova discriminante pós-correção e os gates da PR determinam o estado validado, sem atribuir esse mecanismo à interrupção histórica do #38.

**Pós-correção VALIDADO localmente.** [Recibo do controle corrigido](evidence/V9_Limiar_Inferior_38/sql-engineering/b14-sql-batch-diagnostic-fixed.json.gz): processo concluído com código zero, **164,052 s** em B; pré-requisito B1–B16 e quatro controles de rollback/revogação/reuso/replay aprovados, com quatro invocações diagnosticadas sem sobrescrita. O erro SQL sintético em B2 recuperou os marcos até `publish-run-update`, preservou SQL 53005, guarda, `ROLLBACK_CONFIRMADO` e `complete=false` para o lote que não terminou. As mensagens são recuperadas da coleção da própria exceção, sem habilitar a conversão de erros em InfoMessage. O intervalo SQL parcial observado foi 505.891 µs; não é duração total do lote que falhou. Recursos e área privada descartados. Esta repetição limitada foi necessária pela contraprova instrumental reprovada; não repetiu a série 1k nem os seis controles anteriores.

[Regressões e digests TRX](evidence/V9_Limiar_Inferior_38/sql-engineering/b14-local-regression-summary.json): 2.528 unitários canônicos, seis testes do diário, 31 Python, todos aprovados nas seleções pertinentes. A seleção inicial sem filtro e a contraprova reprovada continuam registradas. Gates locais de arquitetura, procedência/locks NuGet, credenciais SQL, source sanity e comentários C# aprovados. A integridade do #38, guarda 51957, procedimentos/roles institucionais e limiares permanecem intocados. Os ensaios locais usam exclusivamente o vencedor de controle; não constituem avaliação TRAIN/VALIDATION/TEST ou certificação do #38. Integração protegida e pós-merge são conferidos pelos checks do SHA e Diagnostics correspondente, vinculados na PR e #1851; este recibo registra o estado local efetivamente medido.
