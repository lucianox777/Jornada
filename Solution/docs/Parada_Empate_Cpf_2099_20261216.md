# #2099 — parada por empate com âncora CPF aprovada, 16/12/2026

**PARADO POR DETERMINAÇÃO DO PO. Nenhum novo 20k despachado, nenhum merge ou ativação.** Fonte: mensagem do PO nesta sessão — nas três avaliações com troca de papel, confirmar mesma pessoa ou recusa; empate entre pessoas distintas com âncora CPF aprovada determina parar e relatar. Esta instrução tem precedência sobre a conclusão permissiva da comparação de engenharia do commit d40f0f9ac.

## Resultado conferido individualmente

[Recibo agregado e hashes das evidências privadas preservadas](evidence/V9_Gold_Cpf_2099/engineering-tie-stop.json). Fixture **pública**, seed 31709, 1.000 bases, mesmos ZIPs/ordem selados, referências antes/depois da correção. O #38 privado **não foi carregado nem executado localmente**. As pessoas-base foram conferidas pelo gabarito independente, não inferidas de UUIDs ou de scores arredondados.

| Corte | Papel que mudou | Pessoas-base dos empatados | Resultado efetivo da avaliação CPF | Condição atual do PO |
|---|---|---|---|---|
| B3, avaliação 1 | Second | distintas, cada destino puro com uma base | REGRA_LINKAGE_NAO_APROVADA; recusa | recusa confirmada |
| **B3, avaliação 2** | **Second** | **distintas, cada destino puro com uma base** | **CPF_PRIMEIRA_ANCORA_GOLD_2099; âncora aprovada nos dois lados** | **PARADA** |
| B4, avaliação 3 | Best e Second | mesma pessoa-base, em UUIDs distintos | REGRA_LINKAGE_NAO_APROVADA; recusa | mesma pessoa e recusa confirmadas |

No caso bloqueante, **Best é único e permaneceu o mesmo**, assim como o destino publicado, os scores e a margem. O empate exato está na faixa do **segundo candidato**, entre pessoas-base distintas. Não houve empate em Best nessa aprovação. Não se demonstrou anexação incorreta, mudança de vínculo ou de partição nesse caso. A condição de parada é aplicada mesmo assim, conforme o comando expresso mais recente; não usar estabilidade do vencedor para dispensá-la.

A conferência usa os LogOdds decimais efetivamente utilizados pelo scorer, capturados pelo observador existente em cópias públicas de engenharia, e o mesmo gabarito selado. As quatro trocas de campos correspondem a três avaliações. Não se inferiu identidade de pessoa pelo empate, nem equivalência do empate pela igualdade de posteriores arredondados.

## Regra histórica e precedência desta sessão

A decisão [GOV-V9-PARIDADE-INDEPENDENTE-EMPATE-20261126](Relatorio_V9_Ensaio_10k_20261125.md#decisão-do-po--paridade-independente-invariante-a-empate) permite comparação por faixas de LogOdds exatos em ingestões independentes, mantendo os demais campos estritos. O texto histórico determina escalada para linha empatada **em Best** com destino resolvido. Não apresentar esse texto como se já descrevesse literalmente qualquer empate em Second.

A mensagem atual do PO condiciona o prosseguimento a empatados da mesma pessoa ou recusa, e ordena parada quando pessoas distintas aparecem empatadas com âncora CPF aprovada. Essa condição específica mais ampla é a aplicada ao caso B3/Second. **Não alterar por conta própria regra, desempate, comparador ou modelo para acomodar o achado.** A decisão sobre como tratá-lo volta ao PO, com a distinção acima explícita.

## Evidências preservadas e estado real

Os 160 digests canônicos comparados (80 ON / 80 OFF), os 147 memberships autenticados, as 147 decisões, os 26 acertos observados da fixture, a redução de 147 para 8 auditorias e os tempos medidos permanecem fatos históricos. A conclusão de que esses dados bastavam para admitir o 20k fica **superada/bloqueada** pela condição atual. O campo anterior semanticDifferences=0 descrevia o comparador então aplicado; não comprova conformidade com a regra de parada agora conferida. Não apagar ou reescrever JSONs/recibos para produzir reprovação ou aprovação artificial.

Código preservado na #2100, candidata **d40f0f9ac2574d871ea8fe4f36d02e4c8793c59e**, runtime **280ab167552de8d130b0ff411966f5fbe397317b**. Master **2d5e6e8c8**, sem a hipótese. PR aberta, sem auto-merge; chaves OFF por padrão. A correção de auditoria está IMPLEMENTADA na candidata, a medição é somente engenharia pública, e **não há aceite/admissão científica ou ativação**.

Há também um bloqueio técnico de CI: CI completa 49819155108 e fast 49819082322 falharam no contrato `IntegralDevWorkflowTests.test_only_manual_dispatch_on_a_read_only_hosted_runner`, linha 391. A expectativa literal ainda usa 234 min incondicionais para lower38-20k; o workflow agora reserva 330 min somente para stock2099, conforme autorização. Fast unit-runtime/security-guards e jobs dependentes da CI refletem esse erro. Schema 49819163461 passou. O diagnóstico foi localizado, mas **não corrigido após a ordem de parar**. Nenhum retry de CI ou campanha foi disparado para contorná-lo. Workflows remotos existentes são preservados, sem cancelamento.

## Contabilidade e retomada

Novo consumo científico **A/P5=0**. A conhecido continua 136.801 s (38h00min01s); a previsão 279,278 min e a reserva planejada 330 min não foram executadas/debitadas. B de referência 239.090 s, mais **1.320 s** dos oito runs automáticos da candidata d40, total parcial conhecido **240.410 s (66h46min50s)**. [Inventário deduplicado por run/tentativa](evidence/V9_Gold_Cpf_2099/engineering-stop-budget.json). Todos esses oito runs terminaram. O inventário global permanece parcial: exclui Diagnostics ainda não atribuído e os gates automáticos do posterior commit documental, que devem ser reconciliados na retomada; não confundir esse subtotal com fechamento global de B. Não devolver consumo histórico nem tratar reserva não usada como medição concluída.

Somente documentação e comunicação do bloqueio prosseguem. Sem correção de desempate/política, novo ensaio, nova leitura do #38 ou despacho 20k. #1931/#409 permanecem abertas; aceites D1–D8 e fechamentos anteriores preservados. Reportar na #2099 e #1851 e **aguardar o PO**. TEST lacrado; #38/filho D3/configuração, JornadaLocal/NAS/IBGE intactos.
