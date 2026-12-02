# GOV-V9-MANDATO-4.2-AUTONOMIA-20261130

> **Precedência de 01/12.** [Regime incremental, aceite FULL histórico e pré-registro DEV](Decisao_GOV_V9_Regime_Incremental_20261201.md). O aceite da cadeia FULL é histórico. A certificação operacional exige fila incremental e gabarito independente.

**DECIDIDO pelo Product Owner em 30/11/2026.** O mandato abaixo complementa o [mandato de 26/11](Decisao_GOV_V9_Mandato_E2E_Continuo_20261126.md) e a [delegação de 29/11](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7266961096). O item 8 identifica os dispositivos superados, o alcance das paradas e a nova condição de conclusão. A decisão do PO é anterior à integração deste registro. Cada implementação, medição, validação e ativação requer evidência própria.

## Retomada e parada em 30/11

Base da reconciliação: `b9d96daba1ef8be793c6b3807595f58c5c95b651`, squash documental da #1950. O incidente `b91425da5542a7052234fb9a` do Diagnostics 46363843033/1 identifica a CI 46363814084/1 nesse SHA. Apenas o job de impacto executou. Os 20 jobs condicionais foram dispensados. A validação física da Fase A é a do squash da #1949 em `c5be87f19`. [Relatório da Fase A](Relatorio_V9_Ensaio_10k_20261125.md#encerramento-da-fase-a-em-dev-e-reconciliação-do-caminho-crítico) · [Checkpoint de início](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7279838159).

**Parada global §9.c, nos termos do item 8.2.** Durante o inventário do requisito #1853, a revisão estática identificou uma falha de confidencialidade na fronteira de autorização da Resultado.Api nessa master. A análise incidiu sobre código versionado. Não se verificou ocorrência em ambiente implantado nem se acessaram entregas reais. O encaminhamento técnico foi reservado ao PO. A missão aguarda sua decisão sobre a remediação e a retomada. Este registro não aprova a entrega §4.2 nem altera evidências históricas.

**Estado da frente M1 na parada.** A #1948 permanece aberta em draft, com conflito na base e falha de compilação CS0618 no HEAD `8679e3290`. O check determinístico falhou antes da execução dos testes. O precedente de sucesso no HEAD `afa277126` cobre TestServer e unidades. Integração, prova SQL de pertencimento e autorização por recurso até o receptor permanecem pendentes. [PR #1948](https://github.com/lucianox777/Jornada/pull/1948) · [CI do HEAD](https://github.com/lucianox777/Jornada/actions/runs/46210983080).

**Marcos.** E2E_NUCLEO_PASS e E2E_INTEGRAL_PASS continuam pendentes. Nenhum ensaio de escala foi iniciado nesta retomada. A reconciliação completa, a Frente 2, a paridade INCREMENTAL, o projeto do passe e os orçamentos continuam abertos.

## Emenda do PO de 30/11 às 10h40 BRT — redação vigente

**DECIDIDO pelo Product Owner, em decisão transmitida pela supervisão.** O PO informou que a Resultado.Api não estava implantada e que não havia dados reais envolvidos. Reclassificou o achado do [checkpoint 7279924424](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7279924424) como vulnerabilidade em código DEV e encerrou a parada global. Retomar a §4.2 com a remediação da #1853 como primeira frente. Revisar Jornada.Api, Serving, busca semicega e Apoio pelo mesmo critério. A validação da correção e da cobertura segue pendente.

No item 8.2 do texto original transcrito abaixo, a expressão “§9.c (segurança)” passa a “§9.c quanto a incidente (8.2.1.a)”. Aplica-se o novo item:

- **8.2.1.a — Incidente.** Dado real ou PII exposto, segredo ou credencial vazados, falha em ambiente implantado ou dúvida fundamentada sobre implantação ou exposição até esclarecimento implicam parada global. Aguardar o PO para resposta a incidente, rotação de credenciais e avaliação LGPD.
- **8.2.1.b — Vulnerabilidade em código DEV, sem implantação e sem dado real.** A missão continua. Corrigir na frente afetada com teste negativo que reprove antes, evidência local registrada, positivos de acesso legítimo, correção mínima, teste e correção no mesmo push, revisão do diff e merge protegido com checks verdes. Informar o PO no checkpoint. Commits, logs, artefatos e comentários públicos devem preservar a confidencialidade dos detalhes exploráveis até a integração. Em seguida, registrar a descrição técnica conforme GOV-DOC-01.
- **8.2.1.c — Matéria reservada.** Escalar sem corrigir quando a remediação mudar o contrato com as Secretarias, inclusive a forma de autenticação, tocar identidade ou o vencedor #38 ou envolver outra matéria do item 5. Suspender apenas a frente afetada e prosseguir com o trabalho independente.

