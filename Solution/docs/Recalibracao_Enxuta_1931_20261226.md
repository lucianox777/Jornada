# Recalibração enxuta V9 · #1931 · 26/12/2026

> **27/12/2026.** [Encerramento da recalibração sintética](Encerramento_Recalibracao_1931_20261227.md). Documento histórico. Campanha de uso único consumida, vencedor não adotado e TEST lacrado. Sem nova execução.

**GOV-V9-RECALIBRACAO-ENXUTA-1931-20261226 · DECIDIDO pelo PO.** A [amplificação observada](Amplificacao_1931_20261226.md) explica parte da diferença entre os expoentes de FDR. O [braço B](Prior_B_Offline_1931_20261226.md) está encerrado. Não há regra de anexação nova. O mandato substitui o adiamento dos pesos e o lacre do TEST sintético exclusivamente para uma campanha Standard Linear, dentro do escopo abaixo. As demais propostas do [plano](Plano_Recalibracao_V9_1931_20261226.md) continuam sem execução. A decisão de integridade por digest aplica-se aos dados e derivados sintéticos.

## Protocolo autorizado

- Uma execução manual de [Standard Linear](../../.github/workflows/v9-standard-linear-100k.yml) na master protegida e validada. Mantêm-se o [preflight do proprietário](Runbook_Operacao.md#diagnóstico-preparatório), tentativa 1, SQL efêmero isolado, sem banco externo, snapshot IBGE e plano original 13654549483. Registrar controles, SHA e run na [#1931](https://github.com/lucianox777/Jornada/issues/1931).
- A única mudança científica de entrada é escolher `SP_DECADE_TWINS_V1` nas três coortes. Manter a configuração de 100 mil bases por coorte, clean provisório, partições 60/20/20, cap 4, TRAIN seed 42, 324 hipóteses V3/TF4, AUDIT e VALIDATION independente seed 20261112001. A falta de finalistas ou vencedor conserva o tratamento vigente. Só o vencedor congelado segue ao TEST sintético obrigatório de uso único com seed inédita reservada, sem refit ou seleção pelo TEST.
- v9.2.0 com #38 e G4 continua aceito. Não mudar data, prior, parâmetros de decisão, TF, margem, limiares, b1 ou D1–D8. Nenhuma adoção, promoção, campanha incremental, uso real, HML ou produção.
- Na retomada solicitada pelo PO, conferir digests e comparar o #38 congelado nas mesmas amostras, com os mesmos pares, incluindo gêmeos. Publicar FP, FN, FDR, recall, prior, célula pessoa × mãe, nascimento, TF e digest do vencedor. Sem usar os resultados para trocar o vencedor ou reabrir a seleção.

## Implementação e limites

O gerador Parametrized e o kit #409 compilam a mesma atribuição de prenomes por década e de partos gemelares. A transformação usa fluxo aleatório separado e ocorre antes dos cenários CNS e das observações. Mantém a marginal exata dos prenomes, partições individuais e a forma de sorteio materno já usada pelo kit. Não resolve representatividade, independência intrafamiliar nem o perfil de erros real. Não inferir incidência municipal ou certificação populacional.

A escolha padrão continua `demographic-primary`. O workflow passa a mesma entrada às três gerações e à vinculação do plano. Cada leitor confere a seleção externa e o manifesto. O novo perfil registra os digests SINASC e IBGE por período, os insumos-base e o total de partos gemelares. Somente o gabarito recebe `twin_second_ids`, ordenado, com o segundo ID de cada par. O primeiro tem ordinal imediatamente anterior. Não há marcador nos campos de pontuação.

## Provas offline antes do despacho

1. Fontes dos dois geradores, referências e configuração idênticos entre o [SHA do #38](V9_Standard_Linear_100k_Resultado_Run_44970012048.md) e a base 8cdc1cf62. PREPARE histórico indisponível na API. Compilação anterior à alteração contra posterior, na mesma raiz, seed 42 e 100k, quatro arquivos idênticos byte a byte. As 194.167 observações têm SHA-256 `6a2cb2ffd48d14b705faeb14ec4dd517bef94ced730e20a062e0dd5403c832b1`, também [publicado no perfil histórico](Relatorio_V9_GitHub_Standard_100k_Perfil_Gerador_20261109.md). A identidade do ZIP remoto expirado não foi revalidada. O caminho absoluto do insumo de nascimentos entra no manifesto.
2. Perfil novo, 40 mil, seed 41709. Os dois CSVs e a lista de 509 pares reproduzem os três digests usados na #1931. As 88 entradas de cada curva de 10k e 40k do kit coincidiram com a referência. Verificação dos corpora já gerados a partir de Solution com `python3 tools/Homonimos409/verify_calibration_profile.py DIRETORIO_HISTORICO DIRETORIO_DECADAS_40K`.
3. Preparo local de 100k décadas, seed 42, 194.178 observações, 1.170 partos gemelares. SHA-256 de observacoes.csv `dc84b5dd8850da93d250b49b66a0300e227e35a957c45b2dc8c0591c014e980a`. Vinculação do plano com ZIP autenticado `5bdbce7ffd5fed55fc085fde42faf9793cb39e6e79c3db4c69990a818bf330d7` reproduziu 81 opções × 2 variantes × 2 margens. Perfis trocados recusados nos dois sentidos. Preparação não constitui calibração, validação científica ou TEST.
