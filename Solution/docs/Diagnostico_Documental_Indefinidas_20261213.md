# INDEFINIDAS e candidato rejeitado — diagnóstico documental

**ID:** GOV-V9-INDEFINIDAS-DOCUMENTAL-20261213. **Autoridade e escopo:** mandato do PO de13/12/2026, após#2089. Somente recibos, censos, relatórios e decisões existentes; nenhuma implementação de identidade, SQL executado, painel, benchmark, campanha ou acesso ao pacote#38. A criação por grupo coeso é **proposta de investigação futura**, não autorização de implementação ou execução. Limite de60min dentro da janela local imutável de3h desta rodada. [Contagens e proveniência](Evidencia_Indefinidas_Documental_20261213.txt) e [quadro único](Registro_Consolidado_Pendencias.md).

## Fontes e unidades

| Fonte | Origem e bytes | Unidade disponível / limite |
|---|---|---|
|Piloto40k|47852208561/1, SHA`c0ee98b7c9138548e4dc2b1c277bb1598ea0b8b9`, artefato16083978197, envelope`c600c315bef1fa75ae4f2ca04b4430da6f5fe8b8a17a4b62e020bcc910330e2e`|32cortes, pessoas-base completas/origens/versões; não reteve histogramas dos três motivos nem situação da contraparte por pendência |
|DiagnósticoP5|48077805253/1, SHA`ca6219756a59e7ae90ee9ae3946eefa94885a1d3`, artefato16182965172, envelope novamente autenticado`7ac8955f47f71e98661ae322846d2ca4f0e6c94e5f66fb21df720c6f1900b249`|20k,16cortes; motivos persistidos por avaliação de versão pendente e censos de origens com dimensões cruzadas |
|Referência20k de13/12|49118902397/1, SHA`fc595502d8739553c53582bd3c9924f20c59837c`, recibo16681531731, envelope`8fb1e03325d30c8ac43bd5d06bb5bfe5d6352ece40f18aed22392246fe6e2c56`|braço3completo16/16; origens pendentes, métricas e regiões de classificação por incidência de avaliação; sem histograma bruto/r1/SQL ou contraparte por pendência |

O piloto e o diagnóstico usam o runtime`cd15cda528ed329f150d79d92cc6aac750ebc265`; a referência de13/12usa`2d310112dc6896176f622b580959f9e601778668`. Mesma seed41709, totais ou perfil não provam correspondência individual entre materializações com pseudonimização/ordem próprias. A presente análise não reconstrói esses estados descartados nem transfere um histograma de uma run para outra.

Origem é a unidade persistente por fonte/gestor; não é pessoa-base, versão ou incidência de reavaliação. NoP5, `storedReasons` classifica a avaliação pendente de cada versão do corte. O censo `pending` conta uma vez cada origem e guarda combinações de motivos; uma combinação com dois códigos continua **uma** categoria. O sinal `candidatePublicationGuard` significa que pelo menos um membro da evidência de validade da origem recebeu `CANDIDATO_SEM_ASSOCIACAO`; não conta linhasSQL nem demonstra que esse foi o único impedimento causal.

## Estoque observado: não presumir motivo ausente do recibo

| Fonte e corte | Pessoas-base completas | Origens no universo | Origens INDEFINIDA | Percentual sobre origens |
|---|---:|---:|---:|---:|
|PilotoB8|10000|19357|1761|9,10%|
|PilotoB16|20000|38619|7030|18,20%|
|PilotoB24|30000|58070|13655|23,51%|
|PilotoB32|40000|77521|21365|27,56%|
|DiagnósticoP5B16|20000|38619|7030|18,20%|
|Referência13/12B16|20000|38619|7030|18,20%|

Os totais do piloto por corte provêm do seu censo, não de uma extrapolação do diagnóstico. Os32cortes do piloto e16da referência estão na evidência. **Motivo bruto separado, motivo r1 e disposiçãoSQL completos não são calculáveis no40k ou na referência de13/12 a partir desses recibos.** Não declarar que todas as21.365 ou7.030 pendências decorrem do veto. Faltam os histogramas/junções correspondentes; não há autorização paraSQL/#38 ou nova captura para preenchê-los.

Na referência de13/12, as regiões somam92.290incidências de avaliação:61.877`ELEGIVEL_NOVA_IDENTIDADE`,13.278`ELEGIVEL_VINCULO`,3.560`INDEFINIDA`,13.575`SEM_CANDIDATO`. Conferem com a soma das16avaliações por corte, **não** com o estoque único de7.030origens. `ELEGIVEL_NOVA_IDENTIDADE` é classificação diagnóstica de faixa, não publicação; o braço de referência registrou **zero publicação pelo inferior e zero consumo da concessão**. Não usar61.877como pessoas novas, pendências ou população beneficiável.

