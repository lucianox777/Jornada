# Mandato do PO — higiene, origem e desenho de grupo coeso

**DECIDIDO pelo PO em13/12/2026.** Transcrição do mandato recebido; distingue autorização de implementação e validação. Base586ac6586/#2090. Início imutável21:11:06BRT, fim14/12 00:11:06BRT. [Execução e reconciliação](Reconciliacao_1946_AA01_CRA1_20261213.md), [estudo proposto](Estudo_Grupo_Coeso_20261213.md). Nenhuma criação experimental autorizada.

MANDATO DO PO — HIGIENE, CONTRATO DE ORIGEM E DESENHO DO ESTUDO DE GRUPO COESO
Data: 13/12/2026. Base: master protegida 586ac6586611da9009aaadce0173576798a5da22 (#2090).

1. DIRETRIZES GERAIS

Priorizar o mais simples primeiro; não abrir frentes novas.

Limites:
- Janela local de 3h, com início imutável registrado na #1851.
- Previsão B ≤4h-runner; teto agregado de 6h em B, incluindo CI, regressões, pós-merge, Diagnostics e encerramento.
- Antes de cada despacho, contabilizar o custo incorrido, os jobs simultâneos e o custo previsto do restante.
- A/P5 = 0. Preservar P5 3.681s (1h01min21s) e global A 57.488s (15h58min08s).

Preservar:
- TEST lacrado.
- #38 congelado, sem acesso ao pacote privado.
- Suspensão do inferior 0,05 e das escalas 70k/100k.
- Política de identidade vigente.
- JornadaLocal, NAS e IBGE.
- Segurança, permissões e guardas.

Sem nova campanha científica, realocação, ativação, HML ou PROD. Sem nomes pessoais ou material privado. Cumprir GOV-DOC-01. Checkpoints na #1851: início, eventos materiais e encerramento.

Executar na ordem abaixo. Se faltar tempo ou orçamento, cortar de baixo para cima. Diante de impedimento real, preservar o trabalho e seguir com as atividades independentes.

2. OBSERVADORES AGENDADOS

O PO desabilitou manualmente, pela interface do Actions, os workflows v9-100k-watch.yml e jornada-continuity-watchdog.yml. Não reativá-los.

Registrar no Registro Consolidado de Pendências o fato e as razões:
- 100k está suspenso;
- o continuity watchdog consultava apenas as PRs #1215 e #1199, já integradas.

Preservar integralmente o ci-watchdog.yml, sem alterar permissões, retry, gates ou proteções da master.

3. codigoPessoaOrigem OBRIGATÓRIO (decisão do PO)

O sistema está somente em DEV, sem HML/PROD nem entregas reais admitidas. Portanto, sem caminho de compatibilidade nem testes de retrocompatibilidade.

- Registrar emenda explícita e datada à DC-ID-01 (GOV-DOC-01): o campo passa a ser obrigatório. As demais disposições da DC-ID-01 e da DC-ID-02 permanecem.
- Preservar exatamente a chave (base_pessoa_origem_id, codigo_pessoa_origem) e os UUIDs existentes.
- Contratos de Pessoa dos quatro gestores (SEHAB, SMADS, SMDET, SMS), hoje com o campo opcional na v7: passar a obrigatório, pela forma mais simples coerente com o catálogo de versões.
- Atualizar o OpenAPI, a Solução de Apoio e seu gerador, os geradores sintéticos e as fixtures, para que o CI e as regressões existentes continuem verdes.
- Processor: rejeitar ausência, nulo, vazio ou só espaços; manter CODIGO_PESSOA_ORIGEM_DUPLICADO; sem efeito parcial em entrega inválida, inclusive com vários lotes. Preservar autenticação e autorização.
- O código deve ser persistente e fornecido pela origem. Nunca usar CPF, UUID Jornada, número de linha, identificador transitório ou valor artificial como substituto. O código identifica versões da mesma origem; não prova que origens diferentes sejam a mesma pessoa.
- Testes positivos e negativos apenas do comportamento novo.
- Não alterar linkage, scorer, modelo, agrupador, limiares ou política.
- Não tocar em corpora científicos congelados, digests, recibos, JornadaLocal, NAS ou IBGE. Se algum artefato congelado depender da versão opcional, registrar o impedimento sem criar compatibilidade.
- PR própria, independente da documental, com os gates normais.
- Pendência ao PO antes de qualquer HML/PROD futuro: confirmar que cada gestor possui código persistente da pessoa no sistema de origem. Não bloqueia DEV.

4. RECONCILIAÇÃO DA PR #1946 (AA01/CRA1) — limite de 45min

Cotejar cada seção com os documentos e evidências integrados. Identificar:
- requisitos atendidos;
- conteúdo ainda útil;
- evidências exclusivas;
- propostas superadas;
- pendências institucionais.

Absorver nos documentos canônicos o que faltar. Fechar sem merge redundante, só com absorção ou supersessão demonstrada. Se não couber no limite, registrar o que falta e seguir. Não repetir os ensaios AA01/CRA1 já aprovados.

5. DESENHO DO ESTUDO DE CRIAÇÃO POR GRUPO COESO — limite de 60min, somente documental

Sem código experimental, SQL, painel, benchmark, despacho ou acesso ao #38. Usar apenas evidências, recibos, relatórios e decisões existentes. Preservar r1, b1 e a decisão de 29/11 na política vigente.

5.1 Recuperação do S4b

Execuções 45624044593 (contraste original 1k) e 45628489423 (matriz ampliada), e relatórios de 25/11.

Definir os braços:
- (i) referência, com pendentes INDEFINIDA;
- (ii) uma identidade por grupo;
- (iii) uma identidade por registro.

Separar os ganhos:
- 1.028 pares recuperados diretamente pelo agrupamento;
- +664 pela continuidade da origem;
- 1.692 cumulativos.
Não somar 1.028 e 1.692.

Fatos a registrar:
- 0,9999 é o mínimo posterior interno observado naquela amostra, não um limiar aprovado.
- A continuidade DT-10 foi simulada em memória, não publicada fisicamente.

Explicar:
- a diferença entre FULL único e duas ondas;
- por que (iii) recuperou zero e gerou 456 desdobramentos;
- o efeito de acrescentar continuidade da origem;
- a dependência dessa continuidade em relação ao codigoPessoaOrigem;
- os limites de transferência para o runtime incremental atual.

Reconciliar o histórico do 10k: timeout do censo pós-FULL, falhas diagnósticas e desafio cancelado sem medição. Não atribuir aprovação ou reprovação a alternativa não avaliada.

5.2 Regra candidata

Exceção futura à 29/11 e ao r1, apenas para grupos que atendam simultaneamente:
- coesão complete-link em todas as direções internas exigidas;
- pelo menos duas origens persistentes distintas e vigentes (versões e retransmissões não contam como evidências independentes);
- nenhum membro RESOLVIDO;
- sem conflito;
- sem CPF nem vínculo protegido;
- candidatos Gold efetivamente rejeitados, distinguindo rejeição pontuada, ausência comprovada e insuficiência de evidência;
- evidência b1 suficiente;
- uma identidade por grupo, com líder determinístico e tamanho máximo.
O singleton continua na política vigente.

Tratar separadamente:
- coesão interna;
- risco de duplicar identidade da Gold;
- autoridade fundadora;
- pureza;
- amplificação posterior;
- efeitos em ledger, vigência, índice, Serving e propagação.

Abstenção, blocking insuficiente, evidência incompleta ou margem insuficiente não autorizam criação.

Reservar ao PO, sem decidir:
- limiar de coesão;
- tamanho máximo;
- papel da margem;
- completude da busca Gold;
- interação com b1;
- autoridade fundadora;
- precedências e guardas SQL;
- grupos sem candidato Gold;
- critérios de segurança e continuidade.

5.3 Pré-registro experimental (sem autorizar execução)

Desenho:
- braço (i), política vigente, contra braço (ii), grupo coeso;
- regime INCREMENTAL por cortes;
- estados independentes, com a mesma população, ordem, entradas, configuração e gabarito externo;
- prova de 1k primeiro; escala maior só se justificada e autorizada.

Separar o benefício do agrupamento do benefício da continuidade da origem.

Métricas:
- INDEFINIDA por unidade e motivo;
- recall por fonte e por pares;
- FDR por fonte e por pares;
- fusões falsas, bases divididas e destinos misturados;
- criações indevidas e duplicações imediatas ou retrospectivas;
- pureza;
- reavaliações;
- tempo por corte e por fase;
- integridade, publicação, vigência e propagação.

Regras de método:
- Critérios de continuidade e encerramento fixados antes de executar.
- Não escolher casos, seeds, limiares ou grupos pelo resultado.
- Redução de pendências não é melhoria de qualidade.
- Ausência de erro observado não é certificação.

Custos: estimar separando trabalho local, B, eventual A/P5, gates, custódia e encerramento. A classificação orçamentária segue a finalidade; não transferir ciência para B.

Incluir isolamento, desabilitação por padrão, reversão e preservação das guardas.

5.4 Entrega

Documento único com:
- evidências históricas;
- comparação das alternativas;
- riscos e limites;
- desenho proposto;
- custos;
- decisões reservadas ao PO.

Lacunas devem ser registradas, sem reconstruir estados descartados nem executar nada. Nenhuma variante de criação pode ser implementada, integrada, medida ou ativada sem nova autorização específica do PO.

6. FECHAMENTO

Checkpoint consolidado na #1851 com:
1. Atividades concluídas.
2. Registro da desabilitação manual feita pelo PO.
3. Situação do contrato de Pessoa e da emenda à DC-ID-01.
4. PRs integradas e gates pós-merge.
5. Testes e evidências.
6. Resultado da #1946.
7. Documento do estudo de grupo coeso.
8. Contagem paginada de issues e PRs abertas.
9. Contabilidade A/B/C/P5, distinguindo inventário conhecido de histórico parcial.
10. Lote único de decisões ao PO.
11. Confirmação das restrições de segurança, custódia e orçamento.

Atualizar os documentos temáticos, o Índice de Decisões Vigentes e o Registro Consolidado de Pendências.

Regras finais:
- Implementação só conta como concluída após integração protegida e validação aplicável.
- Não ultrapassar os limites para concluir a qualquer custo.
- Nenhum processo iniciado por este mandato pode ficar rodando. O ci-watchdog permanece ativo.