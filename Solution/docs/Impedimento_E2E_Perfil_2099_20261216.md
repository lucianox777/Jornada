> **Esclarecimento superveniente do PO:** o papel do P1 foi definido: contraste histórico diagnóstico no V10 novo; aceite pelo gabarito e regras do perfil adotado. Ver [decisão canônica](Decisao_Adocao_DEV_Cpf_2099_E2E_20261216.md#esclarecimento-do-po--referência-histórica-no-v10-retomada-de-1612). A limitação abaixo permanece como diagnóstico do instrumento anterior; adaptação e gates ainda necessários. Nenhuma contraprova ou execução histórica foi reclassificada.

# E2E do perfil DEV aceito #2099 — incompatibilidade dos instrumentos históricos

**Estado: diagnóstico técnico, não alteração de critérios nem nova decisão aprovada.** Mandato do PO de16/12: repetir F1 e V10 com D1–D8 + leitura Gold + primeira âncora CPF, preservando os verificadores/matriz de13/12. A #2100 pode concluir sua integração com os filtros de verdade e gates; este impedimento afeta somente a admissão dos despachos E2E. Não houve nova execução científica para diagnosticá-lo.

## Constatações diretamente no código

| Ponto | Exigência atual | Incompatibilidade com o perfil aceito |
|---|---|---|
| `scripts/incremental-admitted-build.sh` | árvore `cd15cda528ed329f150d79d92cc6aac750ebc265` | anterior à #2099 e ao filtro de verdade; aborta antes de ingerir dados na master resultante |
| `tests/Jornada.Integration.Tests/IncrementalRankProbe.cs`, `DrainAsync` | winner igual ao #38 original | rejeita o filho D3 explicitamente preservado/adotado pelo PO |
| `scripts/v9-incremental-repeat.py`, plano/consulta do recibo; `e2e-apoio-tipo.sh` | snapshot de publicação igual ao #38 original | precisa registrar/verificar separadamente pai, filho, configuração e concessão do perfil aceito; não declarar o caminho antigo como prova do novo |
| Workflow `jornada-e2e-integral-v9-dev.yml`, verificação final V10 | `requiresCausalComparison=false` e `historicalPairParity=true`, salvo modos históricos específicos | mantém a referência P1 e suas regras; não contém uma interpretação de diferenças de D1–D8/TF4 e CPF#2099 para o perfil agora adotado |

Os três primeiros pontos são adaptações instrumentais de configuração/custódia, não motivo para afrouxar guarda. Um rascunho isolado prepara opt-in somente na master protegida, concessões próprias por pacote, consumidores distintos e recibos do modelo/autorizações; não está integrado nem admitido para campanha. Nenhuma mudança do CLI/runtime de publicação é proposta nesta integração: a única alteração em `Solution/src` é o filtro de amostragem autorizado.

O último ponto exige esclarecer **o papel normativo da referência histórica no novo aceite**, antes de escolher uma implementação que implicitamente mude o critério. P1 deve permanecer preservado; nem a adoção nem o PASS20k podem ser usados para transformar divergências individuais não verificadas em conformidades.

## Contraprova mínima, sem campanha

O próprio corpo Python da verificação final do workflow foi extraído e executado localmente com um agregado **sintético**, `measured=true`, `sourceFdrWithinLimit=true`, `requiresCausalComparison=true`, `historicalPairParity=false`. Rejeição **exit1 / INCREMENTAL_P3_PRIVATE_CAUSAL_COMPARISON_REQUIRED**. [Evidência da execução](evidence/V9_Gold_Cpf_2099/e2e-old-verifier-counterexample.json).

Isso comprova o comportamento do verificador, **não demonstra que a seed355 já reprovou no runtime novo**, nem prevê quais cortes divergiriam. A run49837930800 usou seed41709 e não substitui as provas seed355. Não reescrever os hashes históricos, desabilitar a comparação ou promover o agregado sintético a resultado físico.

## Encaminhamento específico ao PO

Escolher o tratamento da comparação com P1 para F1/V10 do perfil aceito, mantendo todos os demais critérios:

1. **Prova causal individual contra P1:** estender os instrumentos de causalidade para as diferenças autorizadas D1–D8/TF4 e CPF#2099, com zero incompatíveis e nenhuma diferença dispensada por coincidência de agregados. Pode exigir confronto pareado com a referência histórica sob a mesma custódia; esse custo e a cobertura adicional devem ser pré-registrados antes de executar.
2. **Aceite funcional do novo perfil com referência própria governada:** manter P1 como contraste histórico explícito, verificar publicação/identidade/propagação independentemente contra o gabarito e as regras adotadas, e definir expressamente o papel eliminatório ou diagnóstico da paridade histórica. Não é recalibrar nem mudar modelo/limiares, mas altera a interpretação desse gate e não será feito por inferência.

Não há proposta de dispensar FDR, integridade, isolamento, autenticação, custódia, prova factual, reprodutibilidade, consumo do grant ou a parada de Best. A configuração aceita continua opt-in e OFF por padrão. O menor desenho/custo completo deve ser confirmado no pré-registro após a escolha; nenhuma reserva científica nova ou despacho F1/V10 realizado neste diagnóstico. A referência medida de custos é o20k concluído, não garantia de duração para A/B/C.

Até essa definição: concluir o squash autorizado da #2100 e seus gates pós-merge/Diagnostics; manter F1/V10 pendentes, #2099/#1851 abertas e não declarar E2E_INTEGRAL_PASS_DEV. #1931 aberta com escala suspensa. TEST lacrado, #38/filho D3/configuração e JornadaLocal/NAS/IBGE preservados. Orçamento D6 e consumo histórico intactos.
