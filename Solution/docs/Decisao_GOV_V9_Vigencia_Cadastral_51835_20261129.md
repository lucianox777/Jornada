# Vigência cadastral, publicação DT-10 e idempotência de entrega

**GOV-V9-VIGENCIA-CADASTRAL-51835-20261129.** Decisão do PO de 29/11/2026, #1940, checkpoint #1851. D5 e D6 definem o destino de produto. A #1199 continua sendo o contrato executável até aprovação expressa da substituição, implementação e validação. D7 encerra as alternativas correspondentes na [comparação histórica](Decisao_GOV_V9_51835_Investigacao_Causal_20261128.md). D8 fica para depois da Fase A.

## Decisão do PO

D1. Prioridade de produto: não fundir pessoas diferentes; diante de dúvida, prefere-se pendência a associação. Não introduz novo gate estatístico de zero fusões; os critérios quantitativos aprovados para a Fase A permanecem inalterados. [DECIDIDO]

D2. Não existe resolução governada individual na operação; os registros evoluem conforme as Secretarias atualizam seus cadastros. A conferência semicega apoia a correção cadastral nos sistemas das Secretarias, sem constituir vínculo diretamente na Jornada. Permanecem as guardas de integridade, continuidade, composição e recomposição da identidade (DC-ID-01/02) e a governança DT-15 de modelos e políticas. Mecanismos excepcionais incompatíveis com esta direção serão identificados para decisão posterior. [DECIDIDO]

D3. Premissa de recência: o atendente da Secretaria tem mais acesso à informação; a informação cadastral mais recente da origem prevalece na representação vigente daquela origem. Política, não certeza. [DECIDIDO]

D4. Origem persistente conforme DC-ID-01: (base_pessoa_origem_id, codigo_pessoa_origem), sem acrescentar o sistema de origem; codigoPessoaOrigem opcional; sem ele, tratamento atual, sem origem ou UUID inicial artificial. [REGRA VIGENTE REAFIRMADA]

D5. A versão vigente da origem persistente é o conteúdo confirmado pela maior data de referência válida, incluindo confirmações por retransmissão. Conteúdo com data anterior permanece no histórico, sem substituir a vigente nem servir de referência de comparação. Mesma data com conteúdo identitário contraditório gera pendência, sem desempate por ordem de chegada. Versões legitimamente substituídas são preservadas integralmente, sem poder de veto automático na decisão corrente. [DIREÇÃO DECIDIDA; implementação não autorizada]

D6. Direção funcional do 51835 — opção D: a decisão da origem usa a versão vigente; se a vigente estiver no run, decide; se estiver fora do run ou não puder ser determinada com segurança, pendência; candidato persistido sem associação na versão vigente gera pendência (nunca nova identidade pelo caminho SEM_CANDIDATO); referência estabelecida preservada; guarda literal de contradição na própria observação mantida; aborto do lote somente por violação real de integridade. D6 não autoriza alterar a procedure. Se a análise demonstrar inviabilidade de D com as estruturas atuais, a alternativa B (todas as versões do run + pendência) volta ao PO para decisão; não é fallback automático. [DIREÇÃO DECIDIDA; implementação não autorizada]

D7. Descartadas: decisão só pela líder (C), "contradição efetiva" e "por faixa". [DECIDIDO]

D8. Idempotência de entrega: mesmo gestor + mesmo SHA-256 do ZIP é idempotente (retorna a entrega original com seu status, sem novo lote). [DECIDIDO; implementação posterior à Fase A]

D9. A ampliação do escopo técnico da Fase A fica limitada ao necessário para resolver o SQL 51835. Permanecem integralmente aplicáveis todos os critérios de aceite, gates e requisitos de encerramento aprovados (§4.1 e decisão de 28/11, inclusive a avaliação válida da coorte 85229684 na versão final). A Frente 2 fica para a reconciliação §4.2, salvo dependência técnica obrigatória demonstrada e submetida ao PO. [DECIDIDO]

D10. Nenhuma nova execução da coorte sem autorização específica. PR #1948 congelada. ChatGPT avalia; o Codex é o único executor com escrita. [DECIDIDO]

A vigência regula a representação da origem. A hierarquia de composição da Gold, o scorer, as referências estabelecidas e as precedências determinísticas continuam regidos pelos seus contratos próprios.

