# #2097 — leitura autorizada do #38 e revisão das prioridades

**ID:** GOV-2097-LEITURA-38-REVISAO-20261214.
**Escopo:** verificação de parâmetros e revisão metodológica, não implementação, campanha, certificação ou alteração de política.
**Base de código conferida:** `c04e819861fe205563969e42445d39975d89d383`.
**Mandato conferido:** #2097 e documento na candidata `ac6d16090536d86d4a735151faafce00bcbd7596` da #2098.

## Autoridade, contexto e precedência

O PO pediu restringir o complemento às limitações que possam alterar a decisão, evitando reabrir a escolha de 20/N sem necessidade. Na mesma conversa autorizou expressamente o acesso ao #38 para verificar a avaliação com os parâmetros efetivos. Esta nota registra essa autorização de leitura e seu uso delimitado. Não registra como aprovadas as recomendações abaixo nem substitui D1–D7.

A leitura foi feita pelo conector GitHub no ambiente temporário de análise do ChatGPT, não por execução do script de custódia em GitHub Actions. Usou somente o artefato de modelo explicitamente identificado pela custódia oficial. Não foram recuperados corpora TRAIN/VALIDATION/TEST, dados de cidadãos, bancos ou estados descartados de campanhas. Nenhuma execução Actions ou SQL, fit, derivação ou alteração de snapshot foi realizada por esta verificação. A permissão de leitura não implica autorização para publicar o arquivo do modelo ou exportar suas tabelas de termos. Somente metadados agregados e conclusões são registrados aqui.

## Procedência autenticada

- Run de custódia: `45731110961/1`, evento pull_request, workflow `jornada-v9-winner38-custody.yml`, SHA `8ba6110edd74ba0844e8339d08a042423cff9bc0`, SUCCESS.
- Artefato: `15076996165`, não expirado na consulta, 2.009.735 bytes.
- SHA-256 do envelope: `2293cfd88020516824079550c17b5d3a9b722413bd4202a9057d9a3975f6b920`.
- Envelope contém somente `winner-original.zip`, 2.009.583 bytes.
- SHA-256 do ZIP original: `24a890243dff4d988515ac17532ee3720bff0c0b01261aa36c9e0d74426d5de7`.
- ZIP original contém somente o JSON operacional, 8.769.194 bytes.
- SHA-256 dos bytes do modelo: `6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee`.

Os três hashes, tamanhos e membros dos ZIPs foram conferidos nos bytes recuperados; referências confrontadas com `v9-winner38-custody.py` e `v9-e2e-1k-winner-pin.py`. Não se afirma execução do loader C# por leitura do JSON.

## Constatações do snapshot autêntico

| Item | Valor confirmado |
|---|---:|
| Limiar de vínculo | 0,95 |
| Margem | 0,5 |
| Posterior mínimo do agrupamento | 0,99 |
| MaximumObservationsPerIdentity | 16 |
| Passes de blocking | 3 |
| Células nominais conjuntas | 81 |
| Unidades TF ativas com peso não nulo | 4 |
| ContextPopulation | 11.911.337 |
| UnpublishedOccurrenceCount | 20 |
| UnpublishedTermPolicy do original | 1, correspondente a AbstainCandidate |

20/11.911.337 = 0,0000016790726347512458. O arquivo contém parâmetros, não as observações e os estados residentes do confronto de 20k. Logo, esta leitura não estima quantas identidades mudariam no pipeline real.

Conferidos `V9FittedSnapshot.cs`, `CompositeNominalTfPreviewV9.cs`, `V9NominalTfUReference.cs` e `SplinkCompatibleTermFrequency.cs`: o ajuste usa peso × ln(U_ref / max(frequência, piso)). Os quatro pesos do snapshot são não nulos. Para a frequência imputada, a aritmética isolada dos quatro ajustes é não neutra; isso não é posterior completo nem decisão de vínculo. Com AbstainCandidate, a comparação elegível sem frequência pode ser excluída antes desse cálculo. Portanto, conservar 20/N não requer escolher outro valor, mas trocar abstenção por pontuação pode modificar o universo de candidatos e decisões. Não se declara calibração transferida, nem se exige recalibração apenas por hipótese nesta nota.

