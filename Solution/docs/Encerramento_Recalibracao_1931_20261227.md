# V9 · Encerramento da recalibração sintética · 23 a 27/12/2026

> **PO 27/12/2026.** [Triagem das 19 PRs e fonte permanente do #38](Triagem_PRs_1931_20261227.md). Decisão posterior do PO. Encerrar #1941 e #1942 preservando as branches e o escopo residual na #2136. Mantida a decisão de modelo abaixo.

**GOV-V9-ENCERRAMENTO-1931-20261227 · DECIDIDO pelo PO em 27/12.** O vencedor `ed31e7a9` não será adotado. Permanece em DEV a [v9.2.0](https://github.com/lucianox777/Jornada/releases/tag/v9.2.0) com #38 e G4. Encerra-se a recalibração sintética até haver evidência real. A próxima entrega é o [pedido de medição agregada da #409](Dossie_Medicao_409_20261227.md). O pedido não autoriza acesso nem reabre a calibração.

**Precedência.** A [autorização específica de 26/12](Recalibracao_Enxuta_1931_20261226.md) esgotou-se na campanha 52016567351/1. O [plano anterior](Plano_Recalibracao_V9_1931_20261226.md) fica como registro das alternativas estudadas. O braço B continua encerrado. TEST lacrado, sem nova seleção ou execução. Preservados o #38, o filho D3, os corpora, a configuração e os parâmetros. Nenhuma ativação HML ou PROD.

## Por que manter o perfil aceito

Na [comparação pareada](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8120265570), o modelo novo evitou 21 falsos vínculos no TEST. **Dezoito eram entre gêmeos**, problema que o G4 já aborda. Entre pessoas sem gêmeo, os FP caíram de 5 para 2 ao custo líquido de 324 TP. O PO considerou que o calibrador, sem conhecer G4, tornou o modelo mais restritivo para todos ao tratar as confusões entre irmãos. Essa leitura é compatível com o aumento dos conflitos de 388 para 604. A comparação não isolou causas por peso nem verificou se G4 impediria exatamente os mesmos 18 vínculos.

[Campanha sintética](https://github.com/lucianox777/Jornada/actions/runs/52016567351) no SHA `9847b61feb6b0dcb3505ff9f0b38ddff593bd5fe`, 100 mil bases por coorte, décadas e gêmeos, erros `clean`, 324 hipóteses, três finalistas e um vencedor no TEST de uso único. SHA-256 do vencedor não adotado — `ed31e7a939ec4aa80affcd3677e02b46f3cd7b91b29528c5d378e3f727c421e1`.

| Amostra e elegíveis | Snapshot | TP | FP | FN | FDR | Recall |
|---|---|---:|---:|---:|---:|---:|
| VALIDATION · 25.648 | #38 | 24.712 | 32 | 936 | 0,1293% | 96,3506% |
| VALIDATION · 25.648 | ed31e7a9 | 24.395 | 7 | 1.253 | 0,0287% | 95,1146% |
| TEST · 25.845 | #38 | 25.063 | 24 | 782 | 0,0957% | 96,9743% |
| TEST · 25.845 | ed31e7a9 | 24.738 | 3 | 1.107 | 0,0121% | 95,7168% |

**MEDIDO por observação-fonte no calibrador.** Mesmos pares em cada amostra, #38 original sem D3, ambos sem G4. Recall usa as fontes sem CPF com contraparte verdadeira sem CPF em outro gestor antes do blocking. FDR usa FP/(TP + FP), incluindo atribuições erradas sem contraparte. No TEST perderam-se 343 TP e recuperaram-se 18, saldo de −325, dos quais −1 entre pessoas com gêmeo. Esses resultados não medem a cascata do perfil incremental.

## O que os experimentos mostraram

As medidas de pares abaixo contam pares de versões no estoque, salvo indicação de outra unidade.

| Investigação | Resultado e encaminhamento |
|---|---|
| [Gerador de décadas e gêmeos](https://github.com/lucianox777/Jornada/issues/409#issuecomment-8011863087) · 23–24/12 | Prenomes por década com marginal municipal preservada e pares de irmãos com data, mãe e sobrenomes comuns. Em 40k, a faixa de pares com mesmo prenome e ano passou de 57.830–57.839 para 77.940–77.949. [Sem G4](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8038298833), 1.260 FP em décadas contra 179 no controle. Dos 1.260, 925 eram entre gêmeos. O contraste muda dois fatores juntos. |
| [G4 com cascata](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8067899306) · 24–25/12 | Em décadas, 1.260 → 452 FP, dos quais 925 → 119 entre gêmeos. Recall 97,31% → 97,25%, pendências 235 → 356. No controle, 179 FP em ambos e mais quatro TP. **Adotado em DEV.** |
| [G4C](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8087315110) · 25–26/12 | Permitir o caminho de criação após esvaziamento só por G4 reduziu as pendências de décadas em 131 e os FP em 16. Das 114 criações, três dividiram pessoas já representadas. Uma quarta divisão surgiu na trajetória. No controle, as nove criações dividiram pessoas existentes, com perda de 52 TP e nenhum FP evitado. Não adotado. |
| [Prior por número de candidatos](Prior_B_Offline_1931_20261226.md) · 26/12 | Limites de 1/n ajustados no controle. Em décadas, o contrafactual estático do Runner evitou 22 vínculos falsos e introduziu 73, de 110 para 161. Perda estimada de 0,102 ponto de recall de pares. A redução líquida mínima de 22 não ocorreu. Sem braço dinâmico. |
| [Amplificação](Amplificacao_1931_20261226.md) · 26/12 | Em 79 episódios de décadas com G4, 195 FP na abertura, 175 em continuações na identidade mista e 82 associados a decisões posteriores de outra base. Após a abertura surgiram 257/452 (56,9%). Atribuição por corte, sem estimar o efeito causal de impedir anexações. |
| [Recalibração enxuta](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8120265570) · 26–27/12 | A queda de FP nas duas partições veio com perda de recall. No TEST, −1,2575 ponto. A comparação acima fundamenta a não adoção. |

**IMPLEMENTADO e VALIDADO em DEV.** O [perfil aceito](Perfil_DEV_G4_1931_20261226.md) exclui a comparação de pessoa `ExactLast` ou `Other`, mãe `ExactFull` e nascimento igual (máscara 7) antes da melhor evidência em Runner, CPF e Silver. O esvaziamento do ranking por G4 não autoriza criar identidade. [F1 51923095760 e V10 51924815542](https://github.com/lucianox777/Jornada/issues/1931#issuecomment-8090691329) sustentam o aceite integral DEV em `f01c92bce6a5dae50dfacb4e410aa5e38b1f52d2`. A experiência posterior não substitui esse aceite.

## Riscos e dependências

- Em décadas com G4, entre 10k e 40k, o expoente descritivo ln(FDR₄₀/FDR₁₀)/ln(4) foi 1,100 por decisão do Runner e 1,372 por par. A amplificação responde por 0,148 da diferença de 0,272. Unidades, rotas e denominadores também mudam. Poucos erros em 10k tornam a inclinação instável. Não projetar certificação em escala.
- O custo de G4 para nomes divergentes da mesma pessoa continua desconhecido. O perfil de erros `clean` carece de base empírica. A #409 deve distinguir discordância de erro confirmado e avaliar o viés das fontes com CPF.
- O [job TRAIN](https://github.com/lucianox777/Jornada/actions/runs/52016567351/job/160831330431) levou 5h06min56s, deixando 53min04s até o teto de seis horas. Essa folga observada não garante conclusão de uma futura campanha.

## Revisão dos rascunhos frente à #2134

A [#2134](https://github.com/lucianox777/Jornada/pull/2134) compartilhou a transformação de décadas e gêmeos entre kit e Parametrized. A paridade de 509 pares de gêmeos e de 88 entradas das curvas não demonstra paridade integral dos geradores. **Nenhuma das duas PRs ficou integralmente obsoleta.** Ambas ficam em rascunho, sem integração ou retomada neste mandato.

- [#1941](https://github.com/lucianox777/Jornada/pull/1941) · `07a670797`, em conflito com a master. [Preparo de ondas](../scripts/v9-e2e-1k-prepare-waves.sh) e [HTTP IBGE](../scripts/v9-e2e-ibge-http.sh) ainda chamam SyntheticCorpus. Permanecem a migração para Parametrized e a paridade dos ZIPs, ondas e gabarito dos consumidores DEV. Reavaliar sobre a base atual antes de qualquer integração.
- [#1942](https://github.com/lucianox777/Jornada/pull/1942) · `bdb1de887`, empilhada na #1941. O planejador, a materialização de atributos e a amostragem condicional abrangem também irmãos de datas diferentes, mãe e filha, quotas e partição por unidade familiar. A #2134 mantém partição individual. Se retomada, separar esses requisitos da transformação de gêmeos já compartilhada e revisar a base da PR.