| Estado | Alcance em 29/11 |
|---|---|
| DECIDIDO | D1–D10 nos termos acima, incluindo a limitação de escopo e de autorização. |
| IMPLEMENTADO | Comportamentos anteriores descritos abaixo: guarda multiobservação, persistência Silver e idempotência por chave. D5/D6 e a deduplicação D8 por gestor e ZIP aguardam trabalho futuro. |
| MEDIDO | Run 46215909925/1: uma origem, duas versões no mesmo FULL, 51835 com rollback. FULL 355 passou separadamente. |
| VALIDADO | Coletor pós-rollback e hipóteses delimitadas pelo recibo. Não há validação funcional de D em FULL, INCREMENTAL ou produção. |
| ATIVADO | Nenhuma ativação decorre desta decisão. |

## A1 — Evidência de vigência

O Processor compara o hash com a última versão interna recebida. Em conteúdo diferente insere observação com a data do lote. Em retransmissão do mesmo conteúdo atualiza a data máxima da origem e registra RETRANSMITIDO com versão/hash no item, sem inserir nova observação. O caminho de replay do próprio item já persistido também é distinto. [Persistência Silver](../src/Jornada.Processor.Worker/SqlProcessorRepository.Persistence.cs#L87)

**Contraexemplo por inspeção, não medição.** Duas histórias com conteúdo A e B e datas válidas 10, 20 e 30:

| Ordem de processamento | Silver ao final | Máxima na origem | Conteúdo vigente segundo D5 |
|---|---|---|---|
| A@10, confirmação A@30, B@20 | v1=A@10, v2=B@20 | 30 | A |
| A@10, B@20, confirmação B@30 | v1=A@10, v2=B@20 | 30 | B |

Logo, MAX(source_as_of) sobre toda a Silver é insuficiente, mesmo com ultima_referencia_recebida. Também não basta exigir igualdade das duas máximas: uma confirmação de A@20 antes de B@20 pode criar empate contraditório que só a Silver não revela. Versão interna, chegada e ID de observação não resolvem essa ambiguidade. Hashes diferentes de conteúdo integral tampouco provam, sozinhos, diferença **identitária**; é necessário especificar a equivalência dos campos identitários pertinentes.

Para a Frente 1, avaliar todas as confirmações da origem em um corte consistente, identificar o conteúdo confirmado na maior data válida, verificar contradições e só então verificar participação no universo materializado do run. O FULL filtra CPF, high-watermark e escopos opcionais (observação, gestor e data). INCREMENTAL filtra ainda a situação corrente. A versão mais recente elegível pode ser histórica. Uma versão vigente externa ao run, igualdade contraditória ou evidência incompleta implica pendência; é vedado substituí-la pela mais recente disponível no run. Em concorrência, registrar o corte e preservar o resultado já publicado no replay. [Elegibilidade](../src/Jornada.Linkage.Runner/ProbabilisticLinkageBatchRunner.cs#L819)

**Dependência submetida ao PO.** Um caminho geral limitado à Frente 1 é decidir apenas com cobertura demonstrada de entregas, versões, datas e confirmações no corte. Itens processados ainda presentes podem compor essa prova com os lotes e Silver; a mera existência de algumas linhas não demonstra completude. Lacunas após retenção exigem pendência. Para decidir positivamente também nessas origens é necessário um vínculo durável data–conteúdo ou evidência histórica equivalente. A7 é uma proposta para isso. O PO deve decidir se aceita a Frente 1 conservadora com pendência por insuficiência ou se exige essa dependência antes de aprovar D. B permanece alternativa exclusiva do PO em caso de inviabilidade.

## A2 — Fluxos e referências

**Estático.** Hoje #1199 escolhe a líder por versão interna e ID dentro das linhas do run. Se a líder elegível propõe NOVA_IDENTIDADE sem candidato e outra linha da origem contém melhor, segundo ou resolvido, pode ocorrer 51835 antes de qualquer evento. Outro FULL pode reencontrar o padrão se o estado e o universo o permitirem; o primeiro aborto não o corrige. Em futuro INCREMENTAL, só há esse gatilho cruzado se ambas as linhas participarem. A exclusão de uma delas pode ocultar o conflito ou deixar uma versão antiga como líder. O Runner DEV V9 recusa hoje o caminho incremental R1. **Físico:** reprodução em FULL 85229684, nenhuma medição incremental autorizada. [Runner](../src/Jornada.Linkage.Runner/ProbabilisticLinkageBatchRunner.cs#L186) · [Recibo](evidence/V9_Fase_A_46215909925/v9-51835-causal-public.json)

Quando o lote publica REFERENCIA, os resultados das demais observações daquela origem presentes no run recebem o UUID canônico, status RESOLVIDO e motivo REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM. Isso pode alcançar uma irmã cujo score individual a deixou não resolvida. A propagação não é decisão independente do scorer nem alteração do histórico bruto. O abortado O001 não materializou essa propagação. Sob D, pendência da origem não pode alimentar nova propagação; referências estabelecidas e fatos protegidos devem ser preservados. A prova física dessa regra fica para depois da aprovação. [Publicação das irmãs](../database/migrations/20261026_DT10_V9_Lower_Governed_Off.sql#L636)

No fluxo ordinário examinado, uma nova entrega pode **estabelecer** uma referência ou atualizar os atributos representados. Um novo score não troca o UUID de REFERENCIA estabelecida: precedência no Runner, 51807/51812 e proteção das origens determinísticas/governadas; publicação determinística do mesmo UUID é idempotente e a troca divergente é recusada (51121). DC-ID-01/02 conservam a recomposição explícita e auditada e as âncoras CPF. DT-22 está postergada; nem ACTIVATE dispara reavaliação geral de resolvidos. O endpoint institucional de correções individuais, o método CORRECAO_GOVERNADA e a futura reavaliação extraordinária devem ter seu escopo reconciliado com D2 pelo PO. Conservar precedência de fatos históricos e operações de integridade é distinto de autorizar novos vínculos individuais. [DT-22](DT22_Reavaliacao_Governada_Resolvidos.md) · [Correções institucionais](../src/Jornada.Api/IdentityApi.cs#L89) · [Referência determinística](../database/migrations/20260909_Identidade_Composicao_Referencia_Lock.sql)

## A3 — Redação proposta para substituição expressa

Incide sobre a **Decisão multiobservação** de 30/10 nos contratos DT-10 e digest DT-15, a escolha da líder entre linhas materializadas e a guarda 51835 da procedure de lote. A distinção de ausência literal e faixa inferior governada na própria observação, os campos do digest, autorização DT-15, checks da líder e precedências continuam exigíveis. [Texto de #1199](DT10_V9_Lower_Governed_Off_20261026.md) · [Ramo governado e 51835](../database/migrations/20261026_DT10_V9_Lower_Governed_Off.sql#L353)

> Proposta para aprovação. Para cada origem persistente, determinar a versão vigente no corte do run pelas confirmações de conteúdo na maior data de referência válida. Havendo conteúdo identitário contraditório nessa data, insuficiência de prova ou ausência da vigente no run, registrar pendência sem nova identidade, associação ou propagação, preservando referências e vínculos anteriores. A vigente presente decide segundo as precedências existentes. Candidato persistido sem associação na vigente produz pendência. Alegação literal de ausência que contradiga os campos da própria observação continua sendo violação de integridade e aborta o lote. Versões comprovadamente substituídas permanecem no histórico e não vetam a decisão corrente. Uma violação genuína de integridade aborta toda a transação antes do primeiro efeito parcial.

D6 não fornece autorização para promover um candidato rejeitado pelo ramo de limiar inferior. Qualquer interação futura com esse ramo exigiria conciliação explícita de políticas. A redação proposta só entra em vigor após a sequência de aprovação prevista pelo PO.

## A4 — Alcance físico dos ensaios existentes

Na coorte 85229684, O001 teve V002 na onda 1 com candidato falso rejeitado e V001 na onda 2 sem candidato. Em ambos os casos a referência anterior da origem estava ausente. O gerador aplicou data-base 22/11 mais índice de onda (22/11 e 23/11), taxa de chegada atrasada zero, e o harness terminou e conferiu cada pacote antes do seguinte. O replay HTTP enviou **mesmos bytes e mesma chave**, exigiu a entrega original e reconciliou o total de entregas e de observações Silver. A entrada no Runner comprova passagem por essas verificações. Assim, não houve entrega de uma onda antiga depois da nova nessa execução. Esse replay não é uma nova confirmação cadastral RETRANSMITIDO com data mais recente nem teste de chave diferente para o mesmo ZIP. [Gerador](../src/Jornada.Linkage.SyntheticCorpus/Program.cs#L176) · [Harness](../scripts/v9-e2e-1k-http.py#L123)

Nesse desenho, a versão da onda 2 de O001 decide sob D se confirmada como vigente e incluída, preservadas as demais guardas. A antiga deixaria de vetar a promoção reconstruída. A ausência de Gold anterior para a pessoa-base inteira continua sem prova. O único resultado medido sob #1199 foi rollback. Na seed 355 o FULL anterior passou com 23.204 versões, 20.493 elegíveis e zero violações do predicado completo; não se mediu D nem a frequência de todos os padrões excluídos por precedência. Regressão futura deve confrontar censos, identidade, cinco contadores e diferenças de publicação por origem com a referência aprovada. Na fixture #1199 separar a contradição forjada na própria linha da mera presença de candidato numa versão legitimamente substituída; preservar negativos reais, não inverter indiscriminadamente a expectativa 51835. [Retrospectiva e fixtures](Decisao_GOV_V9_51835_Investigacao_Causal_20261128.md#comparação-solicitada-em-2911--todas-as-versões-com-contradição-efetiva)

## A5 — Provas exigíveis antes de substituir o contrato

- Escalar e lote com mesmas entradas e corte devem concordar em versão, status, destino e motivo. Cobrir fora de ordem, confirmação posterior sem nova observação, empate de conteúdo igual ou contraditório, vigente ausente/presente, candidato rejeitado, conflito, prioridade determinística, referência prévia e ausência de chave de origem.
- Em lote misto, a pendência esperada precisa fechar ledger, cabeçalho e contagens sem atribuir identidade nem propagar na origem pendente. Nenhum evento parcial pode sobreviver a falha real. Verificar estado bruto, vínculos anteriores, fatos, Gold e Serving após sucesso, falha e retry. Verificar idempotência por origem e replay do run original mesmo após nova confirmação.
- Provar regressão operacional V8, instalação limpa e upgrade, rollback das definições, fingerprint estrutural, revisão normativa e equivalência dos comparadores. Mesma lógica para todas as seeds, perfis e coortes. Preservar §4.1 e 28/11, inclusive avaliação válida da coorte 85229684 na versão final, sujeita a autorização específica. FULL DEV não valida temporalidade geral em produção.

## A6 e A7 — Frente 2 para reconciliação §4.2

**A6.** Hoje a Bronze reutiliza o objeto por hash e a transação SERIALIZABLE consulta entrega por (gestor, chave). Com chave já usada e bytes divergentes há conflito. Com chave nova o fluxo pode criar nova entrega e lote mesmo para o mesmo ZIP. Se depois de B for reenviado o ZIP antigo A com nova chave e conteúdo diferente do último, o Processor pode inserir uma versão posterior na ordem interna com data de referência antiga. [Recepção](../src/Jornada.Api/SqlApiServices.cs#L109)

Proposta pós-Fase A: manter mapeamento durável de cada (gestor, chave aceita) ao hash e à entrega original, e unicidade da entrega canônica por (gestor, SHA-256 do ZIP). Validar contexto e colisão da chave antes de devolver resultado por hash. Criar o alias inclusive quando um ZIP conhecido chega com chave nova. Serializar criação/resolução dos dois mapeamentos na mesma transação e provar a corrida de duas chaves para o mesmo ZIP e de uma chave para dois ZIPs. O recibo retorna a entrega canônica com seu status real. Falhas seguem o circuito de retentativa, quarentena e POISON da entrega original; nova chave não reinicia o processamento. Preservar duplicatas e recibos históricos; definir associação prospectiva a uma entrega canônica nos grupos antigos ambíguos antes de impor unicidade. Testar interrupção entre Bronze, commit e resposta, isolamento entre gestores e replay de ZIP antigo.

**A7.** Reaproveitar ultima_referencia_recebida como máxima de controle, vinculando de forma durável cada confirmação relevante à versão/conteúdo e data válidos. Manter versão vigente (possivelmente ausente em conflito), data, estado e motivo na origem cadastral, separados de PROVISORIA/REFERENCIA/INDEFINIDA da identidade. Atualização atômica na ingestão de novo conteúdo **e** RETRANSMITIDO, com empate contraditório, confirmação repetida idempotente, referência mais antiga apenas histórica e resolução do conflito por confirmação posterior inequívoca. Comparar somente com o conteúdo vigente. Definir como reconstruir o corte histórico do run e tratar legado indeterminado sem escolher por chegada. O detalhe de ingestao.item_processado admite expurgo; o resultado durável não pode depender da retenção dessa tabela. Nenhuma alteração na composição Gold ou no scorer. [Retenção](../database/Jornada_Fase1.sql#L746)

**Fluxo.** Análise entregue → decisão do PO sobre dependência e aprovação de implementação → implementação e regressões → autorização específica de uma execução da coorte → integração e fechamento pelos gates → reconciliação §4.2 da Frente 2. A #1948 continua congelada.
