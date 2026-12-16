# Estoque INDEFINIDA #2097 — resultado parcial e parada em guarda de publicação

**15/12/2026, BRT. Fonte normativa única:** [issue #2097](https://github.com/lucianox777/Jornada/issues/2097), D1–D7 e §5–7. **Estado:** implementação experimental e medição parcial; experimento **INCOMPLETO**, não aceito, não integrado, não ativado. A PR [#2098](https://github.com/lucianox777/Jornada/pull/2098) permanece em rascunho, **sem merge**, chave desligada por padrão. Master protegida de referência `c04e819861fe205563969e42445d39975d89d383` preservada.

## Identidade e autenticação

- SHA científico `57d285ba917fb2632842d22af2225f3ab904196c`; árvore `Solution/src` `5420ac056b992120604e957e2e5932b9c8612f3d`.
- [Run 49462709082/1](https://github.com/lucianox777/Jornada/actions/runs/49462709082), job `dev-1k` 152263478636: nome legado, modo efetivo pareado20k. [Pré-registro e confirmação do despacho](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7723390501).
- Artefato 16847134029, `stock2097-57d285ba917fb2632842d22af2225f3ab904196c-49462709082-1`, 32.393bytes. SHA-256 do ZIP `089577e4b2eb83fc22a6155ebe56ee16a30d6036be7b57b7ffde87f8bace8b3e`, igual ao informado pela API.
- Único membro `threshold-contrast.json`, SHA-256 `51f8296591f896f4a177b367274c34c47661d0260f1e03cf6da8463c4badb427`; [cópia agregada integral](Evidencia_Recibo_Estoque_2097_20261215.txt). SHA/run/tentativa/branch conferidos. [Reconciliação independente dos contadores](Evidencia_Reconciliacao_Estoque_2097_20261215.txt): 20 cortes completos conferidos, inclusive balanços, multiplicidades, razões, denominadores, cinco digests por corte, concessão e barreira por pares recalculada com inteiros. Essa leitura de recibos não é nova execução científica.
- Modelo original#38 operacional `6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee` intacto. DerivadoD3 `9757ce36949211b087999b6a2ab7828cf53c78b72fdbfeb6a818cd7b3581f3de`; configuração experimental `36e3e7cef4cf311a8d97731c5f21c056ea72f2f1165d6897d587fc34bad4af3c`.
- Recibo de derivação: somente `UnpublishedTermPolicy`, de `AbstainCandidate` para `ImputeContextPopulation`; contexto11.911.337, ocorrência20; sem refit. Agrupador real `BLIND_FS_COMPLETE_LINK_CANDIDATES`, mínimo0,99 e cap16. Parâmetros científicos restantes preservados. `scientificVerification=NAO_AVALIADO`, sem certificação transferida do pai.
- Seed41709; trajetóriaB, dois grupos de10.000bases, 16cortes por braço previstos. Selo único `a169fdefc626e428b4db8a7e637c6da0ee8e5387c3fdbf62db86973c9df33736`; mesma materialização/ZIPs/ordem/gabarito entre os braços. O conteúdo lógico do gerador histórico foi preservado; não se afirma igualdade física ou da ordem individual com um material histórico cuja chave foi descartada. Corpus sem fatos; não substitui os aceites factuais históricos.

## Interrupção, diagnóstico e decisão de parada

ReferênciaA(stage3) concluiu B1–B16. ExperimentalB(stage4) concluiu B1–B4 e foi interrompido em B5: `ENGINEERING_CHILD_FAILED`, SQL52971, fase `publish-threshold-proposal`, categoria `sql_other`, `ROLLBACK_CONFIRMADO`. Não houve recibo completo/publicação confirmada deB5. O campo específico de publicação é `INDETERMINADO`: preservar a distinção entre rollback observado e uma auditoria pós-falha de todo o estado, que não foi exportada.

O marcador `publish-progressive` seguinte não foi alcançado. O caminho anterior contém **três possíveis THROW52971**: `RunnerStock2097Proposal.sql:40` (`STOCK2097_PROPOSAL_MEMBERSHIP`) e a procedure `runner_dev.validate_stock2097_proposals`, migração `20261214_V9_Estoque_Indefinida_2097.sql:83` (`STOCK2097_FROZEN_PARAMETERS`) ou `:93` (`STOCK2097_CENSUS_MEMBERSHIP`). O diagnóstico preservado traz `guard=null` e `codePoint=UNOBSERVED`; não permite escolher entre esses pontos ou atribuir causa raiz individual. O número de erro não prova defeito do censoD7 nem recalibraçãoD3. Classificação: **interrupção em validação de integridade/membresia da publicação experimental, origem técnica específica ainda indeterminada**; não demonstrada falha de infraestrutura nem reprovação por FDR.

**Aplicada a parada de segurança do §5: não declarar que nenhuma guarda de resolução disparou.** Não corrigir por suposição, não reduzir a validação e não redespachar. Reportar aoPO o código ambíguo e a cobertura parcial. Se o ponto for confirmado como defeito de censo, D7 exige reporte antes de correção. Proposta, não implementação: distinguir os três códigos/linhas sanitizados e reproduzir a causa em engenharia sem#38 privado, preservando a guarda, antes de qualquer eventual retomada decidida após este reporte. Não há autorização inferida para uma nova campanha de resultado.

Uploads do agregado e descarte da cópia privada: passos49 e50 **SUCCESS**; encerramento do job confirmado. Nada de modelo/chave/estado individual foi exportado; recursos privados do runner descartados. TEST permaneceu lacrado. Nenhuma violação externa de custódia/isolamento foi demonstrada. Isso não transforma o passo48FAIL em PASS.

## Comparação possível: B1–B4, mesmo prefixo

Contagens de origens são estoque no corte, não soma cumulativa. Recall e FDR abaixo têm unidade pares de versões-fonte; percentuais não são certificação estatística.

| Corte | Pessoas-base presentes | Origens | INDEFINIDA A→B | Delta B−A (p.p.) | Recall pares A→B | FDR pares A→B | Bases divididas A→B |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 | 4864 | 4864 | 159→2 | -3.2278 | —→— | —→— | 0→0 |
| B2 | 7380 | 9587 | 650→127 | -5.4553 | 89.1708%→87.9928% | 0.0000%→0.0000% | 171→182 |
| B3 | 8965 | 14432 | 1220→710 | -3.5338 | 88.1834%→82.1631% | 0.0000%→0.0000% | 303→337 |
| B4 | 10000 | 19357 | 1823→1537 | -1.4775 | 87.1080%→78.5329% | 0.0339%→0.0376% | 471→525 |

EmB4: redução286/19.357origens INDEFINIDA (−1,4775p.p.; redução relativa15,6884%), mas recall por pares cai de11.804/13.551(87,1080%) para10.642/13.551(78,5329%), −8,5750p.p., e bases divididas471→525(+54). Falsos pares4 em ambos; destinos misturados2 e bases afetadas por mistura4 em ambos. FDR observado4/11.808(0,0339%)→4/10.646(0,0376%). Não converter redução de pendências em benefício global; preservar o prejuízo de consolidação. Não atribuir todas as diferenças individualmente aD1,D2,D3 ouD4 sem contrafactual causal próprio.

Fonte elegível emB4: A eB mantêm denominadores/histórico próprios sob suas decisões; consultar os contadores completos nos recibos, sem aplicar o denominador de um braço ao outro. Reavaliações no corte:1.220→710; não somar esse fluxo ao estoque de origens pendentes. Janelas totais dos quatro cortes comparáveis:670,849→708,976s (+38,127s, +5,683%). Métricas por origem, fonte, propagação, motivos brutos/r1, grupos e fases estão na cópia integral. Contadores de avaliações/reavaliações não são pessoas únicas.

Publicação física confirmada atéB4: **937observaçõesD1 e2observaçõesD2**, 939no total; D2 formou1grupo de2observações/2origens com1destino. Concessão consumida pelo Runner nos quatro cortes; A não consumiu concessão. Digests de versões/origens/Gold/fatos/índice conferidos. `lowerPublications` no agregado é o nome legado do contadorD1+D2, não prova de posterior<0,05 para todos os membrosD2. `lowerCreations` antigo só contabiliza o motivo anterior e não deve ser usado para negar essas novas criações.

Nas métricas de criação por ORIGEM atéB4, D1:937origens/937destinos,14duplicatas imediatas (14/937=1,4941%) e40com publicação posterior de contraparte (40/937=4,2689%). D2:2origens/1destino, zero em cada uma dessas duas categorias. São contadores por snapshots anteriores de corte, **não instantes intra-corte**; podem não discriminar publicaçãoCPF anterior ao Runner no mesmo corte. Categorias não somadas; limites superiores nulos por dependência dinâmica, sem aprovação deFOR. A ausência de limite válido não vira zero risco nem nova barreira eliminatória.

## D7 — contagem do braço novo

B1–B4 somados em incidências por consulta:18.659pessoas candidatas,14.774com registro seguro e3.885sem; nenhuma sem origem física. Os3.885casos foram reconciliados com `D1_CREATION_WITHOUT_CURRENT_B1_AUTHORITY`; por corte0/273/1.208/2.404. Registros seguros/comparados/pontuáveis15.688em cada unidade. Candidatas com todos os registros seguros abstidos:0; observações com limite diagnóstico explícito:0. Excluir uma origem por ausência de autoridade b1 não é abstençãoTF nem ausência de candidata.

Exclusões por origem são outra unidade, potencialmente várias por candidata:3.885D1sem autoridade atual e5.009associações probabilísticas sem autoridade independente. **Não somar5.009a3.885como pessoas candidatas distintas.** A regra b1 não foi alterada para tratar a criação experimental como fundação independente. Há evidência de que o braço novo aumenta essas incidências; isso descreve o mecanismo medido, não a causa de cada perda de recall.

Os históricos3.666/5.100/6.772 deB9–B11 continuam sem decomposição individual preservada. Não substituí-los pelas proporções desta nova materialização nem alegar diagnóstico físicoB9–B11 do braçoB, que não os alcançou. B5 não fornece diagnósticoD7 completo. Não foi demonstrado defeito do censo pelos quatro cortes reconciliados; o SQL52971 posterior exige o reporte acima e impede atestar o restante.

## Referência completa preservada, sem comparação final inventada

A chegou a20.000bases,46.659versões,38.619origens emB16:7.030INDEFINIDA; paresTP37.203/FP34/FN9.968, recall78,8684%, FDR34/37.237=0,0913%,829bases divididas,7destinos misturados/14bases afetadas. A fonte elegível tem35.288versões,26.888associações aceitas/21falsas, recall20.948/27.837 e5.607versões por propagação. São os dados deA desta run, não um novoE2E_INTEGRAL_PASS nem certificação da master. B não chegou ao segundo grupo: **não existe comparação final20k nem conclusão de§5**.

## Custos, fases e limites de observação

Job remoto:15/12 01h23min59s→02h40min32sBRT, **4.593s =1h16min33s A**; débito integral, inclusive preparo/falha/limpeza. Instrumento4.592,890s; não somar esse tempo ao job. Reserva234min liberada como compromisso futuro após encerramento, sem devolver o consumo real. D6 não impõe tetoA/B nesta frente; nenhum contador foi reiniciado.

Cortes completos: A16 somam3.596,271s eB4somam708,976s na janela pai através do avaliador; não comparar esses totais como vantagem deB porque a cobertura difere. EmB4, Processor observado91,361→91,390s, Runner112,157→124,357s, corte218.573→232,230s (valor exatoA no recibo). O Runner inclui leitura/congelamento/scoring/publicação e instrumentação; não é tempo exclusivo do scorer. Os marcos SQL internos são subconjunto, nunca somados novamente à janela pai. LeiturasSQL não foram capturadas como contador físico dedicado; não inferi-las dos tempos.

RSS de processos no host e disco usado no volume (não exclusivos do SQL): A pico10.066.386.944/71.143.804.928bytes; B parcial7.061.544.960/69.896.114.176bytes. A diferença de cobertura impede atribuição causal de recursos ou previsão confiável de40k/100k a partir desta tentativa interrompida. Escalas não autorizadas.

Contabilidade no corte05h46min43sUTC (02h46min43sBRT): nesta frenteA4.593s/B26.932s; baseline conhecido parcialA115.312s/B159.335s, acumulado conhecidoA119.905s/B186.267s. Janela da frente paginada integralmente,80runs encontrados, nenhuma pendência dejob atribuída. Inventário **global parcial**; watchdog agendado não relacionado49468041883 listado separadamente, sem atribuição automática à frente. Gates documentais posteriores permanecem a debitar no checkpoint final, sem repetir a campanha.

## Gates e estados de entrega

Candidata científica57d285ba9:12runs aplicáveisSUCCESS, inclusive rápidos49459531995, schema49459531863, CI49460009218/1 e Diagnostics49461958379. TRX224/224/0skip, fault2/2, envelope/digests conferidos diretamente; 2.579unidades locais aprovadas. A falha posterior é preservada separadamente e não invalida a autenticidade dessas provas nem permite aceite por elas. Sem merge/pós-merge da#2098 por determinação doPO; a master não recebe a variante.

DECIDIDO:D1–D7/escopo; IMPLEMENTADO:PRexperimental; MEDIDO:referência16/experimental4cortes+falhaB5; VALIDADO:controles e consistência dos20recibos completos, não o confronto final; ATIVADO:não. Documentação permanece versionada na mesmaPRsemmerge, conforme o limite explícito. Nenhum limiar/peso/modelo/gabarito foi mudado para acomodar o resultado.

## Encaminhamento e itens§6

**Parar e aguardar oPO** diante da guarda de publicação atingida. Apresentar conjuntamente: localização específica ainda não distinguida doSQL52971; benefício parcial e perdas de recall/consolidação; limitação de atribuição históricaD7; nenhuma comparação final ou certificação estatística. Uma continuação exigirá esclarecer o bloqueio conservando os critérios e a regra de reporte prévio para eventual defeito do censo, sem aceite excepcional inferido.

#1926/#1931/#424 ePR#1429 permanecem abertas neste corte: o mandato vincula o fechamento ao resultado do experimento, e a execução incompleta por guarda não comprova seus escopos nem autoriza encerramento antecipado. Seus vínculos/estado constam do Registro; não executar100k/r2 nem afirmar sua prova. #1851/#1488/#494/#861/#1584 recebem o resultado parcial e permanecem abertas. Os documentos e os relatórios não modificam a fonte normativa, a precedência operacional fora da experiência ou autorizaçõesHML/PROD.
