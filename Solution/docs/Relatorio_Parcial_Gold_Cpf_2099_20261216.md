# Resultado parcial — Gold e primeira âncora CPF (#2099)

**Estado: experimento incompleto; sem aceite da hipótese ou adoção.** PO15/12/2026, medição16/12/2026. [Estudo e decisões](Estudo_Gold_Cpf_2099_20261215.md), [fonte#2099](https://github.com/lucianox777/Jornada/issues/2099). PR#2100 permanece aberta **sem merge até PO**. D1–D8 já aceitas/integradas na#2098 permanecem válidas; esta falha não reabre seus aceites.

## Execução e integridade

[Run49716316801/1](https://github.com/lucianox777/Jornada/actions/runs/49716316801), [pré-registro7758938708](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7758938708), [despacho7758988492](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7758988492). SHA científico `8916766339a52a41200a595d501c3db0c95ead13`, runtime `0615e46d639f6d3aea729b9125279c5c1eb14a44`; master protegida permanece2d5e6e8c89f2101e698dd62efbde40cdfa670cd4. CI49713855107/1, schema49713859310, rápidos49713594531 e demais gates aprovados; Diagnostics49715611950 autenticado contra essa CI/SHA. O conserto de orçamento passou antes do confronto.

Artefato **16965741373**, `stock2099-8916766339a52a41200a595d501c3db0c95ead13-49716316801-1`, único membro threshold-contrast.json. SHA-256 do ZIP `f0e555f179d3f74fd998d76f7bb639db19641abd2b9f2ed8a08e0e3bd71b9931`, igual ao metadado autenticado da API; origem/run/attempt/SHA e expiração conferidos. SHA-256 do recibo `e14bfc742bf982f24aecbbfb18334342a65e40d23d0f0b28476aef7257d4a96f`. [Cópia exata, somente agregados](Evidencia_Recibo_Gold_Cpf_2099_20261216.txt), [reconciliação independente](evidence/V9_Gold_Cpf_2099/scientific-reconciliation.json). Não houve nova execução para a conferência.

#38 pai6655a82c…ec68ee, filhoD3 **9757ce36949211b087999b6a2ab7828cf53c78b72fdbfeb6a818cd7b3581f3de**, configuração **9cca4e2ffd5a252e9b11b5577c651aa0c420ef79aba6c0ddfe244bba0907b033**, iguais aos esperados. D3 altera somente UnpublishedTermPolicy para ImputeContextPopulation,20/11.911.337; sem refit/ativação/TEST. O campo legado superior configuration identifica o recibo de parâmetros do pai091f4809…, enquanto experimentalConfigurationSha256 identifica a configuração efetivamente usada; a certificação do pai não é transferida ao filho.

Seed41709, ordemB, uma materialização prospectiva selada antes dos braços; selo **46991bda4e1e129e6d3b0a686a3f94a6e0232367e471c2372e876f54eee95015**. Mesmos pacotes/ordem entre os braços pelo instrumento; sem afirmar igualdade física com a chave/materialização histórica50b3438f… da49612417292. Gabarito fora do processamento. Corpus sem fatos, que não substitui os aceites factuais históricos.

No novo schema, stages.3 significa **braço A:D1–D8**, e stages.4 **braço B:D1–D8+leitor otimizado+hipótese CPF**; ambos executam o regime de publicação4 do Runner. Não são as antigas etapas3/4. Campos experimentKind/historicalReferenceRun herdados não apagam a repetição técnica após falha de preparo nem tornam a run49118902397 a referência deste pareamento. A referência causal é A do próprio job; a49612417292 é contexto histórico.

## Cobertura efetiva e interrupção

A concluiu **16/16 cortes,20.000 bases completas,46.659 versões e38.619 origens**. B concluiu somente **B1,4.864 bases representadas/4.864 versões/4.864 origens**; isso não equivale a4.864 bases completas com todas as versões esperadas. B2 teve submissão HTTP aceita e entrou na observação do Processor; não há recibo de conclusão desse pacote, nem inferência de rollback/publicação a partir de sua ausência.

Falha geral ENGINEERING_CHILD_FAILED em stage-4/cut2/processor, passo48. Logs públicos: entrada nesse trecho04:58:17.5307817UTC, falha05:11:20.5846932UTC, aproximadamente **783,054s** nesse intervalo. O snapshot inFlight com6,827s é o último marco antes da espera, não a duração final do Processor. Não atribuir todo o intervalo a CPU,SQL,scoring ou publicação. O subprocesso de observação terminou com código nãozero; o wrapper não exportou seu código/status/motivo específico.

**Causa raiz indeterminada.** O cliente observe reprova HTTP não200,REJEITADA ouQUARENTENA e pode falhar por transporte/contrato; as evidências públicas não distinguem essas alternativas, erroSQL/guarda,problema de infraestrutura ou degradação. Os logs privados/estado descartados impedem comprovar a transaçãoB2, inclusive seus eventuais efeitos parciais. Não há prova de conflito de âncora; também não há prova suficiente para declarar a ausência dele nesse trecho. ENGINEERING_CHILD_FAILED, por si só, não classifica a raiz como instrumental nem reprova o algoritmo de identidade.

O descarte privado final do workflow **SUCCESS** foi conferido; recursos DEV descartáveis e isolamento externo por construção permanecem. Nenhum modelo,chave,estado individual ou banco foi exportado. A comparação completa e a hipótese CPF ficam **NÃO AVALIADAS**, não aprovadas nem refutadas pelo prefixo.

## Limitações instrumentais demonstradas

1. Os16 diagnósticos A chegaram como DIAGNOSTIC_UNAVAILABLE. Código: o produtor recebeu run_stage4 e gravou Arm4; o leitor recebeu o identificador externo stage3. Contraprova pura com o mesmo diário fechado: esperado3→DIAGNOSTIC_UNAVAILABLE; esperado4→OBSERVED. Isso demonstra o mapeamento incompatível, sem recuperar ou declarar retroativamente OK os diários originais descartados. Os cinco digests/concessões e verificações canônicas dos16 cortes existem; ausência de diário continua lacuna própria.
2. O diário é coletado apenas nas invocações do Runner. Em B2 a falha veio do cliente de observação anterior ao Runner; stdout/stderr foram guardados somente na área privada e eliminados no encerramento. Faltam statusHTTP/entrega/lote,erro estruturado,númeroSQL,guarda,retries e estado transacional sanitizados. Essa lacuna não explica a interrupçãoB2 nem permite dispensar segurança.
3. B1 possui diário OBSERVED/OK/COMMIT_CONFIRMADO. Não estender essa prova aB2 ou aos16 diáriosA ausentes. Não houve falso aceite: a run é FAIL, B incomplete e a comparação não foi produzida.

## Resultados de qualidade preservados

No final de A,INDEFINIDA159/38.619origens(**0,411714%**);46.467/46.659versões resolvidas. TP43.696,FP21,FN3.475; recall43.696/47.171=**92,633186%**; FDR21/43.717=**0,048036%**. Destinos misturados4, bases afetadas8; bases divididas1.069/20.000(**5,345%**),840CPF×semCPF e229semCPF.240envolvemD1,2envolvemD2,sem sobreposiçãoD1/D2;827não envolvem essas criações.

O critério descritivo de pares≤1% foi cumprido nos cortesA com denominador positivo; B1 tem0pares publicados eFDR **não calculável**, não0%. O conjunto experimental não pode ser declarado seguro/aceito: faltaB2–B16 e captura suficiente de guardas. No primário de versão-fonte deA: elegíveis33.959,aceitas33.767,FP14/FDR0,041461%; recall25.687/26.859=95,636472%,propagações6.936separadas. A dependência dinâmica mantém a barreira estatística INDETERMINADA; não é certificação de risco.

A coincidência de agregados finaisA com o antigo braçoD1–D8 não comprova equivalência individual entre execuções/chaves; não foi realizado novo confronto de partições contra os dados históricos descartados.

### Passo CPF e primeiro prefixo comum

B1:567primeiras constituições avaliadas,**0aprovadas/567recusadas** por REGRA_LINKAGE_NAO_APROVADA;0pessoas candidatas/0comparações b1/0comparações vigentes antes da formação do primeiro estoque. As567 seguiram a rota determinística anterior de CPF, não uma criação probabilística por abstenção.0anexações erradas observadas/**0aprovações** não é taxa0% nem prova positiva. A escolha positiva da hipótese com#38 real **ainda não foi demonstrada** neste recibo. Não inferir quantas avaliações/aprovações ocorreram dentro da tentativaB2 sem recibo.

Os cinco digests canônicos de A:B1 eB:B1 coincidem. Só esse prefixo é comparável; nele não houve anexação CPF pela hipótese. Diferença parental B−A=29,491s; janela observada do Processor+30,017s e Runner−0,263s. Não atribuir essa diferença inteira ao CPF ou à otimização: há intervalos de consulta e custos aninhados. Medida interna do passoCPF:11,101s,divididos em carga6,564,leitura3,701,scoring0,029 e revalidação0,807s; subconjunto da janelaProcessor,exclui auditoria e writer da âncora. Não somar novamente. O restante não está causalmente decomposto.

No prefixoB1,duas origens INDEFINIDA/4.864;4.862versões resolvidas,TP/FP/FN0/0/0,sem pares verdadeiros ou publicados. Não existe benefício líquido mensurável de consolidação nesse primeiro pacote nem dado para concluir benefício global pequeno/grande. A simulação da#2099 permanece referência, não critério de aprovação.

### Grupos do braço A no corte final

| Grupo | Bases | Versões | Origens | INDEFINIDA | TP pares versões | FP | FN | Recall | FDR observado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10000 | 23464 | 19357 | 64 | 22204 | 7 | 1769 | 92.620865% | 0.031516% |
| 2 | 10000 | 23195 | 19262 | 95 | 21492 | 8 | 1706 | 92.645918% | 0.037209% |
Pares incidentes entre grupos estão discriminados no recibo; não somar taxas nem duplicar pares cruzados.

### Qualidade por corte concluído — trajetórias B

Pessoas = bases representadas no prefixo; somente o finalA cobre as20.000bases completas. D1/D2 são incidências de bases divididas envolvendo a respectiva criação, não novosCPFs. As categorias sobrepostas não são somadas.

| Braço/corte | Bases | Versões | Origens | INDEFINIDA | TP | FP | FN | Recall pares | FDR pares | Divididas | CPF×semCPF | D1 | D2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A:B1 | 4864 | 4864 | 4864 | 2 | 0 | 0 | 0 | não calculável | não calculável | 0 | 0 | 0 | 0 |
| A:B2 | 7380 | 9587 | 9587 | 10 | 2021 | 0 | 186 | 91.572270% | 0.000000% | 182 | 135 | 11 | 0 |
| A:B3 | 8965 | 14432 | 14432 | 41 | 6182 | 0 | 512 | 92.351359% | 0.000000% | 340 | 257 | 37 | 0 |
| A:B4 | 10000 | 19357 | 19357 | 93 | 12489 | 4 | 1062 | 92.162940% | 0.032018% | 537 | 413 | 65 | 1 |
| A:B5 | 10000 | 20398 | 19357 | 81 | 14833 | 4 | 1216 | 92.423204% | 0.026960% | 537 | 413 | 65 | 1 |
| A:B6 | 10000 | 21377 | 19357 | 77 | 17126 | 4 | 1405 | 92.418110% | 0.023351% | 537 | 413 | 65 | 1 |
| A:B7 | 10000 | 22394 | 19357 | 70 | 19550 | 4 | 1584 | 92.504968% | 0.020456% | 537 | 413 | 65 | 1 |
| A:B8 | 10000 | 23464 | 19357 | 64 | 22204 | 7 | 1769 | 92.620865% | 0.031516% | 537 | 413 | 65 | 1 |
| A:B9 | 14821 | 28285 | 24178 | 92 | 22204 | 10 | 1769 | 92.620865% | 0.045017% | 537 | 413 | 65 | 1 |
| A:B10 | 17387 | 33072 | 28965 | 110 | 24263 | 12 | 1931 | 92.628083% | 0.049434% | 687 | 534 | 109 | 1 |
| A:B11 | 18993 | 37917 | 33810 | 159 | 28361 | 13 | 2294 | 92.516718% | 0.045817% | 874 | 685 | 167 | 1 |
| A:B12 | 20000 | 42726 | 38619 | 218 | 34506 | 13 | 2857 | 92.353398% | 0.037660% | 1069 | 840 | 240 | 2 |
| A:B13 | 20000 | 43723 | 38619 | 195 | 36717 | 17 | 2984 | 92.483817% | 0.046279% | 1069 | 840 | 240 | 2 |
| A:B14 | 20000 | 44676 | 38619 | 179 | 38912 | 21 | 3111 | 92.596911% | 0.053939% | 1069 | 840 | 240 | 2 |
| A:B15 | 20000 | 45676 | 38619 | 169 | 41287 | 21 | 3281 | 92.638216% | 0.050838% | 1069 | 840 | 240 | 2 |
| A:B16 | 20000 | 46659 | 38619 | 159 | 43696 | 21 | 3475 | 92.633186% | 0.048036% | 1069 | 840 | 240 | 2 |
| B:B1 | 4864 | 4864 | 4864 | 2 | 0 | 0 | 0 | não calculável | não calculável | 0 | 0 | 0 | 0 |

## Custos por fase e recursos

Intervalos parentais em segundos; publicação interna é callback dentro do Runner, e não parcela adicional. Os demais tempos, inclusiveHTTP/autorização/observadores/avaliação/recibos, continuam integrais no anexo e foram reconciliados com o total de cada corte. “Processor” é janela observada pelo cliente, não tempo interno exclusivo.

| Braço/corte | Processor observado | Runner | Publicação interna (aninhada) | Validação pós-publicação | read-gold-open (aninhado) | Parental do corte |
|---|---:|---:|---:|---:|---:|---:|
| A:B1 | 61.338 | 36.459 | 0.247 | 0.807 | 2.602 | 107.355 |
| A:B2 | 61.281 | 54.191 | 1.597 | 1.395 | 8.543 | 128.881 |
| A:B3 | 61.269 | 70.315 | 2.713 | 1.928 | 15.340 | 148.630 |
| A:B4 | 61.262 | 77.935 | 3.200 | 2.557 | 19.559 | 158.685 |
| A:B5 | 31.240 | 42.320 | 3.667 | 2.527 | 0.696 | 93.713 |
| A:B6 | 31.223 | 43.346 | 3.746 | 2.716 | 0.578 | 95.331 |
| A:B7 | 31.220 | 44.979 | 3.798 | 2.861 | 0.648 | 97.266 |
| A:B8 | 31.244 | 44.007 | 3.843 | 3.098 | 0.622 | 96.846 |
| A:B9 | 61.241 | 93.082 | 4.100 | 4.082 | 21.532 | 180.166 |
| A:B10 | 61.285 | 141.644 | 5.348 | 4.643 | 40.162 | 233.436 |
| A:B11 | 61.261 | 147.641 | 6.440 | 5.491 | 54.834 | 242.810 |
| A:B12 | 61.270 | 177.240 | 7.136 | 5.898 | 68.461 | 275.148 |
| A:B13 | 31.229 | 83.834 | 7.538 | 5.894 | 5.641 | 153.187 |
| A:B14 | 15.197 | 82.594 | 7.923 | 6.292 | 4.712 | 136.249 |
| A:B15 | 31.219 | 80.683 | 7.553 | 6.480 | 4.670 | 150.622 |
| A:B16 | 31.255 | 83.549 | 8.020 | 6.757 | 4.993 | 153.831 |
| B:B1 | 91.356 | 36.197 | 0.212 | 0.836 | 2.555 | 136.846 |

A acumulou2.452,157s parentais nos16cortes; read-gold-open253,593s. Esse braço manteve a otimização OFF; a redução frente aos371,077s históricos não demonstra efeito do hint. B só medeB1 (abertura2,555s); não há evidência física da otimização no estoque20k nem de seu efeito isolado. O perfil local enviesado já registrado permanece diagnóstico próprio, sem atribuição à causa histórica inteira.

A: picoRSS agregado11.346.518.016bytes,disco usado71.414.333.440bytes. B: último recibo progressivo até entradaB2,picoRSS5.744.930.816/disco69.101.576.192bytes; não cobre o intervalo posterior de13min da falha e não é pico completo do braço. São somaRSS do host/uso total do volume,não memória exclusivaSQL ou disco novo produzido. Não extrapolar para40k/100k ou produção.

## Orçamento e disposição

Job04:12:28→05:11:24UTC em16/12: **3.536s=58min56s A**. Instrumento elapsed3.533,620s tem escopo temporal distinto,não somar. Inclui preparo,referência inteira,prefixoB,falha,upload e limpeza. Somado ao preparo anterior35s: **3.571s A nesta frente**,sem devolver consumo. ConhecidoAglobal**130.172s**; saldo conservador de48h**42.628s=11h50min28s**,antes de quaisquer compromissos não vinculados. Da provisão14.040s,10.504s não consumidos ficam liberados; nenhuma ampliação,reset ou realocação.

B conhecido no corte anterior:232.717s (38runs da branch+cincoDiagnostics vinculados,globalparcial); nenhum novo gate foi iniciado durante a medição. Custos automáticos documentais posteriores serão debitados separadamente. Engenharia local não é convertida em horas-runner. Previsão210,201min não foi validada para o contraste completo; terminar antes dela por falha não constitui ganho de desempenho ou suficiência para as escalas seguintes.

## Recomendação e ponto de parada

Manter as duas chaves da#2099 desligadas por padrão e PR#2100 **sem merge**. Não há base para adotar/rejeitar a hipótese pelo efeito líquido: sóA completo/B1 e a falhaB2 estão demonstrados. Preservar esses dados, a falha35s anterior e os aceitesD1–D8; não repetir a referência ou o20k automaticamente.

Antes de qualquer nova campanha, a menor próxima frente proposta é capturar códigos sanitizados do cliente/Processor em todas as saídas,estado/retries do lote,númeroSQL/guarda e transação,antes do descarte; separar identificador do braço e modo de publicação no diário,sem aceitar divergência de origem. Ensaiar sem#38 em engenharia para distinguir guarda/contrato de bloqueio/performance. Essa observabilidade deve preceder eventual prova física específica autorizada; não mudarCPF,modelo,piso,margem,completude ou referência para fazer o processo passar.

A causaB2 não está identificada,portanto a condição de repetir por falha técnica diagnosticada/corrigida não está satisfeita. **Relatar nas#2099/#1851 e parar paraPO**,conforme o mandato. Decisões em lote: se autoriza a próxima investigação dirigida e eventual desenho/custo de prova após ela; destino da hipótese só depois de evidência suficiente. #1931 segue aberta e transferida;#409/#1851 continuam abertas. Nenhum encerramento§6,merge,ativaçãoHML/PROD ou outra escala. TEST lacrado; JornadaLocal,NAS,IBGE e #38 preservados.