As demais condições de 8.2 e os registros históricos da parada permanecem aplicáveis no seu contexto.

## Aplicação do item 8.2.1.a na retomada

**Estado operacional em 30/11, posterior à decisão das 10h40.** Uma conferência somente de leitura encontrou evidência operacional incompatível com a premissa de ausência de implantação. A dúvida fundamentada sobre o alcance aciona o novo item 8.2.1.a. O executor interrompeu a frente técnica e informou os elementos de identificação diretamente ao PO. O registro público preserva a confidencialidade da remediação.

O levantamento usou metadados e inventário de processos. Não houve tráfego de teste nas APIs, consulta a entregas ou comprovação de exposição de dados. A correção da #1853, o teste local pré/pós e a revisão integral das outras fronteiras permanecem pendentes. A próxima ação depende de o PO esclarecer a classificação do ambiente e decidir o tratamento e a retomada.

## Decisão do PO de 30/11 às 10h55 BRT — retomada da #1853

**DECIDIDO pelo PO em resposta ao [checkpoint 7280277087](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7280277087).** Os dois nós de `jornada-local` constituem laboratório local do PO exclusivamente sintético, sem histórico de dados reais. Para o mandato, a presença do serviço nesse laboratório e sua acessibilidade em rede, por si sós, não caracterizam implantação institucional nem incidente. A classificação vigente é **8.2.1.b**. A parada global anterior está encerrada. A primeira frente da §4.2 é a correção da #1853.

A parada global permanece aplicável diante de indício concreto ou suspeita fundamentada de comprometimento, exposição de dados reais, vazamento de segredo ou credencial, ou isolamento não comprovável. Possibilidade teórica não interrompe a missão. Testes e correções ocorrem exclusivamente em ambientes descartáveis e isolados. O §5 continua protegendo o laboratório, cuja atualização após integração cabe ao PO. Esta decisão substitui a classificação de parada do checkpoint anterior. O aceite técnico continua dependente das provas da #1853.

## Decisão do PO de 30/11 às 11h25 BRT — contrato aditivo da #1853

**DECIDIDO pelo PO.** Em resposta ao [checkpoint 7281013097](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7281013097), fica autorizada a operação pública aditiva de leitura por nome da Jornada.Api. Deve autenticar e autorizar como a consulta atual de entregas, restringir a leitura ao gestor identificado pela credencial, dar respostas indistinguíveis para ausência e entrega de outro gestor e preservar confidencialidade, permissões e rastreabilidade. O aceite exige retrocompatibilidade integral sem ação das Secretarias, positivos e negativos da operação nova e regressão das existentes.

**Precedência.** A partir desta decisão, o executor pode decidir alterações aditivas e retrocompatíveis que não exijam ação das Secretarias, não exponham novas categorias de dados e não ampliem nem enfraqueçam permissões ou fronteiras de autenticação, autorização ou confidencialidade. Restrições para corrigir vulnerabilidade seguem 8.2.1.b. O item 8.2.1.c passa a ser interpretado segundo esta delegação. Permanecem as demais reservas do item 5. A aprovação do contrato e sua validação física são marcos distintos.

**IMPLEMENTADO na candidata da #1853.** DECIDIDO PELO EXECUTOR POR DELEGAÇÃO. Preservar as interfaces anteriores, usar uma única chamada delegada e registrar o identificador de correlação na autoridade. Antes da mudança, quatro casos dirigidos reprovaram na base de código b9d96daba. Após a correção, 91 testes .NET dirigidos e 21 testes Python passaram. A prova do filtro em SQL Server real executou um teste com sucesso em rede interna descartável sem porta publicada. Os testes cobrem leitura legítima, escopo, correlação, ausência, pertencimento e operações anteriores. CI e validação do squash continuam com evidências próprias. Detalhamento técnico público após integração.

## Texto integral recebido do PO

