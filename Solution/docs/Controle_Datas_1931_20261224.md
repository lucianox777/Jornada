# #1931 · Controle de 24/12/2026 e granularidade da data

**Medido e conferido.** [Controle 51464629765/1](https://github.com/lucianox777/Jornada/actions/runs/51464629765), artefato 17731597889, ZIP SHA-256 `a5441d357a3952c550ed48c7346e2f1795d425f14757709e1dfd9b9c3f548140`. [Referência 50820059622/1](https://github.com/lucianox777/Jornada/actions/runs/50820059622), 17464688788, `7c6c363b49ded9fcb257d523bfd3b6446e16e6f8a7e47b307a3ee2468f54f829`. Conferidos repositório, workflow manual, checkout master, run, tentativa, SHA, digest da API, ZIP, recibo e pins. Os 32 objetos versionPairs coincidem integralmente corte a corte. No corte 32, 40.000 bases, 93.402 versões, 91.894 TP, 179 FP em 92.073 pares previstos (FDR 0,1944%), 2.354 FN em 94.248 verdadeiros (recall 97,50%), 528 bases divididas e 67 fundidas em 31 destinos. Sem certificação populacional.

## O que o Runner decidiu

Somando eventos, inclusive reavaliações, houve 71.255 avaliações Gold, 172.326 candidaturas e 217.581 comparações. Os 32.278 vínculos verdadeiros exigem destino puro da mesma base. Entre 47 falsos há 20 em destino misto. Dos não vínculos, 287 tinham a contraparte candidata e 38.643 não a tinham. A primeira âncora CPF é uma série separada (6.519 avaliações, 1.588 anexações corretas e 5 erradas). Silver é comparação auxiliar das mesmas 71.255 avaliações (936 vínculos verdadeiros, zero falsos). Nenhuma dessas séries se soma aos FP de pares.

| Recorte das decisões do Runner | Falsas | Verdadeiras |
|---|---:|---:|
| Data igual |10|29.568|
| Parcial, pelo menos um componente igual |17|2.180|
| Nenhum componente igual |20|4|
| Ausente |0|526|
| Nome exato completo |25|29.090|
| Mãe ausente |25|2.802|
| Mãe exata completa |17|24.165|
| Prenome ≥1% |21|3.472|
| Sobrenome ≥1% |37|11.210|
| ≥10 candidatos |21|1.624|
| Margem ≥1 |38|12.936|
| Sem segundo candidato |9|19.333|
| LogOdds de ln(19) a antes de ln(99) |21|85|
| LogOdds ≥ln(99) |26|32.193|

São distribuições marginais sobrepostas. A máscara 0 significa nenhum componente igual, 1–6 acordo parcial, 7 igualdade e −1 ausência. O veto estático segue a máscara original, inclusive inversão de dia/mês com ano diferente se nenhum componente coincide. O kit #409 distingue essa inversão como parcial por decisão do PO.

## Contrastes estáticos e exposição no corte 32

| Intervenção simulada | Falsos evitados | Verdadeiros perdidos | Novos falsos | Novos verdadeiros | Trocas de vencedor / vínculo | Episódios deslocados / FP expostos |
|---|---:|---:|---:|---:|---:|---:|
| Sem TF pessoa |13|90|0|1|246 / 6|10 / 46|
| Sem TF mãe |0|58|14|22|130 / 21|0 / 0|
| Sem ambos |9|147|0|14|332 / 22|8 / 39|
| Veto à máscara 0 |20|4|0|0|845 / 0|14 / 64|
| Prior ilustrativo por n |10|8|5|18|0 / 0|14 / 53|

As cinco primeiras colunas numéricas contam avaliações do Runner. Troca exige dois vencedores ou dois vínculos diferentes. O veto ainda remove 680 vencedores sem substituto. No CPF, o prior evitaria dois falsos e perderia um verdadeiro. Sem TF pessoa, mãe ou ambos perderia respectivamente 2, 4 ou 7 verdadeiros. O veto não muda o saldo CPF.

A última coluna mede o estoque conjunto. Cada episódio é uma dupla de bases em um destino e entra uma vez se **todos** os vínculos iniciadores saírem do destino na simulação. Dos 42 episódios, 37 probabilísticos sustentam 160 FP e cinco CPF sustentam 19. Para o prior, a exposição se reparte em 12/43 probabilísticos e 2/10 CPF. As outras exposições são probabilísticas. Os 64 FP expostos ao veto representam 35,8% de 179. Não são 64 prevenções demonstradas. Não há cascata, nem soma das exposições de diferentes alternativas.

## Interpretação e recomendação

O [adaptador V9](../src/Jornada.Linkage.Parameters.Worker/V9FellegiSunterAdaptiveCalibrationAdapter.cs#L426) habilita BirthSingleEvidenceScoring. BirthCounts exclui ausências e agrupa todo desacordo antes de estimar os dois pares m/u EXACT e DIFF. O [comparador](../src/Jornada.Linkage.Core/FellegiSunterScoring.cs#L352) aplica essa mesma partição e neutraliza a ausência. Logo há dois níveis ajustados e três efeitos, com o mesmo m/u para parcial e total. O suporte a outros contratos no Core não os ativa no #38. O recibo confirma uma única faixa negativa −6 para os 37 falsos e 2.184 verdadeiros divergentes. O rótulo instrumental COMPONENTS, isoladamente, não identifica o contrato.

A data é a alavanca mais seletiva observada. O prior melhora o saldo líquido do Runner em cinco falsos a menos e dez verdadeiros a mais, com novos erros. Retirar TF sacrifica mais verdadeiros. Recomenda-se medir primeiro a distribuição de divergências entre versões com CPF confiável (#409) e só em estudo futuro autorizado comparar granularidade de data e veto com validação independente. A distribuição sintética pode subestimar erros reais e os pares com CPF não representam automaticamente os sem CPF. Nenhuma adoção ou recalibração.

## GOV-V9-DECISOES-DECADAS-1931-20261224

**Decidido pelo PO em 24/12 · implementado no instrumento.** A [primeira tentativa décadas](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8024541826) no mesmo SHA dc57f5654 do controle parou com 2 FP em 2 previstos e zero TP. O recibo não marcou gêmeos. A reprodução compara o novo corte, sem retroatribuir parentesco a um ZIP anônimo. A regra anterior não tem denominador mínimo. Proposta sem vigência para discussão futura de iniciar a parada com 100 previstos (um erro equivale a 1 p.p.), preservando alertas anteriores. Isso atrasaria a proteção e não confere precisão estatística.

Apenas no despacho décadas seguinte (workflow integral número 86, tentativa 1, master protegida, custódia DEV e entradas admitidas), a parada por FDR de pares fica observacional. O mesmo numerador, denominador e PASS, FAIL ou NAO_CALCULAVEL ficam no recibo, com indicação explícita de observação. Um FAIL continua FAIL. Aplicação normal no controle, perfil DEV, outros modos, tentativas e números. Precedência restrita sobre o [pré-registro anterior](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8013116759). Nenhuma outra guarda dispensada. Não repetir controle. Sem adoção, calibração, mudança de política, 100k incremental ou abertura de TEST.

Gêmeos são pares definidos pelo gerador antes das decisões. O avaliador confere um arquivo auxiliar determinístico de 509 duplas disjuntas (SHA-256 `b19aba11c69ab9728e3934cb85f556d5ef9481aacbba7613c0ece110bfc26a70`), alheio à ingestão e ao escore. Conferidos os quatro digests lógicos anteriores. Em fusion1931.twins, activeFP e activeEpisodes são estoque, firstSeenFP e started são entradas. cumulativeDistinctFP conta pares de versões distintos já observados e cumulativeEpisodes soma aberturas, inclusive reabertura após retirada. Não somar estoques. Uma terceira base em destino misto não vira gêmea por associação.

**Admissão.** Mesmo perfil da v9.1.0, seed 41709, ordem B, 93.421 versões em 32 entregas. Conferir primeiro FUSION1931_V2 e DECISIONS_1931_V1 no corte 1, incluindo margem, escore e candidatos. Manter todos os contrastes, a composição de cada grupo e o teto do job. A exceção de retenção da [#2124](Decisao_GOV_V9_Custodia_Vencedor38_20261125.md#guarda-em-dev) é implementada nas duas modalidades instrumentadas. A primeira tentativa, o controle e os recibos anteriores são imutáveis.

Mantida a previsão central anterior de 240,4 min, inclusive a sensibilidade de 43 min ao volume de candidatos. Acrescentar 4 min para guarda. Medição local indicativa em 8.000 registros artificiais com quatro candidatos, gzip e reconciliação das três rotas, cerca de 0,36 s e 0,52 MB. Para os 237.483 registros do controle a extrapolação mecânica é de 11 s, sem capturar variação do runner, serialização da sonda e envio. Com 25% de margem e 15 min de encerramento, 320,5 min, reserva 330. O controle levou 218 min, acima da estimativa central. Se esse excesso se acumular integralmente com os 43 min e a guarda, o trabalho chegaria a 265 min e consumiria parte da margem. Não há garantia de conclusão. Manter fechamento seguro, sem ampliar tempo nem reduzir cobertura.

**Prova local.** A sonda conferiu a fixture pública eb07231b contra o cálculo canônico, incluindo replay Silver e CPF. A projeção de guarda serializa cópias posteriores às verificações e confere os três conjuntos de indicadores a partir do pacote descomprimido. Controle negativo de adulteração, exclusão de campos extras, escopo exclusivo e numerador de gêmeos exercitados. O contrato fechado do workflow detectou a nova etapa de upload e passou a testar o caminho e as condições exatas nas três opções de perfil, inclusive em falha.
