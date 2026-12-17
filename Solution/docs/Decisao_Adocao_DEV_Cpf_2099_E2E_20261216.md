# GOV-V9-ADOPCAO-DEV-CPF-2099-E2E-20261216

**Autoridade:** PO, mandato de16/12/2026 após a run49837930800/1. **DECIDIDO:** adoçãoDEV da primeira âncoraCPF por comparação comGold e da otimização de leitura. **MEDIDO:** [relatório oficial20k](Relatorio_Gold_Cpf_2099_Completo_20261216.md), [registro na#2099](https://github.com/lucianox777/Jornada/issues/2099#issuecomment-7790753589). **IMPLEMENTADO:** squash#2100 em7f2ffb187; proteção da verdade integrada. **VALIDADO:** CI49950893768/Diagnostics49952680142, sem substituir as demais regressões exigidas. **NÃO ATIVADO** emHML/PROD; novoE2E ainda não executado.

## Decisão e precedência

O PO aceita o resultado20k: bases divididas1069→266, CPF×semCPF840→37, recallporpares92,633→97,482%, FP21→24, FDRobservado0,052166%, INDEFINIDA159→45. As809primeirasâncoras incluem808corretas e1errada. A erradaB9 é informativa, **não parada**; não ocultar seus efeitos ou inferir riscozero. Custos parentais+12,743%, nenhumProcessor>1200s, custo poravaliação crescente comGold permanece limitação deescala. Benefícios eprejuízos constam do relatório.

A adoção tem **a mesma governança D1–D8**: perfilDEVaceito, opt-in com concessão e tentativa descartável, chavesOFF por padrão no código. Não é autorização institucionalDT-15, HML, PROD ou ativação automática. #38, filhoD3 econfiguração permanecem congelados; TESTlacrado; JornadaLocal/NAS/IBGE intocados. Esta decisão supera a restrição anterior “sem adoção/sem merge atéPO” somente sob as condições abaixo; não apaga os FAILs, a parada histórica ou os aceites específicos.

## Antes da integração da #2100

1. Excluir da **amostra de verdade**, sem recalibrar ou alterar parâmetros, toda linhagemCPF constituída por comparação. Escolhida a menor superfície: filtroNOTEXISTS sobre o evento persistente/append-only `CPF_MAP_PRIMEIRA_ANCORA_GOLD_2099` do identity_map, ligado aoUUID. Exclui a primeira observação e vínculos determinísticos posteriores, mesmo sem motivo atual, mapaencerrado ou motivo corrente substituído. Sem criar tabelas/métodos ou mudar escrita/runtime de identidade. Aplicar aos leitores de verdade do calibrador, prior e avaliação independente que usam esse mesmoCPF como rótulo. Contraprova executa os predicados SQL reais numa fixture pública: falha antes e passa depois; CPF genuinamente determinístico permanece elegível. NenhumTRAIN/VALIDATION/TEST é executado.
2. Tornar permanente no comparador de engenharia a [regra de empate corrigida](Parada_Empate_Cpf_2099_20261216.md): conjunto completo em qualquerposição; parada emBest entre pessoas distintas com âncoraaprovada. Nenhuma mudança no desempate/scorer ou na política.
3. Documentação, índice e registroconsolidado sincronizados; gatesaplicáveis verdes. **Squash protegido autorizado** da#2100. Conferir pós-merge/Diagnostics antes da medição.

## Aceite E2E final

Na masteradmitida e com o perfilDEVcompleto D1–D8+leituraGold+CPF, repetir **F1funcional1k eV1010kA/B/C**, seed355, mesmos corpora, verificadores e [matriz13/12](Matriz_Aceite_E2E_Incremental_20261213.md), pela custódia oficial. Apresentar previsão completa antes do despacho. Adaptações estritamenteinstrumentais para carregar o perfil devem preservar as guardas, registrar pai/filho/configuração/grant e não declarar o caminhoantigo como prova do perfilnovo; não afrouxar os verificadores para obterPASS.

Se **ambos** passarem, atribuir E2E_INTEGRAL_PASS_DEV aoSHAefetivamenteadmitido, sem atribuir àmasterposterior ou misturar referências. Falha: diagnosticar/relatar; repetição somente por defeito técnico identificado e corrigido. Sem novaescala. Nenhum aceite novo declarado por estes documentos.

## Fechamentos e comunicação, condicionados ao aceite

Após ambosPASS: fechar#2099 e#1851, esta pelo aceitefuncional/10k; escala etapa9(70k/100k) sai da#1851. #1931 permanece aberta, escala suspensa e crescimento docusto poravaliação rastreado. Informar#1584/#1488/#539/#1972/#409/#31, **sem fechá-las** e preservando seus escopos residuais.

Paradas: guarda deresolução, FDRporpares>1%, conflito deâncoraCPF, Bestempatado entrepessoasdistintas com âncoraaprovada, divergência deequivalência ou mudança deregra/limiar/parâmetro fora da exclusão deverdade autorizada. OrçamentoD6, sem reiniciarcontadores e com consumoregistrado. Resultado20k debitado5209sA, Aconhecido142010s/B245856s antes dos novosgates; inventárioglobalparcial, reserva não utilizada14591s liberada. Relatórios#2099 e checkpoints#1851 obrigatórios.

**Admissão F1/V10 pendente de definição específica:** [incompatibilidade do harness histórico e contraprova do gate P1](Impedimento_E2E_Perfil_2099_20261216.md). Nenhuma campanha nova realizada, nenhum critério relaxado; a integração autorizada da #2100 e o pós-merge podem prosseguir independentemente.


## Esclarecimento do PO — referência histórica no V10 (retomada de 16/12)

**DECIDIDO:** “Aceite pelo gabarito e regras do perfil adotado; P1 permanece como contraste histórico diagnóstico, sem dispensar os demais gates.” Fonte: resposta expressa do PO à questão sobre a guarda P1, recebida durante a preparação instrumental após o squash #2100.

A decisão resolve a incompatibilidade registrada em [Impedimento_E2E_Perfil_2099_20261216.md](Impedimento_E2E_Perfil_2099_20261216.md). No modo novo e opt-in do perfil aceito, a igualdade histórica de decisões/pares com P1 não é condição de aceite. As diferenças continuam calculadas e publicadas como diagnóstico, com a referência e os denominadores preservados. Não reclassifica as execuções anteriores, não declara equivalência de classe A entre políticas diferentes e não dispensa prova causal onde ela for exigida em outro escopo.

Permanecem obrigatórios: gabarito independente, cobertura integral de 10.000 bases/23.204 versões por ordem e 24 cortes, corpus e ZIPs selados compartilhados entre ordens, qualidade e limites estatísticos vigentes, ausência de efeitos indevidos, vigência, publicação/índice/Serving, concessão consumida pelo Runner, integridade, isolamento, idempotência, desempenho, fatos funcionais no F1 e todas as paradas do mandato. O ramo histórico do verificador mantém suas exigências originais; a exceção é identificada no recibo pelo perfil, digest e decisão.

**IMPLEMENTAÇÃO/VALIDAÇÃO:** adaptação instrumental em PR própria, ainda sem aceite físico. Não modifica Solution/src, modelo, configuração, corpus ou parâmetros. F1 e V10 serão admitidos somente depois dos gates e pós-merge/Diagnostics correspondentes. Nenhum novo E2E foi declarado.

## Continuidade técnica F1 —17/12

A tentativa49981990006 preserva FAIL e débito260sA; [reprodução e correção da ponte auxiliarIBGE](Correcao_F1_Ponte_IBGE_2099_20261217.md). Reutilizar o transporte cadastral já aprovado, preservando produtor v1, equivalência integral e todos os verificadores/guardas. Repetição somente após contraprova e admissão; V10 permanece condicionado ao F1. Este registro executa a autorização técnica do mandato, sem nova decisão científica ou de política.

### Preparo offline da repetição F1 —17/12

[Run49999407786 e correção do modo herdado](Correcao_F1_Modo_Autotestes_2099_20261217.md). A cadeia inicial passou; a repetição parou nos autotestes antes de compilar/executar os bancos. Isolar somente o processo de testes, mantendo guardas e modo real, é correção instrumental dentro da autorização técnica. Repetição condicionada às contraprovas/gates e novo pré-registro; nenhuma mudança de política/critério ou aceite antecipado.

### Bloqueio de classificação do drain —17/12

[Run50010430830 e proposta diagnóstica](Bloqueio_F1_Drain_2099_20261217.md). Causa não preservada; não presumir falha técnica nem alterar guarda. A preparação de captura agregada não autoriza retry por si só. Manter o critério do mandato: causa técnica demonstrada/corrigida ou decisão específica antes de nova execução. Nenhum novo F1/V10 ou aceite.