MANDATO DO PO (30/11) — GOV-V9-MANDATO-4.2-AUTONOMIA-20261130
Reconciliação do caminho crítico (§4.2) e continuidade com autonomia do executor. Complementa o GOV-V9-MANDATO-E2E-CONTINUO-20261126 e a delegação de 29/11 23:22 BRT (#1851, comentário 7266961096). Registrar conforme GOV-DOC-01.

1. OBJETIVO
Reconciliar o caminho crítico do E2E DEV a partir do master pós-Fase A, executá-lo até E2E_INTEGRAL_PASS e prosseguir, sem aguardar o PO, com a preparação técnica para produção delegada neste mandato (itens 2.4, 2.5 e 3), salvo nos temas do item 5.

2. ENTREGA DA §4.2
2.1 Inventário completo (implementado, integrado no master, validado fisicamente, evidência, lacuna real, dependência, critério de aceite) somente para o caminho §4.3–§4.9: E2E núcleo (ZIP → HTTP → Bronze → Processor → Silver → Gold de fatos → Runner V9 → linkage → Gold Pessoa → Serving/APIs, inclusive 10k por HTTP), Resultado.Api/OpenAPI (#1853), busca semicega (#1854, #612, #539), Solução de Apoio e ZIP (#1855, #1194, M1 AA01/CRA1), demais superfícies (#1345) e workflow final.
2.2 Demais requisitos do plano de 22/11: uma linha cada, "fora do caminho crítico" e motivo; promover ao inventário completo se revelar dependência.
2.3 M1: posição no caminho pela dependência real, preservada a prioridade de M1 vigente. PR #1948: decidir entre corrigir (CS0618, Func<Task>) e retomar, ou fechar e reaproveitar, preservando histórico e evidências (ver 8.1).
2.4 Frente 2: idempotência de entrega por gestor + SHA-256 (D8); vigência cadastral durável na origem e uniformização do Processor sem dependência da ordem de chegada (A7). Entram no caminho crítico DEV se houver dependência técnica demonstrada; caso contrário, após E2E_INTEGRAL_PASS. Retenção e expurgo: ver 5.e.
2.5 Bloqueios de produção:
 a) INCREMENTAL V9: projeto, estimativa e implementação em DEV autorizados. Paridade obrigatória: a partir do mesmo estado inicial, corte temporal, modelo, evidências elegíveis e proteções de identidade, INCREMENTAL e FULL produzem as mesmas decisões, vínculos, estados, propagação e efeitos persistidos. Cobrir cargas sucessivas, correções cadastrais, chegada posterior de CPF, entregas fora de ordem, reavaliação de não resolvidos, preservação de referências estabelecidas, replay, retry, rollback e ausência de propagação indevida. Demonstrar custo proporcional ao lote e às identidades e registros por ele afetados, não à base total. Divergência de decisão é escalada.
 b) P_FIRST_BIRTH_YEAR: somente projeto — opções, impacto esperado em recall do blocking e FDR, necessidade de recalibração — entregue ao PO.
2.6 Orçamentos definitivos de 100k e produção (delegação de 29/11, item 2), com RSS medido no 10k e nas escalas do item 3. A capacidade da infraestrutura de destino é insumo do PO; enquanto ausente, registrar como pendência, sem bloquear.
2.7 Orientação de preenchimento de dataReferencia às Secretarias, ao gerador homologado e ao ApoioSecretarias.
2.8 Saída: caminho crítico atualizado, versionado e publicado na #1851, com ordem de execução e fundamento de cada escolha. Requisitos exclusivos de produção não retardam injustificadamente o E2E DEV.

