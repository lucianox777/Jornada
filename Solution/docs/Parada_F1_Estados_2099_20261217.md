# F1 após D7 — cobertura de estados reprovada, 17/12/2026

## Autoridade e estado

Aplicação do item4 da continuidade do PO17/12: falha sem causa demonstrada, guarda reservada ou divergência de equivalência exige parar e relatar. Não iniciar repetição apenas para obter informação perdida. F1/V10 suspensos nesta frente; nenhum aceite novo, modelo/política/guarda/critério alterado. [Decisão e correção D7](Correcao_Observador_D7_F1_V10_2099_20261217.md) permanecem integradas e não são revertidas por esta ocorrência.

## Evidências autenticadas

Run [50130071453/1](https://github.com/lucianox777/Jornada/actions/runs/50130071453), SHA `2abe208e8cb47a5652fdc1dc81073fbba577e317`, job154574704982,18:46:44–19:02:50UTC,966sA. Artefato17151898918, origem/run/attempt/SHA conferidos; ZIPsha256 `1eb3a93fac48e9840d942bd967224d1c943006700251461596891b995b3968e4`. [Recibo original](evidence/V9_Gold_Cpf_2099/f1-50130071453-failed.md): functional1kPassed=false,integralAcceptanceEvaluated=false,sem runnerDiagnostic. Foi publicado apenas esse artefato agregado.

A primeira base limpa concluiu. Na segunda, a ação «Processar, publicar e medir oito pacotes na fila incremental» falhou após301,424s,com a linha pública **STATE_CUT_COVERAGE** às19:02:46.1197675UTC. Comparação das duas bases e controles posteriores não alcançados. HTTP inicial,Apoio inicial,compilação,custódia,isolamento e limpeza aprovados. Não substituir essas provas pelo aceite global nem atribuir sucesso aos controles posteriores não executados.

O código exato tem essa mensagem somente em v9-e2e-1k-progressive-states.py:64. No caminho funcional incremental, first_states é um dicionário desde o início: antes de cada corte a condição não exige presença das duas classes; no corte8,após drain com retornozero e consulta de recibo válida,o caller invoca measure(...,'after'). Portanto a recusa nesta execução é a cobertura final,que exige **INDEFINIDA e REFERENCIA simultaneamente**. A conferência de projeções e do censo de origens antecede essa recusa; a conferência HTTP final de estados/transições a sucede e não foi completada.

Classificação comprovada: **cobertura funcional reprovada**. A causa operacional da ausência de pelo menos uma dessas classes **não está demonstrada**. As contagens finais/linhas individuais não foram exportadas e o estado privado foi descartado; não afirmar que faltou especificamente INDEFINIDA,nem presumir que D1–D8 legitimamente resolveram tudo. Também não há evidência para atribuir falha ao modelo,infraestrutura ou observador D7. As verificações D7 estão no caminho concluído da primeira base; os recibos privados por origem não foram publicados individualmente. A recusa histórica50057629311 tinha outra causa demonstrada e não é reescrita.

## Limites e encaminhamento

Não houve recibo de reprodutibilidade concluído ou aceite F1. Não relaxar STATE_CUT_COVERAGE,não remover estado/transição,não alterar massa/modelo/política e não fabricar diagnóstico. Ausência de runnerDiagnostic não demonstra ausência de efeitos; descarte não prova rollback. Preservar todos os FAILs, a correção D7 e os aceites anteriores nos seus SHAs.

Pendência específica: obter evidência dos estados efetivos no corte final e confrontá-los com o gabarito/regras do perfil adotado, antes de decidir se há defeito funcional ou insuficiência de cenário de cobertura. Como o estado foi descartado e a causa não está demonstrada, nova execução diagnóstica ou eventual adequação de cobertura exige encaminhamento ao PO; não aplicar automaticamente a permissão de repetir após defeito técnico comprovado. V10 aguarda F1 aprovado e admissão própria. Não há proposta de mudar o critério por inferência.

A conhecido144400s(40h06min40),com966s debitados nesta tentativa. Reserva7200 encerrada; liberar somente6234s não consumidos. B375080s antes dos gates deste fechamento documental,a reconciliar no checkpoint por inventário parcial/paginado/deduplicado,sem reinício de contadores. Contexto histórico48h:28400s restantes,sem nova reserva ou realocação. #2099/#1851abertas,#1931comescala suspensa; TESTlacrado,#38/filhoD3/configuração/JornadaLocal/NAS/IBGE preservados,chavesOFF,sem20k/escala/HML/PROD/ativação.