## Revisão do peso das limitações da simulação

Fonte local reaberta: pacote `revisao_simulacao_2097.zip`, transcrição do simulador v2, contraprovas e resultados da revisão anterior. Fonte pública declarada no pacote: comentários `7718150147` e `7718150435` da #2097. Esta revisão não repetiu as 59 configurações nem executou nova coorte com o #38.

1. **Essencial — universo de evidência e completude.** O simulador deve respeitar b1 por pessoa candidata e a completude de todos os membros para criação por grupo. Eliminar comparação não pontuável não pode apagar a existência da candidata. Ausência/abstenção de aresta Silver não demonstra posterior abaixo do piso. No runtime, preservar também a autoridade da origem segura; uma associação probabilística não se torna prova segura automaticamente. São condições já contidas ou preservadas por D1/D2/D4/D7, não novos limiares.
2. **Essencial — agrupador efetivo.** D2 altera o destino dos grupos formados pelo núcleo vigente, não autoriza um agrupador Python mais permissivo. Confirmados 0,99 e cap 16 no snapshot; preservar as demais guardas do núcleo, gestores, direções e ordenação. Um cap ausente no simulador é divergência contratual, mas sua existência não prova impacto quantitativo na massa de 40k.
3. **Decisão final — benefício líquido.** O ganho simulado continua justificando investigação, mas não é previsão do #38. Usar recall/FDR, fragmentação e destinos misturados já previstos, sem equiparar o rótulo majoritário `certa` a identidade pura. Não acrescentar critérios eliminatórios novos sem PO.

A revisão anterior registrou que as duas verificações de completude/b1 não mudaram o cenário-base sem falta de evidência: P0 34,71% de INDEFINIDA versus P2C 0,36%. Na sensibilidade hipotética q=0,27, com essas verificações, P0 43,13% versus P2C 22,16%, recall 43,93% versus 58,59%. O benefício permaneceu positivo no modelo simplificado, embora menor. q=0,27 não foi medido no Jornada, a atribuição aleatória de falta de evidência muda com a trajetória, e outros desvios permanecem. Não extrapolar esses números para a campanha real.

**Secundário para esta decisão:** refazer a varredura inteira, calibrar outro 20/N, escolher outro limiar/cap, renomear todos os indicadores ou exigir transferir os percentuais do simulador. Essas tarefas não são recomendadas como novos bloqueios. D3 deve ser conferido no núcleo: comparações anteriormente pontuáveis preservadas quando só muda a política de não publicados, novas comparações identificadas separadamente, sem prometer que todas manterão a decisão final porque o universo pode mudar.

## Encaminhamento proposto, ainda não aprovado

Manter D1–D7 e o experimento pareado autorizado. Acrescentar somente contraprovas dirigidas de evidência/completude e prova de reutilização do agrupador real; integrar a conferência de D3/D7 e os contadores diferenciais à preparação/recibo já previstos. Não exigir um simulador completo novo nem campanha adicional para corrigir a documentação da simulação.

Não afirmar que resultados do modelo simplificado são medição do #38. Para medir efeito operacional serão necessárias a massa e a trajetória do experimento já autorizado, com snapshot original preservado e derivado D3 separado.

## Estado documental

Esta nota está versionada em referência documental de preservação, sem tocar na branch ativa do Codex e sem PR de implementação paralela. Sua absorção na #2098 e sincronização do Índice de Decisões Vigentes/Registro Consolidado devem acompanhar a integração protegida daquela frente, respeitando a proibição de merge prematuro. A verificação de leitura não declara concluída a implementação nem a documentação global da campanha. Referências: #2097, #2098, #1851; GOV-DOC-01.
