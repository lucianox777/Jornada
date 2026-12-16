# #2099 — auditoria por pacote: engenharia e admissão, 16/12/2026

**IMPLEMENTADO e VALIDADO EM ENGENHARIA na candidata; CI/admissão científica pendentes. Sem merge ou ativação.** Autoridade: [autorização expressa do PO registrada na #2099/7772325416](https://github.com/lucianox777/Jornada/issues/2099#issuecomment-7772325416), em resposta ao [relatório anterior](Relatorio_Gold_Cpf_2099_Repeticao_20261216.md). O FAIL B9, a causa subjacente indeterminada e o consumo histórico permanecem intactos. Este documento não declara que a auditoria foi a causa do B9 real.

## Medição antes da correção

Uma única materialização pública, seed31709, 1.000 pessoas-base, dois grupos e16cortes, foi selada antes das variantes. Fixture pública eb07231b, filho D3 e configuração próprios rastreados no [recibo agregado](evidence/V9_Gold_Cpf_2099/engineering-package-audit.json); nenhum acesso ao #38 privado. O controle não recebe certificações científicas do #38, nem certifica FDR ou FOR.

A auditoria integral consumiu31,428s dos36,225s da janela CPF (**86,758%**), confirmando o componente dominante na fixture. A instrumentação separa conexão, grant, auditoria, planejamento/abertura/stream, censo independente, hidratação, origens, representantes vigentes e revalidação. Intervalos do leitor incluem transporte e buffering de SQL; não são CPU exclusiva por consulta. Esperas QueryStore são agregadas, podem sobrepor threads e não são somadas ao tempo de parede; ausência/inconsistência de contadores é informação indisponível, não zero. Dados e esperas por corte no recibo.

## Correção autorizada e invariância

O contexto é identificado pela transação canônica do pacote, não por CPF, tentativa ou relógio. Abre uma conexão de auditoria por contexto; carrega/congela seleção, modelo, configuração e grant uma vez, sem emitir, revogar ou consumir autorização. O procedimento existente mantém HOLDLOCK na concessão dentro da transação. O Runner continua validando e consumindo a autorização pelo fluxo real de publicação.

Antes da primeira avaliação CPF, C07 autentica o banco e mantém a proteção compartilhada de schema. O contexto mantém o lock compartilhado da manutenção V9 e locks de leitura das tabelas do índice e cobertura até commit/rollback. Executa a mesma auditoria integral SNAPSHOT, sem alterar a comparação de chaves, frescor ou digest. A marca de reutilização só é gravada após sucesso. O contexto é removido e a conexão descartada no finally, incluindo rollback e retry com nova transação. Pacotes sem avaliação CPF não criam contexto/auditoria, como no caminho anterior.

**Por avaliação permanecem:** autenticação da própria observação, leitura autoritativa SERIALIZABLE do mesmo leitor, censo independente e hidratação, b1 e mesmo scorer, todas as vigentes, âncoras, congelamento, revalidação integral/fingerprint e evidência imutável. `Assess` permanece byte a byte igual (SHA-256 no recibo). Não há cache de candidatos, decisões, origens, vigências ou Gold; não há segundo organizador da fila ou scorer.

A invariância vale neste DEV descartável com D5/FIFO/executor único: o harness inicia um único Worker; aguarda o Processor antes do Runner e não admite o próximo pacote antes da publicação/índice/recibo. `PersistValidatedAsync` tem uma única transação para as pessoas/fatos do pacote, sem commit intermediário. As escritas Gold próprias ainda não confirmadas já eram invisíveis às antigas auditorias em conexão SNAPSHOT. O Processor atualiza somente o índice LEGACY; não escreve a projeção V9. O índice/recibo V9 foi comparado fisicamente **antes do HTTP até depois do commit do Processor e antes do Runner**, sem diferença em32pacotes (16ON+16OFF). Não há delta nesse caminho. A manutenção V9 legítima seguinte pelo Runner permanece preservada; essa janela não é estendida à publicação posterior. Escritores concorrentes são bloqueados até rollback/commit, sem novas permissões.

## Resultados completos e limites de comparação

| Caminho | Avaliações CPF | Auditorias | Auditoria(s) | Janela CPF(s) | Trajetória local(s) |
|---|---:|---:|---:|---:|---:|
| CPF ON | 147→147 | 147→8 | 31.428→1.788 | 36.225→5.120 | 401.917→360.259 |
| CPF OFF | 0→0 | 0→0 | 0.000→0.000 | 0.000→0.000 | 321.141→334.265 |

A versão final ON tem147avaliações e26aprovações corretas/puras observadas, zero anexações erradas, igual à referência. Os80digests canônicos ON e80OFF foram literalmente iguais. Tempos intermediários1,860s/5,327s da primeira variante permanecem no registro da autorização; a versão final inclui a proteção de schema. A redução da janela CPF não é redução equivalente de todo o job: a trajetória inclui preparo, observação/polling, linkage, avaliador e limpeza. O OFF piorou de321,141para334,265s nesta observação; resultado preservado, sem atribuição causal ou alegação de melhora geral.

O comparador [compare_cpf_engineering.py](../tests/lower38/compare_cpf_engineering.py) conferiu individualmente147decisões: motivos, estados, vínculos/destinos, censos, versões vigentes/datas funcionais e escores. Houve47hashes brutos de membership distintos por UUID técnico; reconstrução independente do SHA pela lista completa de pessoas/observações/origens autenticou **todos os147memberships em ambos os lados**, preservando multiplicidades. Não foram substituídos por coincidência de totais.

Quatro campos de primeiro/segundo candidato em três avaliações permutaram por empates **exatos de LogOdds**, conferidos pelo observador já existente do scorer. Não se presumiu empate por posterior arredondado. O observador foi ligado somente em cópias públicas de engenharia, sem scoring adicional ou mudança no shipping;16cortes de testemunhos, mais confronto pareado do observador no prefixoB1–B4. Seus80digests também coincidiram. Rejeitadas contraprovas de destino, escore, censo, data funcional, troca de registro com contagens iguais e ranking não empatado. O núcleo de decisão não foi modificado nem duplicado.

Esses testemunhos são engenharia pública, não nova campanha científica, comparação certificada do #38 ou reclassificação de evidência histórica. Métricas desfavoráveis do controle permanecem no JSON. Inputs/ordem foram os mesmos nas variantes; não foram regenerados conforme os resultados. Somente agregados/digests saem da área privada local.

## Testes, diagnósticos e orçamento

- Suíte unitária offline canônica: **2.595/2.595, zero skips**; integração SQL descartável dedicada: **5/5**, incluindo índice ausente/adulterado, bloqueio de outra escrita no índice/cobertura e liberação no rollback, mais privilégios/revogação/expiração/consumo e imutabilidade existentes. Não foram removidos triggers, constraints ou assertivas.
- Contratos Python da sonda, tempos, admissão, workflow, diagnóstico sanitizado, equivalência e proteção proposta da verdade; arquitetura25projetos, NuGet24locks/24overrides, segurança e executabilidadeGit aprovados localmente. CI aplicável ainda deve aprovar a candidata.
- Tentativas locais de preparo/importação/invocação e compilação ambígua NUnit foram diagnosticadas e corrigidas antes de runner. Uma chamada sem filtro selecionou5SQLSmoke sem provisionamento e falhou; preservada, não tratada como PASS. A execução correta usa o filtro offline canônico; os testes SQL foram realmente executados no ambiente próprio. O coletor inicialmente omitiu waits vazios devido a NULL no JSON SQL; COALESCE explícito corrigido e conferido fisicamente, Worker ALIVE/SQL OBSERVED nos cortes dirigidos.
- No timeout, o instrumento captura antes do descarte identidade PID/start-time privada e liveness agregado; sessões/esperas SQL fechadas por categoria, transações abertas/log usado e estados dos lotes. As sessões são do consumidor eng_services no banco da tentativa, compartilhado por API e Worker; não atribuir toda espera ao Worker. Contadores DMV vivos não são snapshot atômico. Progresso READ UNCOMMITTED **não prova publicação ou rollback**; estado permanece indeterminado quando não comprovável. Falha do diagnóstico não mascara a falha original nem exporta stderr, texto SQL, parâmetros, credenciais ou identificadores.

O PO elevou o observador do Processor a3.600s nos dois braços. Corte acima de1.200s recebe achado expresso, **não PASS de desempenho**. Job330min (30min abaixo do máximo6h), trabalho até315min e15min de encerramento; orçamento ancorado no início real do job, não reiniciado por fase. Os outros modos mantêm seus limites históricos. Nenhuma guarda de resolução ou critério científico foi alterado.

[Previsão completa](evidence/V9_Gold_Cpf_2099/forecast-package-20k.json): A16 medido38,310min; margem técnica adicional10%→42,141min; B conservador2×essa referência→84,282min; reserva CPF15min, incertezaB9 não resolvida60min e preparo/verificações10min. Soma211,422min ×1,25 +15min de encerramento = **279,278min**. São hipóteses conservadoras explícitas, não duração garantida nem extrapolação validada. Reserva máxima330min; se novas evidências não couberem, não despachar. Não declarar viabilidade40k/70k/100k.

D6 desta frente não fixa tetoA/B; consumo efetivo continua registrado. Antes dos novos gates, conhecidoA136.801s/B239.090s, inventário global parcial. O ensaio público não consumiu A/P5 nem runner hospedado; tempos locais separados no recibo, inclusive testemunhos adicionais somente diagnósticos. Gates novos entram emB, job pareado emA; nenhuma realocação/ativação/outra escala inferida. Preregistro#1851 fixará o SHA/inputs/gates/saldos atuais antes do único despacho.

A prova seguinte reutiliza a custódia oficial: pai#38, filhoD3/configuração aceitos, seed41709, dois grupos10k, ordemB,16cortes por braço; mesma materialização selada antes dos braços, mesmos ZIPs/gabarito independente no confronto. Gerador e corpus lógico preservados; não declarar igualdade física com jobs anteriores de chave efêmera distinta. TEST lacrado. Chaves/materiais privados não são exportados entre jobs.

## Pendências e precedência

A nova autorização supera somente a parada da repetição anterior e os limites técnicos1.200s/234min no modo #2099. Não apaga FAILs ou resolve retrospectivamente B9. O20k só é admitido com esta prova, todos os gates e Diagnostics, guarda Bash/condições exatas no SHA, previsão e checkpoint. FDR por pares>1%, guarda de resolução, conflito CPF, divergência de equivalência ou mudança de regra/limiar/parâmetro continuam PARADA. Nenhum retry automático; repetição apenas sob a condição técnica expressa do mandato.

Antes de adoção, permanece a [proposta de exclusão explícita da linhagem escolhida pelo modelo na amostra de verdade](Estudo_Gold_Cpf_2099_20261215.md#proposta-de-proteção-da-amostra-de-verdade--não-implementadaativada), com contraprova dos dois filtros reais do calibrador/prior. Não foi alterado calibrador, amostra histórica, #38, parâmetros ou método de publicação nesta correção. PR#2100 **sem merge até o PO**, chaves OFF por padrão, sem ativação HML/PROD. #1931/#409 continuam abertas. Preservados JornadaLocal/NAS/IBGE e aceites D1–D8.
