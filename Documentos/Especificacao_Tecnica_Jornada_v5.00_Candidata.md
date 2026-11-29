> **PO 29/11/2026 — [vigência cadastral, 51835 e idempotência](../Solution/docs/Decisao_GOV_V9_Vigencia_Cadastral_51835_20261129.md).** Para a leitura da candidata, D4 reafirma a chave persistente e D5/D6 definem direção temporal. A Frente 1 conservadora de A3 foi aprovada. Exige prova de todas as confirmações no corte, inclusive RETRANSMITIDO. D8 e a vigência durável de A7 ficam para depois da Fase A.

> **ATENÇÃO — DOCUMENTO HISTÓRICO (30/10/2026):** esta versão candidata contém hipóteses e restrições de hospedagem superadas pelas decisões consolidadas na [Especificação Técnica v5.00 — visão unificada](Especificacao_Tecnica_Jornada_v5.00_Visao_Unificada_SQL_Fabric_Alternativo_2026-10-29.md). Em particular, a exclusão de SQL Database in Microsoft Fabric como alternativa HML/Produção (abaixo) **não é mais vigente**: SQL Server institucional **ou** SQL Database in Microsoft Fabric são alternativas de hospedagem da **única** autoridade transacional SQL por implantação, sem OneLake/Lakehouse/Analytics Endpoint obrigatório. A visão unificada também rege a seleção automática de parâmetros sem teto estatístico arbitrário anterior à avaliação, as três decisões separadas (solicitar, selecionar pelo Calibrador, autorizar uso) e a política V9 desligada até aprovação formal. Este arquivo permanece íntegro para rastreabilidade; não deve ser usado isoladamente como especificação operacional atual.

> **Emenda técnica candidata de 20/10/2026 — Calibrador V9/Gold:** a decisão vigente é descobrir os parâmetros iniciais do bootstrap sintético clean com o Calibrador V9 único, **sem limiar inferior pré-fixado e sem teto percentual arbitrário de duplicatas** na exploração. Avaliar fronteira de Pareto (falsas criações, pendências, cobertura e custo), publicar alternativas/faixas e recomendação justificada, ou declarar insuficiência. A FDR de vínculos, inferência com dependência por identidade, TEST lacrado e aprovação DT-15 são gates independentes; não se convertem em orçamento exploratório. A análise estática de #1162 não comprova a propagação de duplicatas entre ondas; exigir harness incremental Gold descartável em pelo menos três ordens com B-cubed padrão e cobertura, fusões, pendências e duplicatas. **DECIDIDO não significa IMPLEMENTADO nem VALIDADO**; #1164/#1165 ainda dependem de integração/ensaio no corte desta emenda. [Registro canônico e precedência](../Solution/docs/V9_Registro_Decisoes_Bootstrap_Gold_20261020.md). Esta emenda é candidata e não altera a especificação publicada v3.62.

> **Emenda candidata 29/09/2026:** para identidade e linkage prevalecem as [decisões canônicas](../Solution/docs/Decisoes_Canonicas_Identidade_Linkage_20260929.md). Esta candidata não substitui a especificação formal publicada e ainda contém descrições técnicas do HEAD a adequar.