## Motivos no diagnósticoP5

### Avaliações de versões pendentes — categorias persistidas

| Código publicado em storedReasons | B1 /159 | B9 /3386 | B16 /8400 |
|---|---:|---:|---:|
|ABAIXO_T_LINKAGE|158|3288|8133|
|MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE|0|58|125|
|EVIDENCIA_INSUFICIENTE_PARA_BLOCKING|1|3|4|
|V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO|0|33|110|
|OUTRA_OU_INDETERMINADA|0|4|28|
|**Total de avaliações de versões pendentes**|159|3386|8400|

O campo mistura códigosFS preservados e motivos própriosr1 no registro persistido; não reteve uma trilha completa pré-r1→pós-r1 para cada avaliação. Portanto110é a frequência **identificável** de um código r1, não o total de todos os vetosr1/b1. Os28de“outra” não podem ser desagregados. Isso também impede inferir ausência de abstenção/b1 a partir de zero de um código não exportado. O censo de candidatos sem evidência pontuável usa outra unidade e não preenche essa lacuna.

### Origens e disposiçãoSQL observável em B16

| Combinação de motivos da origem | Origens | Com sinalCANDIDATO_SEM_ASSOCIACAO |
|---|---:|---:|
|ABAIXO_T_LINKAGE|6798|6798|
|MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE|100|100|
|ABAIXO_T_LINKAGE + MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE|1|1|
|ABAIXO_T_LINKAGE + EVIDENCIA_INSUFICIENTE_PARA_BLOCKING|4|4|
|ABAIXO_T_LINKAGE + V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO|69|69|
|V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO|30|0|
|OTHER + V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO|6|0|
|OTHER|21|0|
|ABAIXO_T_LINKAGE + OTHER|1|0|
|**Total**|7030|6972|

Assim, **6.972/7.030=99,17%** têm o sinalSQL desse veto;58não têm esse sinal. Não se conhece a distribuição completa das demais disposiçõesSQL e58não significa“sem outro impedimento”. Há105origens com o código r1Silver identificável em alguma combinação, sobrepostas às outras dimensões; não somá-las a6.972. São as origens correspondentes a110avaliações de versões com esse código, sem bijeção um-a-um presumida.

## Contraparte verdadeira: disponibilidade, recorte e sobreposição

Categorias de disponibilidade são disjuntas na tabela; o estado de referência é o observado no contexto anterior à decisão do corte, enquanto a origem é classificada pelo resultado pendente. “Sem outra origem no corpus” não significa ausência da própria pessoa ou ausência numa população institucional: significa que a **contraparte de outra origem** não aparece no corpus considerado.

| P5B16 | Todas as origens pendentes | Com sinal do vetoSQL | G1 com veto | G2 com veto |
|---|---:|---:|---:|---:|
|Outra origem da mesma base ausente do corpus|1945|1929|657|1272|
|Outra origem ainda não admitida|0|0|0|0|
|Contraparte admitida naSilver, sem referência|4980|4938|1040|3898|
|Contraparte com referência publicada|105|105|49|56|
|**Total**|7030|6972|1746|5226|

Entre as105com contraparte publicada,101recuperaram candidato puro e4tinham somente referência impura. São uma partição desse recorte, não105casos adicionais nem medida de recuperabilidade. A presença de referência verdadeira no avaliador não autoriza usar o gabarito na operação ou ignorar limiar/margem/evidência.

**EntradaB9, só grupo novo:**1.292/4.821novas origens ficaramINDEFINIDA;1.282dessas têm o sinal de veto(99,23%). O cruzamento efetivamente disponível mostra **287/1.282sem outra origem no corpus e995/1.282com contraparte futura**; nenhuma das1.282tinha contraparte já admitida. Para todas as1.292, os números são291e1.001, respectivamente. Não misturar esses dois denominadores. A competição por candidatos de outros grupos e a ausência temporal de contraparte coexistem; uma não demonstra causalmente a outra. Nas1.292,1.092tinham candidatos somente do grupo anterior,159dosdoisgrupos,31sódoatual e10nenhumGold;1.251/1.292atingidas por referências anteriores. São outra dimensão, não uma soma com disponibilidade.

