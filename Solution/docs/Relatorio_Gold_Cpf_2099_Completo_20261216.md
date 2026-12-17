# #2099 — confronto 20k completo e adoção DEV, 16/12/2026

**MEDIDO/RECONCILIADO:** run [49837930800/1](https://github.com/lucianox777/Jornada/actions/runs/49837930800), SHA `260d8bed7159366530ad2a00c867b202030ee53b`, runtime `280ab167552de8d130b0ff411966f5fbe397317b`. **DECIDIDO pelo PO:** adotar a hipótese/otimização em perfil DEV opt-in com grant e tentativa descartável, chaves OFF no código. Não é ativação institucional, certificação estatística ou aceite E2E da master atual. Integração e novo F1/V10 dependem dos passos autorizados abaixo.

## Origem e autenticação

Artefato **17027776508**, `stock2099-260d8bed7159366530ad2a00c867b202030ee53b-49837930800-1`; origem, run, attempt, SHA, branch e não expiração conferidos pela API oficial. SHA-256 do ZIP `561c294c22cb12d822abce408a9e2b89afb60c210575223bd596cd20f5ee8b70`. Único membro `threshold-contrast.json`, SHA-256 `9fe7b34353f921e0a26c59578c78eb92da9c6808bb2197959593311584c25eb7`. [Recibo agregado original](Evidencia_Recibo_Gold_Cpf_2099_Completo_20261216.txt) preservado sem edição; [reconciliação independente](evidence/V9_Gold_Cpf_2099/completed-20k-reconciliation.json).

Dois braços completos, 16 cortes cada, mesma materialização/ordem e gabarito selados, seed41709, dois grupos de10.000 bases: **20.000 bases/46.659 versões/38.619 origens por braço**, sem somar A+B como40k pessoas. 32diários,160digests e consumo das concessões conferidos; primeiro corte tem cinco digests iguais. Custódia oficial, preparação, upload e descarte finais SUCCESS. Nenhum modelo/chave/dado privado foi recuperado localmente; somente agregado público. #38/filhoD3/configuração preservados, TEST não aberto.

## Qualidade e segurança no universo comum

| Indicador | A: D1–D8 | B: D1–D8 + leitura/CPF |
|---|---:|---:|
| Bases divididas /20.000 | 1069 | 266 |
| CPF×semCPF | 840 | 37 |
| SemCPF | 229 | 229 |
| Envolvendo D1 / D2 (não somar categorias sobrepostas) | 240 / 2 | 74 / 2 |
| INDEFINIDA /38.619 origens | 159 | 45 |
| TP / FP / FN por pares de versões | 43696 / 21 / 3475 | 45983 / 24 / 1188 |
| Recall, denominador47.171 pares verdadeiros | 92.633186% | 97.481503% |
| FDR observado, FP/(TP+FP) | 21/43717 = 0.048036% | 24/46007 = 0.052166% |
| Destinos misturados / bases afetadas | 4 / 8 | 5 / 10 |

Barreira por pares PASS nos dois braços; zero erros de contrato e guardas de resolução disparadas no recibo. A trajetória é dependente: os limites estatísticos da fonte elegível continuam INDETERMINADOS por desenho, sem certificação transferida do calibrador. Denominadores elegíveis/propagações por grupo/corte permanecem separados no original e na reconciliação; não excluir retroativamente versões ou somar propagação à régua primária.

**CPF:** 3284 avaliações,809 aprovações: **808 corretas/puras e1 incorreta/pura,0 mistas** no instante da decisão;2475 recusas. A incorreta ocorreu em **B9**, a única aprovação desse corte entre621avaliações. O gabarito independente classificou o destino como puro de outra base, portanto é erro de identidade apesar de passar a regra congelada; não é autorização para ocultá-lo. Taxa descritiva1/809=0,123609% entre aprovações, não FDR por pares nem certificação. O estado final tem FP21→24 e destinos misturados4→5/bases8→10; agregados não permitem atribuir individualmente todos esses efeitos à única âncora errada. Os nomes/CPF, escore individual e composição da evidência não estão no agregado, e o material privado foi descartado: não inventar a causa específica. O PO tornou essa ocorrência informativa, não parada.

**Empates:** a conferência pública anterior cobriu147avaliações,26aprovações,doisBestempatados ambos recusados; B3/Second comBestúnico foi aceito peloPO. Comparador de engenharia permanente por conjunto completo, com negativaBestaprovado entre pessoas distintas e controleSecondbenigno. O agregado desta campanha não inclui censo dos LogOdds/rótulos individuais por CPF: **frequência real de empateBest não mensurada neste recibo**, não declarar zero a partir de totais. As guardas de margem/scorer permanecem intactas; isso é propriedade do algoritmo, não medição da frequência. Nenhuma nova campanha ou reconstrução privada para preencher a lacuna.

## Desempenho por corte e limites

A soma dos cortesparentais passou de2376.514s para2679.365s (**12.744%**); efeito líquido medido, não efeito isolado SQL/CPF. Processor observado712.180→1142.927s; Runner1258.674→1139.526s. JanelaCPF461,797s, subconjunto doProcessor que exclui outras operações; não somá-la novamente ao total. Os marcos observados incluem polling/transporte, não são CPU ou tempo interno exclusivo.

Nenhum corte com Processor>1.200s; observador3600s igual nos dois braços, job330min. Isso não demonstra capacidade70k/100k. No grupo1, janelaCPF/avaliação cresce B2→B4 de136,09→223,75ms; no grupo2, B9→B12 de106,04→268,68ms. O estoque cresce e o custo por avaliação também: limitação conhecida, transferida para#1931 com escala suspensa; não alterar parâmetros/guardas para obter tempo menor. A causa histórica da interrupçãoB9 da49739036523 continua indeterminada; concluir esta run não a explica retroativamente.

| Corte | Total A/B (s) | Processor A/B (s) | Runner A/B (s) | CPF avaliações/aprovações/erradas em B | CPF (s) |
|---|---:|---:|---:|---:|---:|
| 1 | 104.784 / 104.937 | 61.305 / 61.320 | 34.811 / 34.670 | 567 / 0 / 0 | 4.292 |
| 2 | 126.775 / 189.647 | 61.233 / 121.392 | 52.453 / 54.820 | 443 / 132 / 0 | 60.287 |
| 3 | 145.033 / 204.746 | 61.249 / 121.338 | 67.523 / 66.756 | 303 / 116 / 0 | 50.544 |
| 4 | 156.641 / 214.173 | 61.294 / 121.461 | 76.377 / 73.795 | 272 / 150 / 0 | 60.859 |
| 5 | 92.571 / 90.796 | 31.218 / 31.265 | 41.505 / 40.152 | 0 / 0 / 0 | 0.000 |
| 6 | 93.334 / 91.545 | 31.237 / 31.236 | 42.192 / 40.850 | 0 / 0 / 0 | 0.000 |
| 7 | 94.582 / 75.328 | 31.282 / 15.194 | 42.943 / 40.035 | 0 / 0 / 0 | 0.000 |
| 8 | 94.857 / 92.124 | 31.209 / 31.224 | 42.818 / 40.520 | 0 / 0 / 0 | 0.000 |
| 9 | 174.813 / 231.758 | 61.253 / 121.368 | 88.317 / 85.688 | 621 / 1 / 1 | 65.853 |
| 10 | 233.596 / 256.236 | 61.234 / 121.344 | 143.184 / 106.114 | 439 / 120 / 0 | 72.420 |
| 11 | 234.990 / 281.010 | 61.305 / 151.382 | 141.406 / 98.198 | 369 / 144 / 0 | 75.000 |
| 12 | 268.987 / 319.382 | 61.276 / 121.398 | 172.787 / 164.301 | 270 / 146 / 0 | 72.542 |
| 13 | 130.027 / 122.590 | 15.305 / 15.207 | 78.828 / 73.422 | 0 / 0 / 0 | 0.000 |
| 14 | 129.305 / 124.288 | 15.177 / 15.182 | 77.941 / 73.540 | 0 / 0 / 0 | 0.000 |
| 15 | 149.305 / 140.185 | 35.361 / 31.396 | 76.831 / 73.244 | 0 / 0 / 0 | 0.000 |
| 16 | 146.914 / 140.620 | 31.243 / 31.222 | 78.758 / 73.420 | 0 / 0 / 0 | 0.000 |

Todas as fases parentais, marcos internos Processor, censos, métricas e recursos por grupo/corte constam do recibo/reconciliação; intervalos compartilhados e esperas não são somados como CPU exclusiva. B2–B4 eB9–B12 acima expostos, inclusive pioras. A leitura Gold otimizada permanece parte do pacote; A×B não isola seu efeito doCPF.

## Consumo e decisão de continuidade

Job15:50:23→17:17:12UTC: **5209s=1h26min49s A**, incluindo preparo/upload/descarte. Relógio interno5208,072s, escopo próximo, não débito adicional. A conhecido anterior136.801s +5.209s = **142.010s (39h26min50s)**; frente#2099 10.200+5.209=15.409s. Reserva19.800s: liberar somente14.591s não usados. B conhecido245.856s antes dos gates documentais/adotivos seguintes, inventário global parcial. D6 sem tetoA/B nesta frente,≤6h/job, consumo registrado; nenhum outro teste científico nesta análise.

**DECIDIDO pelo PO16/12:** adoção somente em perfilDEV aceito, opt-in/grant/tentativa descartável, chavesOFF por padrão. Antes do merge#2100: excluir da amostra de verdade a proveniência de toda âncora escolhida pelo modelo (inclusive vínculos posteriores), sem recalibrar; comparador por conjunto/guardaBest permanente; documentação e gates verdes. Depois: pós-merge/Diagnostics e novoF1+V10 seed355 no mesmoSHA da master, com previsão antes dos despachos e perfilDEVcompleto, pela custódia oficial. Somente ambosPASS permitem E2E_INTEGRAL_PASS_DEV daqueleSHA e fechamentos#2099/#1851. #1931 segue aberta, escala70k/100k suspensa. Informar#1584/#1488/#539/#1972/#409/#31 sem fechar esses escopos. Não há ainda novo aceiteE2E ou ativação.
