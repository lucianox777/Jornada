# Estoque INDEFINIDA — mandato experimental da issue2097

**ID:** GOV-ESTOQUE-INDEFINIDA-2097-20261214. **Autoridade/data:** PO,14/12/2026, conforme [fonte normativa única: corpo e comentários da#2097](https://github.com/lucianox777/Jornada/issues/2097). **Base:** c04e819861fe205563969e42445d39975d89d383. **Estado deste primeiro registro:** DECIDIDO, ainda NÃO IMPLEMENTADO/NÃO MEDIDO/NÃO ATIVADO. Registro preparado em15/12UTC,14/12BRT. [Proveniência e hashes da fonte](Fonte_Estoque_2097_20261214.txt). [GOV-DOC-01](Politica_Registro_Decisoes_Discussoes.md).

## Precedência e limites desta frente

D1 emenda a precedência inferior de29/11; D2 emenda a tradução r1 de23/11; D3 aplica a decisão18/11 ao braço novo e exclui nele a correção técnica TF4 de19/11. D4 emenda a completude das etapas2066/2067 de10/12. D5 levanta, **somente nesta frente**, a suspensão13/12 do piso0,05 e da mudança de completude. Não reescrever resultados, bytes do#38 original ou registros históricos para aparentar essa política anterior.

D1: isolado, melhorGold p<0,05 e nenhum vizinhoSilver com p≥0,05, blocking completo, evidência completa para criação e sem CPF/protegido. D2: uma identidade por grupo coeso já formado pelo agrupador#38, sem membroRESOLVIDO paraGold/conflito/CPF/protegido, evidênciaGold completa de todos os membros e líder determinístico; **sem herançaGold**. Agrupamento0,99 e cap são os congelados do snapshot, não novos parâmetros; confirmar cap em recibo oficial antes do uso, sem presumir16. Vínculo0,95 e margem0,5log-odds inalterados. D3 deve usar explicitamente o resolvedor20/11911337 em novo snapshot derivado, novo digest e custódia oficial; parar e levar aoPO se exigir recalibração. D4 mantém b1 para ligação e usa completude apenas para criação. Não variar parâmetros nem investigar0,54.

D6 exige **chave desligada por padrão, PR sem merge**, não integração/ativação automática. BraçoA preserva#38/política atuais; braçoB usaD1–D4 e snapshot de imputação derivado. Ciência só apósD7 e os gates pertinentes; mesmos corpus/ordem do20k de referência49118902397,16cortes e mesmoSHA de runtime nos dois braços. Reutilizar instrumentos, custódia e concessão existentes; não reativarS4b. Uma execução válida; repetição exclusivamente por falha técnica diagnosticada/corrigida, nunca para obter resultado melhor, até6h porjob.

A autorização atual **não tem teto A ou B nesta frente**, conformeD6; isso não apaga consumo histórico nem autoriza outras frentes/escalas. A contabilização efetiva permanece separada: ponto inicial conhecido parcialA115312s/B159335s/total274647s, adicionais desta frenteA0/B0 antes do primeiro push. Estimativa§5 de1h30 dejob não é duração garantida nem débito. Registrar custos, preparação, gates e encerramento; não aplicar como bloqueio os limites específicos de mandatos anteriores que D6 supera nesta frente. Modelooriginal, TEST lacrado, JornadaLocal/NAS/IBGE/corpora e desabilitaçõesS4b/100k/continuity preservados; semHML/PROD/ativação.

## Sequência e condições de parada

1. Versionar esta decisão, índice/quadro e checkpoint na#1851.
2. DiagnósticoD7: explicar incidências de candidatos sem registros comparados, distinguir causas e abstençãoTF, reutilizando evidências e procedência do caminho; **se for defeito do censo, reportar aoPO antes de corrigir**.
3. Somente após esse diagnóstico, implementarD1–D4 atrás da chave na própriaPR, semmerge; nova migração para exceção de publicação, sem editar migração histórica; testes positivos/negativos e preservação do braçoA.
4. Preparar e executar confronto pareado20k conforme§5 e todos os controles oficiais. Confirmar no recibo de custódia os parâmetros do agrupador e a derivaçãoD3, sem cópia local do#38.
5. Relatar na#2097 e#1851 e parar para avaliação doPO. Os critérios são os de segurança existentes de§5: FDR porpares≤1%(régua28/11), zero erro decontrato e nenhuma guarda de resolução disparada; não criar critério a partir da simulação. Demais métricas são apresentadas integralmente, inclusive desfavoráveis, sem decidir automaticamente benefício/adoção.

As paradas são as determinadas na#2097: recalibração emD3, defeito de censo emD7 e critérios de segurança§5. Não fechar itens de§6 antes do resultado do experimento: ao final,1926/1931/424 ePR1429(semmerge) recebem a conclusão de fechamento;1851/1488/494/861/1584 recebem os resultados e permanecem abertas. Não antecipar encerramentos por mero preparo ou diagnóstico bloqueante.

## Fonte normativa capturada

O corpo abaixo é transcrição da#2097 no corte `updated_at=2026-12-15T00:44:03Z`, hashb41420db2f3ba4a492f69f5e86fd86d721047de42552d570e7efda2ce1633ace. Os dois comentários7718150147 e7718150435 são código do simuladorv2 e tabela de59simulações: capturados por hash, não executados nesta retomada e não usados como régua de aceite. O simulador aproxima o mecanismo e não mede o#38. Alteração superveniente da fonte deve ser conciliada antes de qualquer despacho.

---

## Origem e autoridade

**DECIDIDO pelo PO em 14/12/2026**, em sessão de supervisão. Registrar conforme GOV-DOC-01 (documento de decisão, Índice de Decisões Vigentes, Registro Consolidado e #1851). Base de referência: master `c04e819861fe205563969e42445d39975d89d383`.

Esta issue reúne **decisões, especificação, evidências de simulação, código do simulador e o plano do experimento**, para que a implementação exija o mínimo de descoberta. O código e a tabela completa de resultados estão nos comentários abaixo.

## 1. Problema

O estoque de origens INDEFINIDA cresce com a escala e é o principal problema de qualidade do E2E DEV.

| Pessoas-base (piloto P5, 07/12) | 10 mil | 20 mil | 30 mil | 40 mil |
| --- | --- | --- | --- | --- |
| Origens INDEFINIDA | 9,1% | 18,1% | 23,5% | 27,6% |

- 99,2% das INDEFINIDA do corte B16 (6.972 de 7.030 origens) têm o sinal `CANDIDATO_SEM_ASSOCIACAO` da regra de 29/11 ([diagnóstico de 13/12](https://github.com/lucianox777/Jornada/blob/c04e819861fe205563969e42445d39975d89d383/Solution/docs/Diagnostico_Documental_Indefinidas_20261213.md)).
- Situação da contraparte verdadeira: 70,8% pendente na Silver; 27,7% sem outra origem no corpus; 1,5% já publicada na Gold.
- Na referência de 13/12, 61.877 avaliações tinham o melhor candidato abaixo de 0,05 e só 3.560 estavam na faixa do meio: **94,6% dos parecidos que travam o estoque estão claramente longe**.
- Mecanismo: a outra origem da pessoa quase sempre chega num corte posterior. O primeiro registro encontra um parecido qualquer na Gold, é rejeitado e não pode criar identidade (29/11). O segundo também não acha a pessoa na Gold; os dois travam e são reavaliados a cada corte, o que também encarece a escala.

## 2. Decisões do PO (14/12/2026)

**D1 — Emenda à decisão de 29/11**, seção "Precedência do ramo inferior" (documento na lista de referências abaixo). Um registro **isolado** com candidato Gold rejeitado passa a criar nova identidade quando, cumulativamente:
- o melhor candidato na Gold tem posterior **abaixo de 0,05**;
- nenhum vizinho na Silver (aresta do grafo do run) tem posterior igual ou acima de 0,05;
- a busca de blocking está completa (sem perda de passe elegível);
- a evidência dos candidatos está completa para criação (D4);
- não há CPF nem vínculo protegido envolvido.

Na faixa entre 0,05 e 0,95 o registro continua INDEFINIDA. A ligação continua exigindo 0,95 e margem de 0,5 em log-odds.

**D2 — Emenda à decisão r1 de 23/11** (documento na lista de referências abaixo). Um **grupo coeso** da Silver cria **uma única identidade** quando:
- o grupo é o que o **agrupamento Silver do #38 já forma hoje**: complete-link, todos os pares internos com posterior igual ou acima de **0,99**. Esse 0,99 é o posterior mínimo de agrupamento congelado no vencedor (`MinimumPairPosterior` do snapshot). **Não é parâmetro novo nem objeto do experimento**; D2 só muda o destino do grupo (criar uma identidade em vez de ficar pendente);
- nenhum membro foi RESOLVIDO para a Gold e não há conflito;
- não há CPF nem vínculo protegido;
- a evidência dos candidatos Gold de todos os membros está completa para criação (D4);
- o grupo tem líder determinístico; o tamanho máximo é o do agrupamento do #38 (`MaximumObservationsPerIdentity` do snapshot; padrão do código 16; confirmar o valor no recibo de custódia). Não criar cap novo.

A herança de vínculo Gold entre membros continua proibida.

**Valores mantidos (decisão do PO, 14/12):** vínculo 0,95, margem 0,5, agrupamento 0,99 e tamanho máximo do snapshot do #38 continuam como estão. Registro: o 0,99 e o cap vêm do padrão experimental do agrupador (documento de 18/10), não de calibração; na amostra real de 1k (25/11), os 457 grupos tinham o elo mais fraco igual ou acima de 0,9999, e na simulação 0,95, 0,99 e 0,999 dão o mesmo resultado.

**D3 — Aplicar ao #38 a decisão de 18/11 sobre nomes fora da tabela do IBGE** (documento na lista de referências abaixo): frequência imputada **20 / 11.911.337** (`V9UnpublishedNominalFrequency`). A correção técnica de 19/11 ([Decisao_GOV_V9_TF4_Termo_Nao_Publicado_20261119.md](https://github.com/lucianox777/Jornada/blob/c04e819861fe205563969e42445d39975d89d383/Solution/docs/Decisao_GOV_V9_TF4_Termo_Nao_Publicado_20261119.md)) adotou `AbstainCandidate` para resolver uma falha de execução e não foi decisão do PO; ela não vale para o braço novo.
- Hoje o caminho de imputação é **inalcançável**: com `AbstainCandidate`, `IsScoreable` exclui a comparação antes do scoring (`V9FittedSnapshot.cs`, ~linhas 327–345); com `RejectOperation`, `CreateTf` lança exceção antes de chamar `V9UnpublishedNominalFrequency.Resolve` (~linhas 395–410).
- Implementar uma política explícita de imputação (por exemplo, um novo valor de `V9TfUnpublishedTermPolicyV9`) que torne o termo pontuável e use o resolvedor existente.
- Gerar novo snapshot do #38 com essa política, sob custódia oficial, com novo digest, sem alterar m/u, células, referências TF, limiares ou prior. **Confirmar e registrar se isso exige recalibração**; a expectativa é que não, porque só muda o tratamento de termos não publicados.

**D4 — Completude só para criação (causa do B14).** Hoje `V9CalibratorThresholds.Region` (`Solution/src/Jornada.Linkage.Core/V9CalibratorThresholds.cs`, ~linha 26) devolve INDEFINIDA quando `!evidenceComplete` **antes** de considerar a decisão RESOLVIDO. Isso contradiz a regra b1, que liga com uma comparação pontuável por pessoa candidata, e dispara `RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION` ([Diagnostico_B14_38_20261213.md](https://github.com/lucianox777/Jornada/blob/c04e819861fe205563969e42445d39975d89d383/Solution/docs/Diagnostico_B14_38_20261213.md)).
- Nova regra: a **ligação segue o b1** (inalterado); `CompleteForThreshold` (`V9ControlledDevSecureEvidenceScore.cs`) passa a condicionar **somente a região de criação** (D1 e D2).
- O mecanismo do B14 reproduzido em 13/12 tinha um registro do candidato não pontuável por abstenção TF4; com D3 essa causa desaparece.

**D5 — Suspensões.** Para esta frente, fica levantada a suspensão de 13/12 do limiar inferior 0,05 e da mudança de completude (Registro Consolidado).

**D6 — Validação antes da master.** Tudo atrás de **chave desligada por padrão**. Antes de ativar, experimento pareado de **dois braços em 20k** (seção 5). **Sem teto de orçamento A ou B nesta frente** (decisão do PO, 14/12); o consumo é registrado. Regra de validade: uma execução; repetição só por falha técnica diagnosticada e corrigida, nunca para melhorar resultado; respeitar o limite de 6h por job.

**D7 — Diagnóstico obrigatório.** Nos cortes B9–B11 houve 3.666, 5.100 e 6.772 incidências de pessoas candidatas **sem nenhum registro comparado** no censo seguro, que não são abstenção por nome (relatório de 12/12, na lista de referências abaixo). Pela regra b1, cada uma torna o registro NAO_RESOLVIDO. Explicar a causa, contar por motivo no braço novo e registrar. Se for defeito do censo, reportar ao PO antes de corrigir.

**Referências das decisões (base `c04e819`):**
- D1: decisão de 29/11, vigência cadastral 51835: `Solution/docs/Decisao_GOV_V9_Vigencia_Cadastral_51835_20261129.md`
- D2: decisão r1 de 23/11, tradução grupo Gold: `Solution/docs/Decisao_GOV_V9_Etapa3_Traducao_Grupo_Gold_R1_20261123.md`
- D3: decisão de 18/11, suporte TF: `Solution/docs/Decisao_GOV_V9_TF_Suporte_REF_TEST_Diagnostico_20261118.md`
- D7: [relatório de representatividade de 12/12](https://github.com/lucianox777/Jornada/blob/c04e819861fe205563969e42445d39975d89d383/Solution/docs/Relatorio_Representatividade_Carga_38_20261212.md)

## 3. Mapa de implementação (verificado em `c04e819`)

| Ponto | Arquivo | Mudança |
| --- | --- | --- |
| Tradução r1 | `Solution/src/Jornada.Linkage.Runner/V9ControlledDevCohortScorer.cs`, `Translate` (~linha 419 em diante) | Criação por grupo coeso (D2) e pelo piso para isolados (D1), atrás da chave |
| Regra de 29/11 na publicação | `Solution/database/migrations/20261203_V9_Incremental_Corte_SQL.sql`, `UPDATE ... CANDIDATO_SEM_ASSOCIACAO` (~linha 596) | Exceção para decisões de criação autorizadas por D1/D2 (nova migração, sem editar a antiga) |
| Regiões e completude | `Solution/src/Jornada.Linkage.Core/V9CalibratorThresholds.cs`, `Region`; `V9ControlledDevSecureEvidenceScore.cs`, `CompleteForThreshold` | D4: completude só na região de criação |
| Termos não publicados | `V9FittedSnapshot.cs` (`IsScoreable`, `CreateTf`); `V9UnpublishedNominalFrequency.cs`; enum em `Jornada.Contracts/CompositeNominalTermFrequencyContractV9.cs` | D3: política de imputação explícita |
| Concessão do piso | `Solution/src/Jornada.Linkage.Runner/RunnerThresholdGrant.cs` (etapas 1–4: #2065–#2067) | Reutilizar a concessão do limiar inferior 0,05 |
| Workflow do experimento | `.github/workflows/jornada-e2e-integral-v9-dev.yml` (usado nos 20k de 11–13/12) | Dois braços pareados; o contraste S4b continua desabilitado |

## 4. Evidência: simulação do mecanismo

Simulador em Python (comentário abaixo) com pessoas sintéticas e gabarito, famílias, 1 a 4 origens, chegada incremental por gestor, blocking por passes, Fellegi–Sunter conjunto com TF, b1 com 0,95 e margem 0,5, agrupamento complete-link 0,99 (o do #38), r1 e regra de 29/11. Código na **versão 2** (14/12): só documentação dos parâmetros e a opção de varredura; resultados idênticos à versão 1. **Não usa o #38 nem dados reais**; os números absolutos não se transferem, a comparação entre políticas sim.

**Validação contra o real**

| Medida | Real | Simulador | Avaliação |
| --- | --- | --- | --- |
| INDEFINIDA atual em 10k / 20k / 30k / 40k | 9,1 / 18,1 / 23,5 / 27,6% | 14,1 / 22,0 / 28,8 / 34,7% | Mesmo formato, cerca de 5 pontos acima |
| INDEFINIDA em 1k | ~2% (F1) | 2,5% a 3,3% | Bate |
| Estoque: Silver / isolado / Gold | 70,8 / 27,7 / 1,5% | 72,9 / 20,6 / 6,5% (20k) | Próximo |
| Avaliações rejeitadas abaixo de 0,05 | 94,6% | 96,2% | Bate |
| Avaliações com algum candidato Gold | 85% | 49% | Não bate |
| Falsos por pares | 0,088% | ~0,15% | Simulador erra um pouco mais |

O experimento real do piso em 20k (13/12) reduziu as INDEFINIDA só 3,5 pontos porque a regra de 29/11 tinha precedência sobre o piso; ele não testou o piso livre.

**Resultado principal: 40k, calibração mais próxima do real** (percentual das origens)

| Política | Certa | INDEFINIDA | Duplicada | Trocada | Recall pares | Reavaliações |
| --- | --- | --- | --- | --- | --- | --- |
| Atual | 63,6% | 34,7% | 1,7% | 0,02% | 60,8% | 233.829 |
| Grupo coeso | 89,5% | 8,4% | 2,1% | 0,04% | 92,1% | 129.681 |
| Só piso | 95,9% | 1,0% | 3,1% | 0,04% | 91,5% | 83.381 |
| **Grupo + piso (nova)** | **96,5%** | **0,4%** | **3,1%** | **0,04%** | **92,2%** | **81.214** |
| Ampla, tipo Splink | 96,6% | 0,0% | 3,3% | 0,04% | 92,1% | 79.262 |

Robustez: em três calibrações de blocking que cercam o real, a nova política termina com 0,2% a 0,4% de INDEFINIDA e 3,1% a 3,4% de duplicadas; a atual vai de 8,9% a 51,7%.

**Nomes fora do IBGE (D3)**, 40k, nova política com completude: com 2% da população fora da tabela, abster dá 1,9% de INDEFINIDA e recall de 89,2%; com 5%, 4,2% e 84,6%. **Imputar 20/N dá o mesmo resultado de 0%** (0,4% e 92,2%), porque a abstenção atinge justamente os registros da mesma pessoa, que concordam no nome raro.

**Sensibilidade de completude (D4/D7)**: com uma fração hipotética de identidades Gold sem registro comparável, a regra de completude para criar evita duplicatas: com 27% sem evidência, a duplicada fica em 5,9% com a regra e 12,2% sem ela, ao custo de 7,8% de INDEFINIDA. A falta de evidência piora todas as políticas, inclusive a atual (34,7% para 43,0%). Daí o diagnóstico D7 antes de ativar.

**Limites**: scoring, blocking e gerador aproximados; só origens, sem versões; 4 cortes por bloco de 10 mil (o P5 usa 8); grupo sem guardas de CPF e tamanho; não reproduz a regra de completude real nem a fração real de evidência ausente.

## 5. Experimento pareado (pré-registro)

- **Corpus e ordem**: os mesmos do 20k de referência de 13/12 (run [49118902397](https://github.com/lucianox777/Jornada/actions/runs/49118902397), 16 cortes), no mesmo SHA de runtime para os dois braços.
- **Braço A**: política atual, #38 atual.
- **Braço B**: D1 a D4 ligados, #38 com a política de imputação (D3).
- **Métricas por corte e finais**: INDEFINIDA (origens), recall por fonte e por pares, FDR por fonte e por pares, bases divididas, destinos misturados, reavaliações, tempo por fase e por corte, regiões, motivos, número e tamanho dos grupos criados por D2 e o diagnóstico D7.
- **Critérios de aprovação**: só as regras de segurança existentes: FDR por pares ≤ 1% (régua de 28/11), zero erro de contrato e nenhuma guarda de resolução disparada. Os demais resultados são medidos e decididos pelo PO com os números reais; **não** se usam resultados da simulação como régua (decisão do PO, 14/12).
- **Limiares**: os atuais do #38 (vínculo 0,95, margem 0,5, agrupamento 0,99) mais o **piso 0,05** decidido pelo PO. Nenhum é variado no experimento e não há instrumentação adicional de limiar.
- **0,54 descartado.** Foi o joelho descritivo da curva TRAIN de 08–09/12 ([estudo do limiar inferior](https://github.com/lucianox777/Jornada/blob/c04e819861fe205563969e42445d39975d89d383/Solution/docs/Estudo_Limiar_Inferior_38_20261208.md)). Na curva real do #38 (94 pisos, 15.120 origens novas), as duplicatas passam de 7 (0,01) a 10 (0,02), ficam em 10 até 0,63 e sobem a 11 e 12 em 0,64 e 0,73; as criações corretas são 4.960 em 0,05 e 5.037 em 0,54. O 0,05 fica logo após o único degrau de duplicatas da parte baixa; ir a 0,54 ganharia 77 criações e criaria identidade com posterior acima de 0,5.
- **Sensibilidade na simulação** (20k, `--varredura`): piso 0,01–0,5 deu INDEFINIDA 0,58–0,20%, duplicadas 2,91–3,00% e trocadas 0,01–0,02%; agrupamento 0,95 ou 0,999 muda a INDEFINIDA em no máximo 0,09 ponto. O resultado depende da política, não do valor exato dos limiares.
- **Referência da simulação em 20k (apenas comparação, não critério)**: INDEFINIDA de 22,5% para 0,3%; duplicadas de 2,1% para 3,0%; trocadas inalteradas.
- **Custo estimado**: cerca de 1h30 de job, com base nas rodadas pareadas de 11–13/12 (1h22 e 1h30).

## 6. Itens a fechar ao final

- **Fecham com o resultado**: #1926 (contrafactual r1 contra herança e indefinidos), #1931 (custo de escala do leitor e do agrupamento), #424 (medir estoque reavaliado), PR #1429 (abstenção no braço TF0; obsoleta com D3, fechar sem merge).
- **Recebem o resultado e continuam abertos**: #1851 (E2E e escala), #1488 (formato e seleção do modelo; novo arquivo do #38), #494 (transições do linkage), #861 (replay dos resolvidos), #1584 (adaptador produtivo, sem mudança).

## 7. Restrições

TEST lacrado. #38 só pela custódia oficial, em runner descartável, sem cópia local. JornadaLocal, NAS, IBGE e corpora congelados preservados. S4b, observador do 100k e watchdog de continuidade seguem desabilitados. Sem HML, PROD ou ativação. A chave só é ligada por decisão do PO após o experimento.

## Diagnóstico prévio D7

[Mecanismo, limites de atribuição e controles](Diagnostico_D7_Estoque_2097_20261214.md):11controles existentes e3novos aprovados, sem correção do censo; zero registros seguros é distinto deTFabstida. Não foi demonstrado defeito. A separação causal do histórico não pode ser inventada; instrumentação do braço novo completará a contagem por motivo e parará se detectar defeitoD7. A implementaçãoD1–D4 segue atrás da chave, semmerge/ativação.

## Implementação em andamento e evidência de engenharia — 14/12/2026

**IMPLEMENTADO EM BRANCH / PARCIALMENTE TESTADO, NÃO INTEGRADO, NÃO ATIVADO.** D1/D2 usam a partição e os posteriors direcionais já calculados pelo kernel; não se introduziu agrupador, scorer ou limiar. O líder usa a menor observação persistente, com recibo da partição e do cap congelados. D3 cria outro snapshot somente pela troca explícita de política nominal; a restauração dessa única propriedade deve reproduzir o digest do pai. Nenhum fit é chamado. A confirmação no #38 real será feita exclusivamente sob custódia, antes dos braços. D4 é opt-in na classificação compartilhada; o padrão preserva a regra anterior e b1 não foi alterado.

A seleção experimental exige chave explícita, pai #38 autenticado, configuração com digest aprovado pela concessão e derivação apenas de política. A configuração distingue a procedência dos parâmetros da certificação científica: o filho fica **NÃO AVALIADO**, sem herdar APROVADO, DT-15 ou ATIVO. Instalação administrativa, emissão pelo operador e consumo transacional pelo Runner permanecem separados. O publicador DEV específico mantém as guardas canônicas e exige os testemunhos D1/D2, cobertura do grupo inteiro, consenso das vigentes e destino da líder; a procedure operacional e a migração antiga não são substituídas. A nova migração está no manifesto, com verificador DT-06 atualizado; a instalação não liga a chave.

**MEDIDO:** controles locais iniciais24/24; depois14/14 de seleção/regiões/política; Python5/5 da reconciliação secundária,3/3 do catálogo e10/10 das métricas anteriores. Instalação/reaplicação SQL em contêiner próprio sem rede: PASS, descarte concluído,29,769s. Compilação da sonda: PASS, zero avisos/erros. Isso **não comprova ainda a publicação positiva D1/D2 pelo fluxo completo nem admite o 20k**. Evidência: [recibos de engenharia](Evidencia_Implementacao_Parcial_2097_20261214.txt).

O primeiro ensaio do helper local recusou `CATALOG_DIGEST` antes de criar a base. A causa foi o pin anterior à #2091; o SQL derivado atual já documentado é `3baf6aaf30079d56c0a8fc2b0681c6612f3fe01544b708507641d2b0497c4c44`. Alinhado somente esse pin e acrescentada a conferência produtor/consumidor ao teste existente. Preservados o seed, o catálogo, os limites da derivação e a recusa de deriva. Falhas instrumentais locais de importação, recurso ainda ausente durante compilação e opções JSON do analisador foram diagnosticadas antes de repetir; não consumiram ciência nem acesso ao modelo privado.

**CONTABILIZADO:** primeiro gate documental49432551662/1, SHAac6d16090, SUCCESS,34s de jobs em B. Novo A=0. Inventário paginado desde o início da frente: somente essa run, sem execuções ativas nesse recorte. Contadores globais conhecidos continuam **parciais**: A115312s, B159369s, total274681s; sem aplicar os tetos antigos à frente D6. O tempo local é contabilizado separadamente do runner. Permanecem pendentes o ensaio das novas guardas de publicação, a admissão explícita da candidata sem merge, os gates técnicos e o pré-registro do experimento. Não foi despachado o20k, aberto oTEST ou alterado o #38 original.


## Admissão técnica da candidata e controles complementares

A implementação permanece na PR#2098 **sem merge**, chave ausente/desligada por padrão. O modo operacional comum continua exigindo master protegida. Exclusivamente `stock2097=true`, `causal_order=lower38-20k` e todos os modos incompatíveisfalse admitem a branch nomeada da PR#2098: conferir proprietário, repositório sem fork, HEAD exato, base master protegida, corpo/comentários da fonte#2097 sem deriva, cinco checks rápidos e CI completa/schema no mesmoSHA. A comprovação é de execução experimental da candidata; não relaxa proteção de master, não habilita produção nem concede permissão de escrita. O job continua com contents:read/actions:read e234min, abaixo do limite de6h. Não houve mudança dos estados deS4b/observador100k/continuity; ci-watchdog ordinário permanece ativo.

O recibo do snapshot derivado é selado sob custódia **antes** de materializar/observar os braços. Publica apenas hashes e metadados autorizados (política,20/N, agrupador/cap e declaração de ausência de refit/ativação); bytes privados não saem do runner. O cadastro SQL confere o pai#38 e que somente a política nominal difere. A configuração aprovada pelo operador vincula o filho e a procedência dos parâmetros, sem transferir ao filho osAPROVADO históricos. A concede nenhuma autorização inferior; B recebe concessões de uso único. Usa-se o mesmo runtime, o materializador histórico da seed41709, prefixo de dois grupos10k, ordemB16 e hashes lógicos congelados; uma única materialização é selada e copiada byte a byte entre os braços. Não se declara igualdade física com ZIPs históricos de chave efêmera distinta. Gabarito externo, nenhuma escolha posterior a resultados.

**Reuso e distinção das réguas:** preservados os contadores por versão-fonte elegível, métricas por pares/origens, pureza, divisões e propagação. A barreira explícita de§5 usa FDR observado por pares de versões-fonte, FP/(TP+FP)≤1%, com denominador; zero pares fica não calculável, sem PASS inventado. Não se transforma a dependência da trajetória em certificação: a inferência estatística complementar continua com a limitação vigente. Regiões posterioresGold, motivo bruto, tradução r1 anterior e proposta/publicaçãoD1/D2 são eixos distintos. D3 pode alterar escores antes de qualquer criação; por isso a igualdade de estoque pré-criação da antiga hipótese exclusivamente de publicação não é aplicada ao novo braço. Permanecem a igualdade das entradas, a paridade independente de Rank/Resolve, a integridade, vigência, consenso, ausência de herançaGold e todas as guardas. Zero criações é resultado mensurado, não motivo para repetir em busca de benefício; não se impõe o antigo gate de cobertura positiva da prova do piso ao experimento de§5.

**MEDIDO em engenharia:** o SQL oficial recusou o pai da fixture públicaeb07231b com52970, antes de emissão/publicação. O primeiro preparo de controle montara o DDL oficial por usar o contexto errado do decorador Python; diagnóstico preservado. Na cópia isolada de teste, vinculada exclusivamente ao digest dessa fixture (precedente dos controles de engenharia, sem contorno acessível ao caminho real), passaram cadastro, separação instalação/emissão/consumo, emissão pelo operador, leitura do digest pelo consumidor, revogação, rollback e auditoria. O controle não publicou identidade nem certificou o#38. Arquivos oficiais preservados, recursos eliminados,10,964s. A consulta SQL de procedênciaD7 foi compilada/executada em base vazia; isso não é prova de seu resultado sobre pessoas históricas. O casoD1/D2 sem autoridadeb1 permanece excluído nos testes e recebe motivo próprio no diagnóstico, sem promover fundadora por mera existência.

O schema canônico limpo, distinto da base DEV, produziu2568linhas de metadados e fingerprint`f70567814aa93d9bba68e0b8766d0fec42dcda3461f4cd9d4c04072c0711d388`; reaplicação idêntica. Vinculados somente os hashes atuais emCANDIDATE_INFO; ancestralbaseline/tagRC históricos preservados. [ReciboDDL](Evidencia_DDL_Estoque_2097_20261214.txt). A falha local anterior do vínculo de manifesto continua noTRX:2576PASS/1FAIL; os22controles afetados posteriores passaram, incluindo procedência, conversão operacional reversível, seleção e marcação SQL do publicador novo. GatesNuGet/proveniência/arquitetura/modos executáveis passaram. Python:14controles#2097,36do workflow vigente,16do vocabulário sanitizado passaram. O novo conjunto#2097 foi acrescentado ao gate rápido existente.

Uma descoberta ampla adicional de1405testes Python não foiPASS: expôs expectativas estáticas/fixtures antigas, contexto de imports e seis falhas relacionadas ao input novo/vocabulário. Corrigidas as relacionadas à frente, sem reduzir asserts, com36/36 e16/16; o restante não constitui dispensa de gate e não gerou alterações em fontes legadas independentes. Os gates oficiais serão julgados na candidata exata. Nenhum modelo privado foi lido localmente: as mensagens de custódia dos testes Python são de mocks, não evidência de leitura real.

**PENDENTE antes do despacho:** publicação/CI da candidata completa, gates aplicáveis aprovados, conferência do pré-voo e pré-registro de SHA/parâmetros/custo. O experimento permanece não despachado neste registro. Só o recibo físico poderá comprovar publicaçãoD1/D2 e medir o ganho/prejuízo real; instalação, unidade e controles da fixture não substituem essa evidência. Nenhuma issue de§6 foi encerrada antecipadamente.

### Reconciliação do fingerprint da candidata (15/12/2026)

A run49450528148/1 reprovou o vínculo de procedência em7ab5235e3, após comprovar igualdade das três instalações. Artefato16837043952 autenticado porSHA-256`38f8eff696fcb0a6b0d9a7de3c2e327314bd6ae6ead23947396d91b0fc5263a5`: fingerprint canônico`23744c6fc3f3cf6c91e8d79baf6db0cb4ff34a1cb1815509d1be92e22b63ac16`. A contraprova byte a byte demonstra que o helper local havia aplicado`rstrip()` em quatro linhas; somente esses quatro espaços finais explicam a divergência. O recibo local e o FAIL permanecem históricos. Corrigido exclusivamente o hash atual deCANDIDATE_INFO, sem modificarSQL, schema, runtime, baseline selada ou o gate. Os gates do novoHEAD devem aprovar antes do despacho; nenhuma execução científica ocorreu.

### Compatibilidade do reset DEV com a nova dependência (15/12/2026)

A CI49451052949/1 em7ab5235e3 executou224testes SQL:223PASS/1FAIL,zero skips. O teste`Post_draft_evaluator_recovers_exact_truth_without_emitting_row_level_identifiers` atingiu51932no preflight da limpeza sintética: a novaFKrunner_dev.stock2097_model→identidade.modelo_linkage ficava fora da lista de tabelas descartáveis. A etapa de fault injection não foi alcançada e seu upload sem arquivos também falhou; não há prova dessa etapa nessa execução. A CI49452449869 em28f02e781, disparada antes do diagnóstico do reset, permanece evidência histórica separada, sem presumir aprovação.

Contraprova em banco local próprio, sem#38: original51932reproduzido antes deDELETE; corrigido o reset para incluir exclusivamente a tabela conhecida de vínculo descartável, sem incluir o schema inteiro runner_dev ou suas concessões/auditoria. UmaFKexterna desconhecida ainda provoca51932. Modelo e vínculo de engenharia removidos juntos; tabela/FKpreservadas, habilitadas e confiáveis; recursos descartados ao final.14,093s, recibo vinculado na evidênciaDDL. Os controles de retenção de referência e ledger da suíte existente são preservados e precisam passar na CI. Nenhuma mudança em política, runtime, migração, DDLcanônico ou fingerprint; nenhuma dispensa de segurança.

### Pré-voo do fechamento comparativo (15/12/2026)

Antes de qualquer despacho científico, a revisão do caminho final reproduziu`P5_CONTRAST_METRIC_SCHEMA`: o braçoB acrescenta diagnósticosD2/D7 e métricas próprias de criação inexistentes emA. O comparador histórico exige esquemas idênticos. Adaptação restrita ao modo#2097: todos os indicadores comuns continuam sujeitos à conferência estrita de esquema; os diagnósticos exclusivos deB permanecem integralmente no reciboB, identificados explicitamente como não comparativos. Não se atribui diagnósticoD7 não medido aA. Somente os contadores esparsos de motivos/estados usam zero para ausência de ocorrências; tipos inválidos e métricas ausentes/inesperadas continuam recusados. Nenhum denominador é reduzido, nenhuma evidência é descartada, nenhum critério de segurança muda. O comparador histórico permanece intacto nos outros modos.

A contraprova original e os16controles instrumentais#2097 aprovados estão preservados; os dois novos testes cobrem diferenças de schema, contadores inválidos, preservação integral dos recibos e criações por grupo. Não é repetição científica. Os gates devem ser aprovados no novoHEAD antes de despachar.

### Apontamento do scanner no vocabulário sanitizado (15/12/2026)

A CI49454909984 em a8e49aa34 reprovouGitleaks: regra generic-api-key, linha139 de incremental-threshold-contrast.py. O relatório autenticado identifica a sequência de literais fechados de diagnóstico como possível chave; não é credencial nem segredo. Reformatados os literais para uma linha cada, com árvoreAST Python idêntica. Scanner, regras, allowlists e guardas não foram alterados. OFAIL e o relatório original permanecem preservados. A varredura local integral dos arquivos versionados e os gates do próximoHEAD são exigidos antes da admissão; nenhum despacho científico ocorreu.

Varredura local equivalente sobre a árvore versionada: Gitleaks8.30.1 autenticado pelo mesmo arquivo/binário pinado daCI,69,79MB, zero achados. A primeira invocação com caminho absoluto não reproduziu os padrões relativos de caminho aprovados no projeto; foi preservada e repetida dentro do diretório da árvore, como naCI. Não se adicionou exceção. Os16controles instrumentais e10regressões permanecem válidos porque oASTdo código é idêntico; CIremota do novoHEAD continua obrigatória.

### Instalação de um único modelo no braço experimental (15/12/2026)

A revisão prévia do preparo identificou que o bootstrap ordinário da fila materializa o#38 original; tentar materializar depois o filhoD3 infringiria a guarda existente de vencedor único. Corrigido somente o harness: A mantém o bootstrap ordinário; B instala administrativamente a fila pelo mesmo`V9DevDeliveryQueue.InstallAsync`, verifica pai/filho e materializa somente o filho antes da emissão de concessão ou admissão. Não há novo organizador nem alteração do conversor, do comando operacional, de51957 ou da publicação institucional. O registro do modelo, a emissão e o consumo continuam separados.

Prova local com a fixture públicaeb07231b, em duas bases isoladas: pai primeiro conserva uma linha e recusa o filho; filho único instala a mesma fila e recusa materializar o pai como segundo vencedor.22,371s, sem runs publicados/Gold, recursos eliminados. A sonda de controle só admite esse digest público, fora do GitHubActions, não emite concessão, não cria autorização e não habilita a fixture no caminho do#38. Duas falhas preparatórias do driver local foram preservadas: nome do arquivo montado incompatível com a pinagem, depois caminho de certificado diferente da pasta efetiva do helper. Corrigidos somente os caminhos do driver, sem remover pinagem de arquivo ouTLS. A sonda compilou sem warnings/erros. Nenhum#38privado foi lido localmente e nenhum20k foi despachado.

O mesmo pré-voo identificou a admissão incremental fixada ao hash original noRunner. Foi acrescentada uma sobrecarga interna de admissão que exige chave experimental, concessão carregada pelo seletor autenticado, idnão vazio, mesma tentativa e digest do derivado. A sobrecarga ordinária continua admitindo somente o#38 original; a configuração e os controles de fila são compartilhados, sem organizador paralelo. ORunner revalida a seleção/concessão antes do processamento e o SQL revalida/consome dentro da transação de publicação. O harness passou a usar o digest real do derivado nessa admissão, sem substituí-lo pelo hash original. Não há autorização por booleano isolado nem dispensa de51957. É compatibilidade técnica da implementaçãoD3, não autorização operacional nova.

A árvore de runtime muda nessa correção de admissão e será fixada no pré-registro do novoHEAD; a referência2ab8b2578c13ed45fd6133306192cf4d148bafef permanece histórica. Matriz afetada17/17PASS; suíte unitária offline completa**2579/2579PASS,zero skips**; sonda recompilada sem warnings/erros. A primeira compilação do controle novo falhou por imports ausentes, corrigidos somente no teste; o log permanece preservado. Nenhuma execução científica foi repetida e nenhuma prova de publicaçãoD1/D2 com#38é presumida desses testes.

## Resultado físico parcial e parada — 15/12/2026

**Resultado15/12/2026 — [#2097, tentativa interrompida em guarda de publicação](Relatorio_Parcial_Estoque_2097_20261215.md).** PR#2098 sem merge, chaveOFF. Run49462709082/1: A16cortes, B4completos, B5SQL52971/rollbackconfirmado; código ambíguo entre validações de parâmetros/membresia, sem causa individual demonstrada. Parada§5, sem correção presumida/retry/aceite. D7B1–B4:3.885incidências sem evidência b1 por criaçãoD1, não abstençãoTF; históricoB9–B11 não reatribuído. Consumo desta frente no corte: A4.593s/B26.932s, gates documentais posteriores a debitar. TEST/custódia/desabilitações preservados. Reportar e aguardarPO; itens§6 sem encerramento antecipado por experimento incompleto.

O [relatório autenticado](Relatorio_Parcial_Estoque_2097_20261215.md) conserva as provas de preparação acima como históricas. A execução foi despachada e encerrada; portanto os registros anteriores de “não despachado” descrevem apenas seus respectivos cortes. Não houve recalibraçãoD3. Não foi demonstrado defeito do censoD7 nos cortes completos; a guarda posteriorSQL52971 impede conclusão do experimento e não pode ser contornada. A documentação permanece naPRsemmerge.

## Precedência supervenienteD8 — 15/12/2026

**PO15/12/2026 — [emendaD8 da#2097](Emenda_D8_Estoque_2097_20261215.md).** Origem que cria identidadeD1/D2 é fundação segura na b1, só no braço novo/chaveOFF, sem mudar “tudo ou nada” ou parâmetros. Autoriza diagnosticar/corrigirSQL52971 em engenharia e **novo**20kD1–D4+D8 naPR#2098 semmerge, com métricas de divisõesCPF×semCPF/D1/D2. Tentativa anterior/FAILs preservados; demais guardas e paradas vigentes. Estado:DECIDIDO, em preparação; sem ativação.

A declaração anterior de que criaçãoD1/D2não confere autoridadeb1 descreve a tentativa histórica. D8 a substitui somente no braço experimental deste novo confronto, mediante prova de fundação; a referência continua inalterada.