3. ENSAIO DE ESCALA (DEV, somente sintético)
3.1 Após E2E_INTEGRAL_PASS, fica autorizado o FULL operacional de até 100 mil pessoas-base sintéticas, independentemente do INCREMENTAL, e escalas intermediárias (ex.: 20k, 50k) pré-registradas antes de qualquer medição, nunca escolhidas pelo resultado.
3.2 Antes de executar: comprovar a capacidade efetiva do ambiente considerando conjuntamente Runner, SQL Server, API, Processor, sistema operacional, armazenamento e instrumentação; reancorar as projeções de memória nos picos medidos (a âncora de 85229684 foi imputada; o pico 10k da seed 355 medido na run 46345330260 supera a âncora usada). Insuficiência comprovada → §9.h somente para a execução afetada (ver 8.2); contratar infraestrutura continua vedado.
3.3 Pré-registro vinculante: populações, seeds, número de execuções, horas de runner, consumo de recursos, critérios de repetição e de parada. Ultrapassar exige decisão expressa do PO.
3.4 Medir o pico de memória em todas as execuções e separar o custo de formação inicial da base, do FULL de referência e dos lotes incrementais (população residente, volume recebido, identidades afetadas).
3.5 Após o INCREMENTAL validado em escalas menores: lotes de tamanho equivalente sobre bases crescentes até 100k, com paridade e proporcionalidade do custo.
3.6 Ao final, revisar as projeções municipais: capacidade, gargalos e alternativas.
3.7 Gerar massas com o gerador sintético existente para estes ensaios não constitui Fase B/C nem campanha científica. A campanha científica de 100k de 21/11 é evidência histórica e não comprova a viabilidade do FULL operacional.
3.8 Não autoriza TRAIN, VALIDATION, TEST científico, recalibração, alteração do blocking, reuso de autorizações únicas consumidas (coorte 85229684), HML, PROD, ativação ou dados reais.
3.9 Os ensaios usam workflows DEV criados ou adaptados para este fim. Workflows reservados ao PO, inclusive a campanha científica v9-standard-linear-100k e execuções da coorte 85229684, permanecem reservados; nenhuma guarda de ator é alterada.

4. AUTONOMIA DO EXECUTOR
Decidir e executar sem consulta prévia: ordem de trabalho; critérios e orçamentos pré-registrados; harness, fixtures, workflows e testes; execuções DEV e repetições após correção; adaptações de contrato sem efeito em identidade; otimizações do blocking que preservem comprovadamente o conjunto de candidatos (mesma semântica dos predicados e digest idêntico do conjunto de pares candidatos nas referências de regressão); integração por merge protegido com todos os checks e gates verdes; fechamento por gates com validação pós-merge. Uma frente principal por vez; trabalho independente segue enquanto uma CI roda.

5. RESERVADO AO PO (escalar com ⚠️ e seguir com trabalho independente)
a) produção ou dados reais;
b) mudança do vencedor #38 ou de seus componentes (parâmetros M/U, TF, scorer Fellegi-Sunter, regras de decisão e desempate, limiares e critérios científicos de qualidade), da prioridade de não fundir pessoas ou da política D;
c) qualquer alteração que mude o conjunto de candidatos avaliados pelo #38, inclusive critérios de inclusão ou exclusão do blocking;
d) ciência nova (calibração, TRAIN, VALIDATION, TEST) ou ampliação de escopo além deste mandato;
e) habilitar a retenção ou acionar consolidação/expurgo de ingestao.item_processado: além de A7 implementado, integrado e validado, com prova de preservação da vigência e do corte histórico, exige autorização expressa do PO;
f) exclusão ou alteração de evidência registrada;
g) mudança de contrato com as Secretarias que exija ação delas, exceto orientação de preenchimento;
h) ultrapassar tetos pré-registrados de escala.

6. SALVAGUARDAS
- Pré-registro antes da medição; proibido escolher seed, amostra, subconjunto ou referência pelo resultado.
- FAILs e resultados desfavoráveis nunca são apagados; revisão de critério posterior a resultado é registrada como tal.
- Contadores determinísticos da seed 355 estáveis no mesmo SHA; diferença exige explicação.
- Independência do gabarito, custódia do #38, proteções de identidade e validade das evidências por SHA.
- Cada decisão registrada como "DECIDIDO PELO EXECUTOR POR DELEGAÇÃO", com fundamento (GOV-DOC-01).
- Executor único com escrita (Codex). ChatGPT avalia; a supervisão (Claude) revisa; nenhum dos dois decide.

7. SUPERVISÃO
A supervisão agendada foi suspensa pelo PO. A revisão do supervisor ocorre quando o PO solicita e não é pré-condição para matérias delegadas. O executor continua verificando comentários SUPERVISÃO na #1851 antes de cada push e ao fim de cada CI; permanecem as regras do adendo de 26/11 (adoção, recusa justificada, apontamentos de rigor no checkpoint seguinte).