NoB1,158das159novasINDEFINIDA tinham o veto;37dessas158sem contraparte no corpus e121com contraparte futura. A diferençaB1/B9 não autoriza atribuir todo aumento ao tamanho do estoque sem separar perfis/candidatos/ordem. Na referência de13/12e no piloto40k não existe esse cruzamento; não copiar as proporçõesP5para eles, mesmo onde os totais coincidem.

## Decisões que explicam o comportamento vigente

1. **r1,23/11/2026 — GOV-V9-ETAPA3-GRUPO-GOLD-R1-20261123:** [decisão e matriz](Decisao_GOV_V9_Etapa3_Traducao_Grupo_Gold_R1_20261123.md#decisão-e-justificativa). GrupoSilver é trava de consistência, nãoUUIDGold nem autoridade herdada. Associação nova exige decisãoFS individual completa para aGoldautenticada. Grupo sem destino permaneceINDEFINIDA; singleton só funda referência quando busca realmente completa e censoGold/Silver comprova ausência de candidato. Preferência expressa por desdobrar em vez de fundir indevidamente. r2/herança foi contrafactual, não política.
2. **b1,24/11/2026 — GOV-V9-R1-B1-EVIDENCIA-SEGURA-20261124:** [aditivo de segurança](Decisao_GOV_V9_Etapa3_Traducao_Grupo_Gold_R1_20261123.md#aditivo-b1--segurança-da-origem-persistente-po-24112026-14h10-14h30-plano-v4-15h). ResumoGold não confere autoridade. Usar registros de origens persistentemente seguras com fundamentação vigente; candidato sem evidência segura comparável impede aprovação e nova identidade, sem fallback a resumo. Evita reforço circular de ligação probabilística pela recomposição deGold. UUIDretroalimentado isoladamente não ratifica probabilístico. ManterFS/TF/ranking congelados e fundamentações independentes. Abstenção não é ausência de candidato.
3. **Indíciosr1,24/11 — GOV-V9-R1-INDEFINIDO-INDICIO-20261124:** os códigosSEM_INDICIO/COM_INDICIO descrevem situações de grupo, não um vínculo. CandidatoGoldfraco impede rotular o grupo como ausência de candidato; membro com candidato próprio conserva seu motivoFS. Insuficiência, conflito e vínculos protegidos prevalecem.
4. **29/11 — GOV-V9-VIGENCIA-CADASTRAL-51835-20261129:** [precedência do ramo inferior](Decisao_GOV_V9_Vigencia_Cadastral_51835_20261129.md#precedência-do-ramo-inferior-e-regressões-da-candidata). Candidato rejeitado em vigente impede criação mesmo com autorização inferior selada. Evidência bruta e autorização permanecem auditáveis; referência/proteção preservadas. Rejeitar não demonstra, por si só, que a origem deva fundar nova identidade. O custo é pendência/fragmentação quando não há contraparte publicada; a política escolheu essa cautela, não uma garantia de que todo candidato rejeitado é pessoa existente.
5. **Precedências posteriores:** D4/A7de04/12 substituiu regras temporais antigas, P4retirouFULLoperacional e classeDaprovou a reancoragemCPF com as proteções próprias. Isso não revogou r1/b1 ou o veto aqui discutido. A exceção do inferior0,05 permanece **suspensa**. As referências antigas aoFULL/consenso temporal não são reativadas por esta análise.

## Alternativas conceituais, sem código ou decisão de adoção

**Grupo coeso:** investigar se um conjunto de origens pendentes, com evidência interna consistente e sem associação autorizável a referência, poderia fundar **uma identidade compartilhada**, em vez de ficarINDEFINIDA ou criar uma identidade por registro. Seria uma regra nova: hoje a coesão não torna o grupo autoridadeGold. “Coeso” ainda exige contrato próprio de cobertura, versões vigentes, direções internas, conflitos, abstenção e relação com candidatosGold. Não se escolhe novo limiar neste documento. Reutilizar agrupador congelado não prova que sua coesão seja certificação de não-vínculo externo.

Benefício possível: menos referências duplicadas que a criação individual e resolução de conjuntos com contraparte jáSilver mas sem âncora. Riscos: mistura entre bases por ligações internas erradas, falso consenso de evidências dependentes, amplificação posterior porGold/índice e fundação de autoridade circularb1. CPF/UUIDjáancorado, referências protegidas, integridade, vigência, abstenção e concorrência não poderiam ser contornados. A própria autorização de uma fundação alteraria r1/S4b(i), a precedênciaSQL e o que passa a fundamentar evidência segura: exige decisão funcional/metodológica futura, não cabe como otimização classeA.

**Variante ampla por registros isolados:** investigar hipoteticamente criar uma identidade para cada pendente elegível, mesmo com candidato rejeitado, sem exigir suporte de grupo. Código pode parecer simples, mas isso generaliza a troca do veto e tem alto risco de duplicação imediata/retrospectiva, fragmentação e custo de reavaliação/publicação. Posterior baixo ou recusa de candidato não prova pessoa nova; evidência incompleta/blocking falho não podem virar semcandidato. Essa variante não é recomendada como primeira investigação ou como consequência automática do diagnóstico; continua fora da política e deste mandato.

**Evidência histórica favorável que deve ser preservada:** o [planoV6/S4b](Decisao_GOV_V9_Plano_PO_V6_20261124.md) registrou o contrafactual1k da run45628489423/1: noFULLúnico,i→ii TP563→2255/FN1842→150/recall23,41→93,76%, semFP/fusão/desdobramento nessa amostra; duasondas TP606→2283, desdobramentos4→6. Não é dado novo nem prova de efeito atual: antecede29/11, usa outro recorte e não demonstra conformidade de publicação sob as regras vigentes. Não transferir esse ganho aoP5ou considerar a população abaixo “recuperável”. O cenário por registro era controle diagnóstico, não aprovação operacional.

### População potencial: teto de triagem, não previsão de ganho

- **Grupo:**4.938origens com veto e contraparteSilversemreferência emP5B16 são um **universo possível para examinar**; beneficiadas corretas podem ser zero. Não existe no agregado o grafo de grupos elegíveis, sua pureza/coesão, multiplicidade por pessoa ou demais vetos. Não são4.938pessoas nem4.938criações. As1.929sem contraparte não demonstram suporte verdadeiro entre origens; as105com referência trazem risco de duplicar identidade já existente. A regra proposta e dados necessários precisam vir antes de qualquer estimativa de benefício efetivo.
- **Ampla:**6.972origens com sinal de veto são apenas o teto das intervenções sobre esse sinal no mesmoP5B16. Não são6.972novas identidades corretas ou ganho líquido; outros vetos e proteções podem continuar impedindo criação. ParaB9novo,1.282é teto desse recorte, não de todos os20k.
- **40k:**21.365é o estoque de origens pendentes; o subconjunto com veto/grupo elegível é desconhecido. Não extrapolar6.972/7.030ou4.938/7.030para ele.
- **Referência13/12:**7.030pendências finais, mas motivos/contraparte/grupos não preservados nesse recibo; população beneficiável desconhecida. Igualdade de totais comP5não é equivalência individual.

### Custo futuro e recomendação

Estimativa preliminar do executor, **não medida nem orçamento autorizado**, em horas de trabalho de engenharia: grupo coeso, aproximadamente20–40h para definir contrato e integrar caminho isolado, mais8–16h de testes/análise; variante ampla,8–16h de implementação/contrato, mas também8–16h de testes e avaliação, com risco metodológico maior. Os intervalos dependem da decisão sobre autoridade de fundação e interação b1/r1/SQL; não são compromissos. CIemrunner é outra conta: usar a experiência de cerca de3h-runner por integração como hipótese de dimensionamento, não somá-la ao tempo humano nem prometer ganho.

Para ilustração de validação futura, os jobs históricos1k474s e10kA/B/C4567s, duas variantes e25%, dariam12.602,5s≈210min antes de adaptações/captura adicional. Isso é aritmética de referência, não medição do novo comportamento; formação de referências pode mudar muito o custo. Não reservarA/P5, escolher escala/amostra ou executar qualquer braço por essa conta. Um futuro plano precisará de cenário discriminante, controles de identidade/autoridade/efeitos, pre-registro, custos completos e autorização própria, preservandoTESTlacrado.

**Recomendação:** vale considerar futuramente uma investigação delimitada de grupo coeso, depois das pendências simples, porque há um grande contingente observadoSilversemreferência e um contrafactual antigo favorável que ainda não foi confirmado sob a regra vigente. O objeto deve ser benefício líquido versus duplicação/fusão/fragmentação/amplificação/custo, sem selecionar casos pelo resultado ou certificar pela redução deINDEFINIDA. Não priorizar a variante ampla como atalho e não implementar nenhuma das duas agora.

**Limite atingido da informação, não do orçamento:** faltam a separação completa bruto→r1→SQL por unidade, a distribuição nos recibos40k/13/12 e o grafo de grupos elegíveis/consequências individuais. O diagnóstico encerra com essas lacunas registradas; não se abriuSQL/painel/#38 nem se reconstruíram estados descartados. Os esclarecimentos acima não bloqueiam os encerramentos e a correção do auditor da mesma rodada.