> **Emenda técnica candidata de 27/10/2026 — DT-10/DT-15 V9 inferior:** a migration SQL canônica da [PR #1199](https://github.com/lucianox777/Jornada/pull/1199) introduz política versionada **default OFF**, sem ativação, vinculada por digest imutável à aprovação DT-15, ao modelo V9, ao fit, ao snapshot Gold V3 e aos dois limiares. A publicação exige candidato e posterior persistidos na mesma observação, abaixo do limiar inferior; motivo textual isolado não basta. O dossiê deve declarar origem representativa, mas essa etiqueta sozinha não comprova certificação. O teste positivo da procedure real em **LocalDB efêmero JornadaHarness**, com fluxo normal DT-15 de fixture e matriz LOWER/INTERMEDIÁRIO/SEM CANDIDATO/REPLAY, adulteração e atomicidade, é **obrigatório antes do merge**, sem bypass operacional nem uso de dados reais. A fixture classificada representativa é exclusivamente técnica, não aprovação institucional. **Estado no corte c4c748b6 (27/10):** SQL implementado e negativos OFF/replay legado testados; matriz positiva NÃO implementada/testada, loader REF do Calibrador C# único #1089 pendente, TEST final novo lacrado, aprovação institucional não concedida, ativação proibida. O sucesso de TRAIN 30k não supre esses gates. [Contrato de digest](../Solution/docs/DT10_V9_DT15_Policy_Digest_Contract.md) e [contrato de publicação/rollback](../Solution/docs/DT10_V9_Lower_Governed_Off_20261026.md). Esta emenda candidata não altera a v3.62 publicada.

# Especificação Técnica Jornada do Cidadão — Candidata v5.00

**Status:** CANDIDATA TÉCNICA — NÃO PUBLICADA  
**Identificador técnico citável:** `v5.00-candidata`  
**Versão normativa:** nenhuma; `candidate_specification_normative_version=null` até publicação formal  
**Baseline histórica publicada:** `Especificacao_Tecnica_Jornada_v3.62`  
**Base técnica de consolidação:** `master` corrente; o SHA exato somente é fixado no corte formal da candidata  
**SolutionSchema técnico corrente:** `3.70`  
**Issue de consolidação:** #141  
**Regra de versão:** `v5.00-candidata` identifica este baseline técnico para citação e rastreabilidade, sem convertê-lo em versão normativa publicada. A versão normativa continua inexistente até aprovação e publicação formal.

## 1. Finalidade e regra de precedência

Esta candidata consolida, sobre a Especificação Técnica v3.62, comportamentos, contratos e decisões já materializados e verificáveis no estado técnico corrente da Jornada. Ela não reescreve retroativamente a v3.62, não reconstrói por inferência uma suposta v3.64 ausente e não altera a proveniência da última release selada.

Até publicação formal desta candidata, a precedência permanece:

1. `RELEASE_INFO.txt` identifica a última release efetivamente selada e a Base Normativa declarada por ela;
2. `Especificacao_Tecnica_Jornada_v3.62.docx/.pdf` permanece o último texto de Especificação Técnica publicado;
3. a família de Requisitos v1.1, o DDL, OpenAPI, ADRs, documentação de arquitetura e testes descrevem o estado técnico candidato;
4. esta candidata é documento de consolidação e revisão, sem efeito de release por si só.

## 2. Arquitetura operacional SQL e Fabric

A Jornada possui uma única semântica funcional e uma única autoridade operacional relacional. Não existe bifurcação de regra de negócio por hospedagem.

- **Microsoft SQL Server é a tecnologia relacional normativa e o banco relacional operacional de HML/Produção**;
- SQL Server 2022 Developer/Testcontainers é a baseline obrigatória de desenvolvimento, CI e validação ordinária do DDL canônico, sem implicar uso da edição Developer em Produção;
- **SQL Database in Microsoft Fabric não é alvo operacional de Produção nem gate de release da candidata v5.00**; harnesses e evidências Fabric permanecem somente como histórico/compatibilidade técnica;
- Lakehouse e SQL Analytics Endpoint pertencem ao escopo analítico/compatibilidade e não substituem implicitamente o banco relacional operacional;
- a aplicação utiliza o mesmo contrato funcional e o mesmo adaptador SQL operacional, sem variantes de domínio específicas para Fabric.

A evidência histórica Fabric permanece válida como antecedente técnico, mas não precisa ser repetida contra o HEAD candidato para autorizar o corte v5.00 enquanto Fabric não for alvo operacional da release.

## 3. Identidade progressiva

A Jornada admite identidade progressiva e não condiciona a existência de uma observação válida à resolução canônica imediata da pessoa.

Cada **identidade persistente de origem** admitida recebe um `initial_uuid` estável, aleatório e não derivado de PII. O namespace persistente é definido por `(base_pessoa_origem_id, codigo_pessoa_origem)`, podendo a mesma Base ser utilizada por sistemas autorizados. `codigoPessoaOrigem` é opcional: uma observação sem código local continua válida, mas não recebe origem nem `initial_uuid` sintético. `idPessoaEntrega` é a ligação obrigatória entre Pessoa e fatos somente dentro da mesma remessa. O `initial_uuid` não é reciclado, não entra como evidência no score probabilístico e permanece distinto do vínculo canônico que possa ser posteriormente atribuído. Quando uma busca probabilística comprovadamente completa não encontra candidato para uma origem persistente, o próprio `initial_uuid` pode ser promovido a referência canônica com resultado `NOVA_IDENTIDADE`, mantendo modelo, política e universo auditáveis.

A persistência separa os conceitos:

- `identidade.pessoa`: entidade de identidade e autoridade de vínculo;
- `gold.pessoa`: projeção materializada para consumo analítico/serving;
- identidade de origem: referência estável do registro recebido;
- identidade canônica: vínculo eventualmente resolvido por CPF, retroalimentação interna governada, linkage ou correção governada.

### 3.1 Nome de referência e evidência nominal

Nome de referência é regra de **apresentação**, não atributo canônico de identidade. Quando houver `NOME_SOCIAL` declarado ou comprovado entre as observações correntemente vinculadas à Pessoa, ele possui precedência de apresentação sobre o nome civil; o nome civil permanece preservado no núcleo interno e não deve ser exibido em paralelo por padrão. A seleção deve ser única, derivada, auditável, com proveniência e instante de referência, e reversível sem sobrescrever a evidência de origem.

No Município de São Paulo, essa regra encontra base específica no **Decreto Municipal nº 58.228, de 16 de maio de 2018**, atualmente catalogado sem revogação expressa. O decreto estabelece a autodeclaração do nome social (art. 3º), restringe a identificação pelo registro civil aos sistemas internos de acesso restrito e aos casos absolutamente necessários (art. 4º, §§ 3º e 4º) e determina a incorporação do campo de nome social nos sistemas internos quando atualizados (art. 6º). Fonte oficial: `https://legislacao.prefeitura.sp.gov.br/decreto-58228-de-16-de-maio-de-2018/consolidado`.

`nome_referencia` pertence a serving/atendimento e **não** participa de blocking, features, LLR, posterior, margem ou calibração. Nome civil, nome social e variantes históricas permanecem observações próprias com proveniência, mas **não são presumidas evidências estatísticas independentes**: blocking pode recuperar candidatos por nome social e o Calibrador testa concordância, divergência, ausência unilateral/bilateral e dependência entre civil/social, sem peso pré-fixado. O scorer corrente não deve trocar o nome técnico do candidato pela referência de apresentação; eventual comparação de conjuntos de variantes exige nova versão calibrada do modelo.

A correção de identidade é governada e auditável; a plataforma não deve inferir titularidade institucionalmente controversa nem apagar a trilha histórica de agrupamentos, separações ou fusões.

### 3.2 Autoria canônica das decisões governadas

Atos governados que alteram ou encerram uma decisão de identidade devem possuir um evento append-only em `auditoria.decisao_identidade_evento`, persistido na mesma transação da mutação. A autoria é a credencial institucional `GESTOR` autenticada e vinculada ao Gestor responsável; cada ato recebe `operacao_id` gerado pelo SQL Server. `correlation_id` serve somente para correlação técnica da requisição e não substitui a identidade do decisor.

`controle.api_evento` continua sendo trilha de acesso/telemetria HTTP. O CPF opcional de agente declarado pela origem e armazenado apenas como HMAC não é prova de autenticação individual e, portanto, não é usado como autoria canônica do ato de identidade. Se o ledger não puder ser persistido, a decisão governada deve falhar atomicamente.

Quando houver confirmação humana, ela deve ser estruturada em apenas duas formas: `DOCUMENTO_VERIFICADO` ou `CONFIRMACAO_INSTITUCIONAL_SEM_DOCUMENTO`; evidência documental exige tipo de documento estruturado. Eventos que não constituem confirmação usam `evidencia_tipo = NULL`, e `evento_tipo` expressa a natureza operacional do ato. Texto livre (`ato_referencia`/`justificativa`) permanece contexto e não substitui a classificação.

### 3.3 Atualização das decisões de identidade e evolução V9 (29/09–12/10/2026)

A [decisão canônica de identidade e linkage](../Solution/docs/Decisoes_Canonicas_Identidade_Linkage_20260929.md) rege a candidata, sem efeito retroativo sobre a especificação v3.62 publicada. `initial_uuid` é origem imutável; `canonical_uuid` é a identidade corrente. Na divisão literal de UUID **sem CPF**, duas pessoas recebem **dois UUIDs canônicos distintos novos** (ou próprios anteriores comprovadamente admissíveis) e o UUID anterior fica histórico, sem sucessor único. Com CPF admitido, o titular conserva o UUID ancorado e o outro recebe sua própria âncora ou UUID novo. A decisão de 29/09 de evoluir a V8 como algoritmo único foi **superada em 12/10 pela DC-LK-V9**: a **V9 nominal conjunta é a arquitetura-alvo** para novos modelos, enquanto a V8 fica histórica para replay. A V9 permanece **somente em preview**, vedado dispatch operacional em `Rank/Resolve` sem snapshot calibrado, conferência matemática independente, teste sintético e gates DT-15; o veto demográfico fixo da V8 não deve ser convertido em requisito futuro V9. A ausência de nome social **não** recebe interpretação fixa: é hipótese a estimar/testar pelo Calibrador. Estas são **decisões de implementação pendente**, não descrição de funcionalidade já homologada.

## 4. Âncora CPF → UUID e ausência de CPF

Quando um CPF válido e governado está disponível, a resolução determinística CPF→UUID é a âncora externa de maior autoridade do vínculo. Conflitos de consistência não devem ser silenciados por regras probabilísticas.

NIS/PIS/PASEP/NIT usam um tipo canônico `NIS`, preservando a procedência no namespace; RG permanece qualificado por emissor e UF. **NIS e RG são identificadores secundários, não âncoras.** A Jornada pode validar estrutura, preservar declaração/comprovação e detectar reutilização inconsistente, mas esses identificadores não constituem Pessoa, não criam `identity_map`, não selecionam UUID e não competem com CPF. Uma Pessoa pode manter múltiplos números sociais e documentos históricos. O mesmo NIS observado sob Pessoas distintas gera sinal de qualidade, nunca fusão automática. A decisão detalhada está na ADR-006.

A ausência de CPF, entretanto, não impede a ingestão de um fato válido. O sistema deve preservar `cpf_declarado` quando informado, registrar o motivo de ausência quando aplicável e manter o estado da atribuição de identidade separado do fato finalístico.

## 5. Fatos independentes da resolução de identidade

Benefícios concedidos, serviços prestados e demais fatos finalísticos validamente declarados pelo Gestor devem ser materializados mesmo quando a identidade canônica ainda estiver pendente ou em conflito.

O modelo factual deve preservar o vínculo obrigatório com a observação de Pessoa da remessa e, **quando existirem**, a origem persistente e o código local da Pessoa. Deve preservar também sistema de origem, CPF declarado quando existente e estado da atribuição de identidade. `pessoa_uuid`, `pessoa_origem_id` e `codigo_pessoa_origem` não podem ser usados como requisitos artificiais para a existência do fato. A obrigatoriedade de `codigoRegistroOrigem` é declarada pelo schema versionado de cada Tipo de Benefício/Serviço, e não por uma regra global paralela do Processor.

A camada analítica deve conseguir distinguir, de forma explícita, fatos com identidade atribuída, pendente ou em conflito.

## 6. Linkage probabilístico e blocking

O linkage probabilístico é complementar às âncoras determinísticas e opera de forma versionada, reproduzível e conservadora.

**Decisão de arquitetura do núcleo:** [blocking complementar com referência IBGE — 27/09/2026](../Solution/docs/Decisao_Arquitetural_Blocking_Complementar_IBGE_20260927.md). Nome completo, dinâmico e combinado são **capacidades complementares de geração de candidatos**, apoiadas nas mesmas projeções e em uma união deduplicada que precede o único scorer C# Fellegi–Sunter. O combinado V1 do PR #526 está implementado como protótipo e integrado à busca semicega elegível, mas sua ativação no Runner em lote e a homologação estatística permanecem gates separados. CPF confiável segue pela rota determinística.

O blocking corrente é multi-passe. Para nascimento, a política V2 considera cinco passes: nascimento exato; mês/ano com inicial aplicável; dia/ano com inicial aplicável; transposição válida de dia/mês; e mesmo dia/mês com tolerância configurada de ano. Ausência de uma evidência desabilita apenas o passe dependente dela e não autoriza fabricar dados.

Comparadores fuzzy atuam sobre o universo candidato; não devem ser confundidos com colunas físicas artificiais de similaridade. O plano de blocking, seus diagnósticos e seus parâmetros precisam permanecer versionados.

Execução incompleta, evidência inconsistente, rótulo inconclusivo ou ausência de gate obrigatório não autoriza promoção automática de modelo.

## 7. Calibração, avaliação e promoção de modelos

Parâmetros de linkage possuem ciclo de vida governado e auditável. Um modelo novo deve passar explicitamente pelos estados aplicáveis de geração, rascunho, validação e ativação; um modelo não substitui o ativo por simples existência no banco.

A promoção `RASCUNHO → VALIDADO → ATIVO` deve ser explícita. O schema admite estados adicionais de operação, como geração, inativação e falha, mas apenas um modelo deve exercer a autoridade ativa prevista pelo contrato.

A avaliação independente deve separar amostra de treino e avaliação quando aplicável, rejeitar rótulos inconclusivos em métricas que exijam verdade-terreno e não assumir que UUIDs diferentes representam necessariamente pessoas diferentes.

A conferência independente de implementação é distinta da avaliação estatística representativa. A primeira versão governada, `JORNADA_IMPLEMENTATION_CONFERENCE_STATE_VECTOR_V1`, recebe estados comparativos e inputs de guard já pré-computados e recalcula independentemente LLR, agregação, posterior, ranking e política final; portanto não afirma independência dos comparadores de nome/data nem da derivação do flag de colisão demográfica.

O schema persiste somente evidência agregada da conferência em `auditoria.linkage_conferencia_evidencia`, de forma append-only e sem PII, identificadores de candidatos ou scores par-a-par. Cada registro fica amarrado por SHA-256 ao snapshot decisório corrente do modelo; o assert de promoção recomputa esse fingerprint e rejeita evidência obsoleta se parâmetros, estatísticas ou ruleset forem alterados depois da conferência.

O contrato de tolerância técnica da conferência foi congelado ex ante em `V1_2026-09-26` com diferença LLR de `0,01`, sem constituir medição abrangente do erro numérico ou valor aprovado para produção. O gate de promoção, porém, já integra `VALIDATE` e `ACTIVATE`: ambos leem o mesmo contrato governado e falham fechado enquanto ele não estiver `FROZEN`. Quando congelado/versionado, a promoção exige `auditoria.sp_assert_conferencia_linkage_conforme` para a mesma `modelo_id`, versão do método e versão/valor da tolerância. O fluxo efetivo é `GENERATE_DRAFT → CONFERENCIA → VALIDATE → ACTIVATE`; no estado corrente oficial ele para deliberadamente antes da conferência governada/promoção porque nenhuma tolerância de produção foi aprovada.

A conferência de implementação também não pode declarar a validação estatística representativa: o campo persistido correspondente fica restrito a `NOT_ASSESSED_ISSUE_31`. A validação estatística continua sendo gate separado da issue #31.


## 8. Referências IBGE de nomes

Frequências oficiais do IBGE podem ser usadas como evidência de blocking e calibração quando aplicável, sempre com proveniência e versão explícitas.

A referência oficial de nomes deve possuir snapshot local imutável, representação operacional determinística, manifesto/fingerprint verificável e vínculo ao run/modelo que a consumiu. Replay deve utilizar a referência efetivamente congelada para aquela execução, não a referência corrente por conveniência.

A semântica publicada do IBGE deve ser preservada. Da coluna `nome_completo`, somente o primeiro nome pode ser derivado com semântica **diretamente equivalente** à estatística oficial de primeiro nome; tokens posteriores não podem ser declarados **sobrenomes estruturados** por mera heurística. **A marginal publicada de sobrenomes, independente da posição, é uma vantagem para planejar e avaliar o índice invertido por presença:** ela pode ser usada como referência auxiliar de seletividade para tokens técnicos, sem ser convertida diretamente em frequência observada de último token ou nome completo. Quando atributos de sobrenome forem utilizados como evidência estatística direta, sua origem deve respeitar a semântica da fonte correspondente. Consultar a [decisão complementar canônica](../Solution/docs/Decisao_Arquitetural_Blocking_Complementar_IBGE_20260927.md#3-por-que-o-ibge-melhora-a-construção-do-índice).

A ausência de frequência na referência não equivale a frequência observada igual a zero. Ausência, supressão/cobertura insuficiente e zero observado são estados semanticamente distintos e não podem ser colapsados em um mesmo valor técnico. **Regra da V2 municipal candidata:** quando as marginais municipais inteiras estiverem íntegras, a ausência de um nome individual publicado torna neutro **somente seu componente correspondente** (`LLR=0`), com estado e proveniência por componente para replay. Outros componentes e guardas de conflito continuam válidos; não usar `u=0` nem preencher com UF/Brasil. Se a marginal inteira estiver ausente, incompleta ou incompatível, bloquear a ativação da V2. Esta é decisão **a implementar/validar**, não comportamento operacional já comprovado.

Críticas históricas equivalentes a P8 e P15 não constituem defeitos correntes se afirmarem inexistência dessa distinção ou ausência de fluxo governado de promoção.

## 9. Residência, endereço residencial e referência territorial

A Jornada distingue conceitos que não devem ser usados como sinônimos:

- `ENDERECO_RESIDENCIAL` é o atributo contratual de endereço residencial informado pela origem; a Jornada não o redefine automaticamente como “endereço de residência”;
- referência territorial é informação temporal própria selecionada para territorialização e constitui a superfície canônica da visualização analítica;
- residência, endereço residencial, endereço de correspondência e outras referências mantêm semânticas próprias e não devem ser convertidos uns nos outros por convenção técnica.

A superfície analítica territorial utiliza a Referência Territorial selecionada. Quando regra vigente permitir que `ENDERECO_RESIDENCIAL` participe como evidência candidata de uma referência de natureza `DOMICILIAR`, essa participação não altera a semântica do atributo de origem e a seleção permanece explícita e rastreável. A plataforma não deve escolher outro endereço institucional nem fabricar equivalência semântica apenas por conveniência técnica.

`SEM_ENDERECO_APTO` qualifica a ausência de endereço apto à resolução geográfica naquele registro e não equivale a “sem endereço fixo declarado”. Ausência/`null` significa informação não fornecida ou não disponível. A declaração explícita de ausência de endereço fixo é informação própria e deve receber estado contratual distinto em nova versão de schema; os schemas v1–v4 não devem ser alterados in-place nem reinterpretados retroativamente.

A próxima versão contratual de Referência Territorial deve admitir natureza tipada suficiente para distinguir, no mínimo, referência domiciliar, acolhimento institucional, institucional prisional, serviço de referência de atendimento e logradouro de pernoite, além do estado `SEM_ENDERECO_FIXO_DECLARADO`. Naturezas que revelem condição institucional sensível exigem restrição de projeção compatível; `ENDERECO_CASA_ABRIGO_SIGILOSA` nunca é projetado como referência territorial fina compartilhada.

Endereço e Referência Territorial permanecem inelegíveis no modelo de resolução de identidade corrente. Concordância de endereço institucional compartilhado não constitui evidência positiva; eventual uso futuro requer ruleset/modelo versionado com limite de bloco e ajuste explícito de frequência. `ENDERECO_CASA_ABRIGO_SIGILOSA` permanece fail-closed para resolução de identidade.

## 10. Contratos HTTP e aceite OpenAPI

OpenAPI é contrato funcional da superfície HTTP e não mera documentação textual.

O aceite deve incluir conformidade de caixa-preta entre contrato publicado e comportamento runtime: métodos/rotas, status permitidos e formatos de resposta relevantes devem ser exercitados contra a aplicação. Gates textuais ou snapshots congelados continuam úteis como regressão da implementação própria, mas não substituem o teste funcional de conformidade.

Mudanças incompatíveis de contrato devem falhar fechado nos gates previstos até que exista decisão de versionamento explícita.

## 11. Autorização, identidade corporativa e readiness

Ambientes HML e Produção permanecem `deny-by-default` enquanto identidade corporativa, secret store e autorização operacional reais não estiverem integrados.

Credenciais sintéticas são exclusivas de Development. `/health/live` representa liveness do processo; readiness deve refletir dependências necessárias à operação, inclusive integração de identidade corporativa e versão/objetos esperados do schema.

A falta de integração institucional não deve ser mascarada por configuração permissiva, fallback para chave de desenvolvimento ou readiness artificialmente verde.

## 12. Finalidade de acesso

A decisão sobre finalidade, necessidade e base legal do compartilhamento é **gate institucional**, não escolha da engenharia. O **Núcleo Gestor do Programa Reencontro**, via coordenação SGM/SEPE, é o encaminhamento institucional da Jornada, com suporte do **Núcleo Técnico** (Decreto nº 62.149/2023, arts. 7º–10). Foi anunciada portaria que atribuirá competência ao Núcleo Gestor **sobre o Projeto Jornada**: até a publicação, a competência adicional é **prevista, não vigente**. Ela não substitui as responsabilidades e autorizações dos gestores de dados das Secretarias. Observar também o Decreto nº 60.663/2021 e a Resolução SGM/CCGD nº 2/2022; decisão de finalidade/base legal permanece pendente.

O contrato corrente autoriza por credencial autenticada, scopes e recurso aplicável. Não existe `X-Jornada-Finalidade` livre, catálogo escolhido pelo consumidor ou allowlist de finalidade enviada arbitrariamente em cada requisição.

Se a **instância institucional competente, após confirmação com SGM/SEPE**, exigir finalidade adicional, a solução deve ser incorporada por decisão formal e preferencialmente vinculada à credencial/contrato de projeção autorizado e à auditoria, evitando uma string livre declarada pelo consumidor sem governança.

## 13. Escopo da Fase 1

A Especificação deve refletir o escopo efetivamente implementado e homologável da Fase 1, sem generalizar capacidades não entregues.

Benefícios e serviços são modelados por fatos e atributos extensíveis, evitando alteração estrutural do banco para cada novo programa com semântica equivalente. Quando houver limitações de domínio — inclusive limitações monetárias já registradas nos requisitos correntes — elas devem permanecer explícitas em vez de serem convertidas em promessa genérica de plataforma.

## 14. Modelo físico e rastreabilidade

O modelo físico corrente deriva do **instalador executável canônico** `Solution/database/Jornada_Fase1_v3.70.sql` (wrapper SQLCMD gerado de `database/migrations/manifest.txt`). Esse wrapper inclui `Solution/database/Jornada_Fase1.sql`, que é a base DDL editável, seguida da identidade progressiva e das migrações manifestadas: executar o arquivo base isoladamente **não equivale** à instalação/atualização completa. O manifesto é a autoridade para ordem e fechamento de `Jornada.SolutionSchema` (atualmente 3.70; migrações 3.71 permanecem aditivas até o rebind correspondente). O modelo e os diagramas devem permanecer sincronizados por processo reprodutível. Contagens históricas de tabelas pertencem aos seus snapshots e não podem ser usadas para invalidar o inventário corrente sem considerar a versão correspondente.

Mudanças materiais desta candidata devem ser rastreáveis, conforme aplicável, à família de Requisitos v1.1, ADRs, DDL/migrações, contratos OpenAPI/JSON, testes e documentação operacional.

## 15. Nulabilidade de nome da mãe e evidência de identidade

O contrato cadastral `Pessoa v3` admite `nomeMae` ausente. A nulabilidade é preservada no contrato interno, persistência, leitura, projeções e candidatos de linkage; a plataforma não deve preencher sinteticamente esse atributo nem descartar a observação por sua ausência.

A ausência, indisponibilidade ou baixa qualidade do nome da mãe reduz ou neutraliza apenas a evidência correspondente na resolução de identidade, conforme política versionada. Ela não transforma por si só uma observação válida em registro inválido e não autoriza inferir o valor ausente.

Essa regra técnica não decide como cada sistema de origem deve governar ou qualificar seu próprio cadastro. Eventual obrigação administrativa de saneamento na origem é matéria institucional distinta do contrato de ingestão da Jornada.

## 16. Pendências externas que não podem ser resolvidas por texto normativo inventado

Permanecem explicitamente externas ao fechamento técnico desta candidata:

1. **Volumetria HML representativa:** ainda é necessária evidência legítima de capacidade e comportamento sob blocking multi-passe, concorrência e regiões/trechos serializados relevantes. Testes locais ou amostras pequenas não autorizam declarar capacidade de produção.
2. **Finalidade/base legal (encaminhamento: Núcleo Gestor do Programa Reencontro, coordenação SGM/SEPE; chave técnica histórica `GTPR_PURPOSE_LEGAL_BASIS_DECISION`):** portaria de competência específica sobre a Jornada anunciada, **ainda não publicada**; deliberação institucional e autorizações cabíveis dos gestores de dados continuam pendentes. Não suprir o gate com cabeçalho livre ou mera previsão do ato.
3. **Validação estatística representativa do linkage:** métricas de corpus sintético, smoke tests e validações locais protegem a engenharia, mas não substituem avaliação representativa necessária para concluir desempenho estatístico no universo operacional.

A homologação Fabric deixa de integrar esta lista porque SQL Database in Microsoft Fabric não é alvo operacional de Produção da candidata v5.00. A validação operacional deve ocorrer sobre o ambiente Microsoft SQL Server efetivamente previsto para HML/Produção.

## 17. Critérios para publicação formal

Esta candidata somente deve ser promovida a Especificação Técnica publicada quando, no mínimo:

- a revisão confirmar aderência entre texto, Requisitos v1.1, DDL, modelo físico, OpenAPI, ADRs e comportamento testado;
- não houver diagnóstico histórico superado descrito como defeito corrente;
- nenhuma decisão institucional pendente tiver sido artificialmente transformada em regra técnica;
- a identificação de versão formal for definida no ato de publicação;
- os derivados oficiais necessários forem gerados a partir da fonte aprovada;
- a v3.62 permanecer preservada como baseline histórica e a nova publicação registrar explicitamente sua linhagem.

## 18. Artefatos de evidência principais

A revisão desta candidata deve considerar, entre outros, os seguintes artefatos correntes:

- `Documentos/Requisitos/00_Indice_Mestre_Requisitos_Jornada_v1.1.md` e família v1.1;
- `Documentos/Anexo_Modelo_Fisico_Jornada_v1.40.md`;
- `Solution/database/Jornada_Fase1_v3.70.sql` (instalador SQLCMD canônico gerado do manifesto), incluindo `Jornada_Fase1.sql` e as migrações aplicáveis;
- `Solution/docs/Arquitetura_Identidade_Linkage.md`;
- `Solution/docs/Identidade_Progressiva_*.md`;
- `Solution/docs/Aceite_OpenAPI_BlackBox.md` e contratos em `Solution/openapi/`;
- `Solution/docs/Governanca_Tecnica_Readiness.md`;
- `Solution/docs/Governanca_Finalidade_Acesso.md`;
- `Solution/docs/Territorializacao_Fase1.md`;
- `Documentos/ADR/ADR-001-frequencias-nomes-sobrenomes-enriquecimento.md`;
- documentação e testes de avaliação independente, blocking dinâmico e proveniência de runs/modelos.

---

Esta candidata é deliberadamente conservadora: consolida o que o sistema já prova e mantém como pendência aquilo que depende de ambiente, governança ou decisão institucional externa.

## Anexo informativo — Evidência de engenharia DT-10 (09/10/2026)

A PR [#858](https://github.com/lucianox777/Jornada/pull/858) introduziu a primeira extração incremental do gate `dt10-evidence` para um workflow reutilizável de GitHub Actions. Foi integrada em `master` por squash merge (commit `97efa6e3261d84d14c8d9553e7f83f76eaed7e5d`) após a execução [CI #9796](https://github.com/lucianox777/Jornada/actions/runs/37970495157) concluir com sucesso os dez gates requeridos, inclusive o job aninhado `dt10-evidence / dt10-evidence`, e publicar o artefato `dt10-evidence` (ID `11635467318`). Detalhes e limites de comprovação: `Solution/docs/DT10_CI_Extracao_Reutilizavel.md`.

**Natureza deste anexo:** registro informativo de engenharia e rastreabilidade, **não** nova regra normativa, mudança de contrato, aprovação institucional ou publicação da especificação v5.00. Permanecem intactas a hierarquia normativa, as pendências externas e a condição de candidata deste documento. A extração não representa separação total da CI nem comprova implantação em HML/PROD.

### Nota de consolidação da candidata (12/10/2026): bootstrap FS e contrato de campos

O Calibrador usa a massa sintética canônica de **30.000 pessoas (IBGE/seed 42)** para a **calibração inicial sob hipóteses**, sem esperar amostra municipal real. A massa é **apta a iniciar** o processo, mas o suporte independente das **81 células nominais conjuntas V9**, a incerteza por estrato e a eficácia municipal não estão certificados apenas pelo N escolhido. [Parecer de suficiência, exemplos quantitativos e evidência ainda pendente](../Solution/docs/Parecer_Suficiencia_Bootstrap_30mil_V9_20261012.md).

No ingresso de novas Pessoas, **não se exige universalmente CPF, nome completo, nome da mãe e data de nascimento todos ao mesmo tempo**; o schema versionado **de cada fonte** define suas obrigações específicas. O linkage avalia as evidências disponíveis, executa passes elegíveis ou se abstém, sem fabricar valores. O teste **externo** Splink é **opcional/diagnóstico** desde 29/09, sem revogar a conferência matemática independente, TEST isolado, regras DT-15 e validação real #31. Essa orientação atualiza qualquer referência anterior desta candidata à V8 como único algoritmo novo; o documento continua **não publicado**.

## Emenda técnica candidata — 28/10/2026: DT-10 V9, ausência de candidato e autorização

A PR [#1199](https://github.com/lucianox777/Jornada/pull/1199) implementa em branch, **ainda não integrada**, uma extensão **desativada por padrão** da publicação progressiva DT-10. O candidato inferior Gold `0,05` é parâmetro de **bootstrap versionado**, não regra universal hardcoded. Publicação na faixa inferior exige evidência de `Rank/Resolve`, posterior persistido abaixo do limiar, snapshot/fit, autorização específica de política vinculada a digest imutável e decisão DT-15; nem o novo motivo nem o TEST histórico autorizam ativação.

**Invariante adicional contra omissão de candidato:** na publicação `NOVA_IDENTIDADE` por motivo `SEM_CANDIDATO_%`, a evidência da observação líder não pode conter `melhor_candidato_uuid`, `segundo_candidato_uuid` ou UUID resolvido. Em caso de contradição, abortar antes de criar identidade ou evento. O guard `THROW 51835` e a regressão LocalDB de motivo forjado foram adicionados à PR #1199; **o teste físico e a revisão do HEAD resultante ainda são pendentes neste registro**. Ausência de UUIDs **não prova** por si só a completude dos passes: o produtor deve fornecer prova verificável da busca completa, sob mesmo fit e versão.

**Gates de implementação e operação são distintos:** (1) regressões de ausência forjada e ausência legítima/REPLAY no SQL descartável; (2) teste positivo autorizado por digest DT-15 e negativos de adulteração; (3) revisão de integração do Calibrador C# único e snapshot `ref` (#1089); (4) TEST novo pré-registrado e lacrado; (5) autorização institucional DT-15 e publicação v5.00. Nenhuma etapa permite tocar a V8 ativa ou Gold/ref operacionais. Esta especificação continua **candidata, não normativa/publicada**.


### Emenda de precisão do motivo DT-10 — 28/10/2026 (PR #1199, não integrada)

O prefixo `SEM_CANDIDATO_` deve ser interpretado **literalmente** em todas as guardas da procedure canônica: `LIKE N'SEM[_]CANDIDATO[_]%'`. Usar `LIKE N'SEM_CANDIDATO_%'` interpreta `_` como curinga e poderia admitir motivos quase iguais sem aplicar a proteção de evidência física. A regressão LocalDB deve rejeitar as duas variantes de prefixo com `THROW 51810`, sem ledger, promoção de UUID ou sucesso em replay. Essa correção é distinta da prova de busca completa e da autorização positiva DT-15, ambas ainda pendentes; o estado da especificação permanece **candidata**.

## Adendo de rastreabilidade — 28/10/2026, correção de preflight e vínculo estrutural

A assinatura canônica de ausência de candidato é `SEM[_]CANDIDATO[_]%`, com `_` literal; o patch de ensaio TRAIN em LocalDB deve reconhecê-la exatamente e rejeitar variantes desconhecidas, sem bypass operacional. Os três schemas SQL Server do [run 40659908716](https://github.com/lucianox777/Jornada/actions/runs/40659908716) tiveram fingerprint idêntico `8fe1db4da72aa420f3741c625270e5a6cd9cee2217ec9f60effbee8466a08a21`, agora declarado em `CANDIDATE_INFO.json`. Falhas do HEAD `b79e167` em schema binding e patch de preflight foram corrigidas em branch de preparação, mas **aceite depende de novo CI no HEAD da PR**. A implementação positiva DT-15, prova de completude da busca e loader REF #1089 seguem pendentes; não liberar merge nem ativação.

### Anexo informativo — guarda literal de ausência de candidato DT-10 (29/10/2026)

A correção da PR [#1210](https://github.com/lucianox777/Jornada/pull/1210) substitui o padrão SQL com underscores curingas por `SEM[_]CANDIDATO[_]%` no Runner e nas procedures escalar/lote. O código SQL `51810` rejeita motivo bruto incompatível; `51835` impede a promoção de nova identidade quando a ausência alegada contradiz melhor ou segundo candidato persistido. A publicação em lote deve rejeitar a mistura antes de qualquer evento. Isso **não** demonstra completude do blocking nem aprova a política V9.

O teste físico isolado e o replay idempotente são gates ainda pendentes no HEAD final da #1210. A migration aditiva da #1210 precede logicamente a migration governada da #1199; esta deve preservar autorização DT-15 e permanecer desligada por padrão. Este anexo não publica a especificação candidata, não altera o contrato institucional e não autoriza HML/PROD. A matriz e o runbook operacionais estão em `Solution/docs/DT17_Matriz_Regressao.md` e `Solution/docs/Runbook_Operacao.md`.


## Checkpoint DT-10 de integração — 30/10/2026 (PR #1199, sem ativação)

**Ordem e rollback.** A migration `20261029_Linkage_NoCandidate_Literal_Guards.sql` (#1210) precede `20261026_DT10_V9_Lower_Governed_Off.sql` (#1199) no manifesto e no instalador. A procedure de lote governada deve preservar o prefixo literal `SEM[_]CANDIDATO[_]%` e o erro 51835. O rollback controlado restaura a procedure **endurecida após a #1210**, nunca a definição histórica anterior. Qualquer formulação antiga de “procedure anterior” refere-se à versão endurecida imediatamente anterior à redefinição governada.

**Decisão multiobservação.** Para a mesma origem no mesmo run, a líder não pode publicar `SEM_CANDIDATO_*` se qualquer observação irmã materializada tiver `melhor_candidato_uuid`, `segundo_candidato_uuid` ou `pessoa_uuid_resolvido`. A guarda SQL percorre `#dt10_rows` por `pessoa_origem_id` e deve abortar o lote antes de qualquer evento, inclusive em lote misto; retry não pode produzir ledger. Isso não prova que o produtor executou todos os passes físicos de blocking.

**Evidência no SHA auditado `28125456ab349a865a52dc66f6d1e15234dbfa21`.** [Preflight LocalDB #41098709724](https://github.com/lucianox777/Jornada/actions/runs/41098709724): 1 teste NUnit PASS, 0 FAIL, 0 SKIP, TRX validado; cobre recusas OFF, candidato forjado na líder e em observação irmã, atomicidade mista e replay legado. [CI #41098709798](https://github.com/lucianox777/Jornada/actions/runs/41098709798), [schema #41098709771](https://github.com/lucianox777/Jornada/actions/runs/41098709771), [instalador #41098709760](https://github.com/lucianox777/Jornada/actions/runs/41098709760) e [validação independente #41098709936](https://github.com/lucianox777/Jornada/actions/runs/41098709936) concluíram SUCCESS. O candidato declara fingerprint estrutural `8b9adae24654e94bc668385ca9aa5c6c906744c0d8d88bd5b457f7ae9caa1f68` e SHA de manifest `c1d7d37f505563baea5d71d310e996945f5ffbf59d34fa6e24defbed3252e4b8`. [Holdout #41098709711](https://github.com/lucianox777/Jornada/actions/runs/41098709711): workflow SUCCESS, corridas físicas e agregador **SKIPPED**; não prova TEST selado. [Probe #41098709730](https://github.com/lucianox777/Jornada/actions/runs/41098709730): SUCCESS, job TRAIN 30k **SKIPPED**; não é novo ensaio de calibração.

**Bloqueios para merge.** Falta prova SQL **positiva** de autorização DT-15 ACTIVATE/digest legítimos (LOWER/intermediário/SEM_CANDIDATO/replay), negativos de adulteração individual de digest/fit/snapshot/limiares, atestado verificável de completude da busca física, contrato `upper` produzido pelo calibrador V9 e `lower` otimizado condicionado ao `upper`, revisão REF/loader #1089, VALIDATION/TEST selados e revisão humana. A PR segue DRAFT, política default OFF, sem aprovação, merge ou ativação. Revalidar todos os checks no SHA final após reconciliação com master. Os resultados históricos acima não certificam commits posteriores.

A especificação v5.00 permanece candidata: não transformar sucesso de build em decisão de ativação institucional.