8. PRECEDÊNCIA
8.1 Ficam superadas exclusivamente: no §3.f e no §7, a vedação de 100k (só nos termos do item 3); no §7, "Implementar S4b(ii) ou INCREMENTAL" (só INCREMENTAL em DEV); no §3.c e no §7, a vedação de fechar PRs antigas (só a #1948); no §3.b, a vedação de gerar massas (só as massas sintéticas do item 3, sem abrir Fases B/C); na D10 de 29/11, o congelamento da #1948; e o §9.j, cuja declaração de MISSÃO CONCLUÍDA passa a ser seguida dos itens 2.4, 2.5 e 3, sem parada. S4b(ii) continua vedado.
8.2 Escopo das paradas: as paradas do §9 suspendem apenas a frente afetada; o executor registra, escala e segue com o trabalho independente autorizado, mantida a prova de isolamento do §5 antes de qualquer operação com estado. Param a missão inteira: §9.c (segurança), §9.d (custódia), §9.f quanto a isolamento não comprovável e §9.g (nada executável restante). No §9.f, credencial ausente ou infraestrutura indisponível suspendem só a frente afetada.
8.3 Demais restrições, Fases B/C/D e matérias reservadas permanecem.
8.4 Nova conclusão: MANDATO §4.2 CONCLUÍDO quando houver E2E_INTEGRAL_PASS, Frente 2 integrada, INCREMENTAL DEV validado com paridade, ensaio de escala executado ou encerrado por §9.h, projeto de P_FIRST_BIRTH_YEAR entregue e projeções municipais revisadas. Então aguardar o PO.
8.5 Reconciliar conforme GOV-DOC-01 somente as decisões que este mandato altera.

9. COMUNICAÇÃO
Checkpoint na #1851 a cada marco (entrega da §4.2, início e fim de cada item, integração, ensaio de escala, incidente). Primeira linha: MASTER <sha> | ETAPA <item>; última linha: próximo passo. O PO é informado, não consultado, exceto no item 5.

## Parada global por exposição de credencial em registro de CI, 30/11/2026

**Aplicação do item 8.2.1.a.** Durante a verificação de uma candidata DEV, o executor identificou uma credencial de CI em claro em registro público. Os metadados confirmaram a inicialização do serviço descartável correspondente. O valor e a referência técnica foram reservados ao PO. O funcionamento do serviço ficou comprovado; acesso de terceiros, exposição de dados reais e comprometimento do laboratório do PO não foram observados. A evidência original foi preservada.

O executor suspendeu as frentes e informou o PO. O tratamento do incidente, a avaliação de alcance e a retomada aguardam decisão do PO. O fato é posterior à autorização das 11h25 e distinto da vulnerabilidade DEV da #1853 e da falha operacional de sequenciamento da #1954. Master observada `9b620ff858d29c7bc9340b255cd6fca24f60792a`. [Checkpoint sanitizado](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7282487098)

## Decisão do PO de 30/11 às 12h40 BRT — credenciais efêmeras de CI e retomada D8

**DECIDIDO pelo PO em resposta ao checkpoint 7282487098.** A senha da execução 46446084152 pertencia ao contêiner SQL descartável do workflow de consolidação de schema. O próprio workflow a gerou a partir de padrão já público. O job encerrou em runner hospedado pelo GitHub. O PO concluiu que o registro não acrescentou informação ao padrão versionado e determinou tratamento localizado para este caso. Todos os ambientes atuais do PO, inclusive o laboratório, usam exclusivamente dados sintéticos de desenvolvimento e não recebem acesso real de Gestores. Isso reduz o impacto potencial. A parada global registrada acima terminou às 12h40. [Checkpoint de origem](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7282487098)

**Emenda ao item 8.2.1.** Uma credencial efêmera de CI continua sensível. Seu aparecimento em registro recebe tratamento localizado se o executor comprovar conjuntamente que o workflow a gerou sem segredo de repositório ou organização, que o serviço era descartável em runner hospedado efêmero sem acesso externo, que o job encerrou e que o valor ou padrão está ausente de outras configurações versionadas. Se o job que expôs a credencial ainda estiver ativo, cancelar imediatamente. A classificação deste episódio pelo PO é específica. Casos futuros exigem essas comprovações. Segredos institucionais, tokens, credenciais de ambiente com dado real ou acesso real de Gestores, alcance indeterminado e indício concreto ou suspeita fundamentada de comprometimento de ambiente persistente, inclusive DEV, exigem parada global.

**Laboratório e bloqueio de produção.** O laboratório deve usar credenciais próprias, independentes da CI. Cabe ao PO substituí-las se necessário. Essa providência não condiciona a retomada. Antes de qualquer ambiente com dado real ou acesso real de Gestores, exigir credenciais exclusivas, aleatórias, geridas como segredo e independentes dos padrões de CI e do laboratório.

**Retomada.** Corrigir na própria #1955 a divergência entre o manifesto D8 e o DDL consolidado, bem como o ciclo da credencial de CI pelo item 8.2.1.b. Preservar as evidências históricas. Cada novo squash exige que os gates aplicáveis da master vigente e da PR candidata tenham terminado com aprovação.

**IMPLEMENTADO na candidata por delegação.** Gerar uma senha aleatória a cada tentativa, mascará-la antes do uso e executar o SQL em contêiner sem interfaces de rede externas nem portas publicadas. O cliente usa a conexão local dentro do contêiner. O transporte da senha usa o ambiente do processo. O job verifica os arquivos de evidência antes do upload e elimina a cópia temporária privada ao encerrar. O teste de regressão usa um marcador sintético e recusa geração previsível, ausência de máscara, transporte em argumento e evidência que contenha o marcador. O teste reprovou no workflow anterior. A candidata passou nos controles locais. A prova do SQL descartável produziu o fingerprint estrutural registrado em `CANDIDATE_INFO.json` depois da regeneração do DDL pelo manifesto de 78 migrações. O aceite final vincula-se aos checks protegidos do SHA da candidata e ao pós-merge.

**Ajuste da prontidão em CI.** Na primeira candidata isolada, o SQL estava pronto mas o cliente não alcançou o servidor usando o nome local. No mesmo contêiner sem rede externa, a consulta de controle passou pelo endereço de loopback IPv4. A candidata passou a usar esse endereço também nas migrações e limitou o tempo de cada tentativa de conexão.

## Parada global no pós-merge da D8 em 30/11/2026

**Aplicação pelo executor da decisão do PO das 12h40, item 8.2.1.** Após o squash da #1955 em `c99c4a3fd0e673ba58776df59b668448a152f814`, o executor confirmou exposição de credencial de serviço no registro de outra CI. A comparação privada confirmou o valor sem máscara na execução atual e no registro de execução anterior, cada qual com o valor correspondente. O padrão aparece em múltiplas configurações versionadas. O isolamento contra acesso externo durante o job ficou sem comprovação. Os itens **b** e **d** da exceção de credencial efêmera impedem enquadrar o novo caso em tratamento localizado. A condição sintética dos ambientes continua conforme a informação do PO. A apuração não estabeleceu acesso de terceiros, exposição de dado real ou comprometimento de ambiente persistente.

**Contenção executada.** O executor cancelou a CI ativa assim que confirmou a emissão do valor pelo mesmo serviço em execução anterior. O GitHub confirmou o encerramento da CI e dos jobs que haviam inicializado serviços. O executor preservou as evidências e restringiu os identificadores técnicos à comunicação com o PO. A parada global e a suspensão de novos merges valem a partir deste achado. A resposta para o caso específico das 12h40 permanece no histórico.

**Estado da entrega.** D8 e a correção do workflow de consolidação estão integradas. As três vias de instalação produziram o mesmo fingerprint, e a regressão passou no gate de schema da candidata e da master integrada. A CI global pós-merge terminou cancelada. O aceite global e a retomada aguardam decisão do PO. [Checkpoint do incidente](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7283903345) · [Integração da D8](https://github.com/lucianox777/Jornada/pull/1955)

O Diagnostics correspondente confirmou SHA, tentativa e os 21 jobs da CI original. Cinco passaram, dois foram dispensados, onze foram cancelados e três agregadores encerraram com falha. O gate de pós-merge continua sem aprovação.

## Decisão do PO de 30/11 às 13h45 BRT sobre a CI pós-D8

**DECIDIDO pelo PO** em resposta ao [checkpoint 7283903345](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7283903345). A ocorrência no jornada-ci pertence à mesma classe do caso das 12h40. O padrão público estava restrito a workflows de CI efêmeros. Nenhuma configuração versionada de ambiente persistente o utiliza. O jornada-local recebe a senha do ambiente do PO. O PO ratificou o cancelamento da run 46455339313, determinou tratamento localizado e encerrou a parada global.

**Precedência.** Na regra das 12h40, substituir as condições (b) e (d). Para (b), verificar na configuração versionada que o serviço executa em contêiner de runner hospedado pelo GitHub e encerra com o job. Verificar a rede do serviço, a ausência de conexão com ambiente persistente e a ausência de mecanismo de exposição externa, como túnel, runner self-hosted ou endpoint público. Publicação de porta apenas no host do runner é compatível com esse isolamento. A verificação por construção dispensa prova negativa de acesso. Para (d), o valor ou padrão deve estar ausente de configuração versionada de ambiente persistente. Sua repetição em outros workflows de CI efêmeros permite tratamento localizado. As demais condições do item 8.2.1, a responsabilidade do PO pelo laboratório, a preservação de evidências e o bloqueio de pré-produção continuam vigentes.

**Remediação autorizada, 8.2.1.b.** Em todos os workflows com senha de serviço SQL, gerar valor aleatório próprio da execução, mascará-lo antes do uso e impedir divulgação em log, comando, connection string impressa, diagnóstico e artefato. Um gate deve reprovar derivação a partir de valor público ou exposição sem máscara.

**Exceção única de integração.** Somente a PR desta remediação pode ser integrada após todos os seus checks aplicáveis passarem com a CI da master c99c4a3 cancelada. O pós-merge aprovado no SHA resultante também valida D8 (#1955). Qualquer falha requer apuração de causa antes de atribuí-la à D8 ou à remediação. Retomar a §4.2 somente depois da integração e da aprovação de todos os gates aplicáveis da nova master.

**IMPLEMENTADO na candidata por delegação.** A #1957 substitui a inicialização declarativa dos cinco serviços SQL afetados por geração e mascaramento dentro do job, com a porta restrita ao loopback do runner. Jobs que usam Compose obtêm a credencial aleatória no bootstrap. O gate percorre as definições de workflow e os inicializadores SQL. A regressão local identificou as configurações anteriores. Os testes exercitam duas gerações independentes, transporte pelo ambiente, mascaramento e rejeição de evidência com marcador sintético. A validação integrada depende do SHA do squash. [PR de registro e correção](https://github.com/lucianox777/Jornada/pull/1957)

### Verificação pós-merge da remediação das 13h45

A #1957 foi integrada em `53c40c205040a5c54847b50da346a41daf0c171f` após os 13 checks da candidata. A CI 46468983897/1 passou. O Diagnostics 46470808288/1 confirmou os 21 jobs do SHA, com 16 aprovados e cinco dispensados. A conferência dos logs identificou duas sequências com formato de senha no teste unitário do bootstrap. A análise as vinculou à emissão de comandos de máscara durante o teste verboso. O teste cria arquivos temporários e simula a consulta ao Docker. Esses valores pertenciam às fixtures e não foram usados por um serviço SQL. O job estava encerrado.

**DECIDIDO PELO EXECUTOR POR DELEGAÇÃO.** Isolar a fixture do ambiente do job e testar o registro de máscara em um diretório e fluxo de saída privados. Uma regressão externa executa a suíte no modo verboso da CI e verifica os dois fluxos e o registro de credenciais do job. Esse teste reprovou em 53c40c2 antes da correção. As evidências originais foram preservadas. Aplicam-se as regras ordinárias de merge protegido. [Checkpoint de integração](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7285668298)

**VALIDADO em DEV.** Na master `53c40c205040a5c54847b50da346a41daf0c171f`, os 12 workflows aplicáveis passaram e o watchdog foi dispensado. Esse pós-merge satisfaz o aceite da D8 (#1955) autorizado pelo PO às 13h45. A exceção de integração da #1957 foi consumida. [Verificação da D8](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7286524016)

A [#1958](https://github.com/lucianox777/Jornada/pull/1958) integrou o isolamento da fixture por squash ordinário em `77e60b330dc1b01bda4a677f38291243bc9f2d27`. Onze workflows aplicáveis passaram e o watchdog foi dispensado. O Diagnostics reconciliou a CI 46474760993/1 com os 21 jobs originais, 16 aprovados e cinco dispensados. A conferência dos logs dos dez workflows originais encontrou zero correspondências nos formatos completos de senha dos inicializadores inspecionados. A retomada da §4.2 ocorreu depois desses gates. [Diagnostics](https://github.com/lucianox777/Jornada/actions/runs/46476407517) · [Checkpoint da retomada](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7287669936)

### Decisão do PO de 30/11 sobre a leitura da custódia no workflow integral

A autorização específica do PO resolve a escalada 7287883539. O job que recupera e verifica a cópia 15076996165 pode declarar, em nível de job, somente `actions: read` e `contents: read`. A decisão temática registra o alcance da exceção ao §7, as verificações obrigatórias e o plano para a expiração de fevereiro de 2027. [Custódia e plano da §4.3](Decisao_GOV_V9_Custodia_Vencedor38_20261125.md#leitura-no-e2e-integral-e-plano-de-continuidade-da-43)

## Decisão do PO de 30/11 às 20h15 BRT sobre isolamento entre cadeias

**DECIDIDO pelo PO.** Emenda ao item 8.2 na aplicação do §9.f. A parada global do [checkpoint 7294531845](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7294531845) está encerrada. A [tentativa 46530620803/1](https://github.com/lucianox777/Jornada/actions/runs/46530620803/attempts/1) permanece FAIL. A causa específica da indisponibilidade permanece indeterminada.

A parada global é obrigatória se o isolamento externo em relação ao jornada-local, à máquina do PO, a HML, PROD ou a qualquer ambiente persistente não puder ser comprovado, qualquer que seja o runner. A prova por construção requer configuração versionada de runner hospedado, recursos criados e destruídos na própria tentativa e ausência de conexão, credencial ou endereço de ambiente persistente. A decisão dispensa prova negativa de acesso.

Com isolamento externo comprovado, dados exclusivamente sintéticos e recursos descartáveis, a perda de isolamento interno entre processos, portas, serviços, bancos ou fases suspende a frente afetada. O executor preserva as evidências, diagnostica, corrige, testa e retoma pelos gates ordinários. Cada operação que altera estado depende da comprovação prévia do isolamento necessário a ela.

Antes do primeiro ZIP de cada cadeia, comprovar encerramento do grupo anterior e ausência de remanescentes, proprietário da porta e identidade do banco SQL da tentativa. Preferir portas distintas, reprovar um processo residual em teste negativo e verificar a limpeza final. A resposta HTTP de saúde, sozinha, é insuficiente. **DECIDIDO PELO EXECUTOR POR DELEGAÇÃO.** No integral Linux, separar o receptor da primeira cadeia (5188) dos hosts do FULL (5088 e 5089), identificar os sockets de escuta pelo processo e confrontar o destino SQL com o contêiner da tentativa e a identidade residente.

**DECIDIDO pelo PO.** A [#1965](https://github.com/lucianox777/Jornada/issues/1965) passa ao caminho crítico antes de E2E_INTEGRAL_PASS. Jornada.Api deve emitir em ambas as camadas Retry-After em segundos até reabertura em todo 429; Resultado.Api deve propagar status e cabeçalho. Atualizar ambos os OpenAPIs, exigir o cabeçalho no contrato e demonstrar conformidade nos dois hosts. Separar cotas configuráveis de entrega, status e busca por nome, preservando a proteção contra abuso. Esgotar uma cota deve permitir usar as demais nas duas camadas. Apoio, gerador homologado e harness respeitam o prazo (60 segundos se ausente), conservam a chave idempotente e o ZIP, aplicam jitter e limites de tentativas e espera total, encerram ou adiam ao atingir o limite e aumentam o intervalo das consultas de status. Exigir testes positivos e negativos de autenticação, autorização, confidencialidade e D8. Mudança aditiva delegada, sem ação das Secretarias.

**DECIDIDO pelo PO.** A [#1966](https://github.com/lucianox777/Jornada/issues/1966) tem baixa prioridade e será executada após E2E_INTEGRAL_PASS. Renomear “Apoio às Secretarias” para “Apoio ao Gestor”. Inventariar interface, instalador, documentação, OpenAPI, workflows, projetos e namespaces; mudar identificadores internos somente se justificado. Preservar contratos, artefatos históricos e evidências. A abertura das issues registra o escopo aprovado.
