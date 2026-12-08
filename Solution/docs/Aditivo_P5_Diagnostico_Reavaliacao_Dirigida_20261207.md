# ADITIVO DO PO — DIAGNÓSTICO DO PILOTO P5 E REAVALIAÇÃO DIRIGIDA EQUIVALENTE

**DECIDIDO em 07/12/2026.** Texto aprovado pelo PO após o encerramento do piloto.

Referência: checkpoint 7490355493 e relatório do piloto B até 40k.

1. ESCOPO E PRIORIDADE

Não executar 70k ou 100k nem iniciar a transferência de estado entre jobs neste aditivo. P6, mudanças de modelo ou política de identidade, HML, produção e ativação permanecem reservados. Autorizar diagnóstico da trajetória medida e estudo, implementação e validação de uma reavaliação dirigida somente como otimização de classe A, nas condições abaixo. Não declarar que o piloto provou crescimento quadrático ou a causa do aumento das indefinidas.

Ordem de prioridade e condições de avanço:
(a) Inventariar as evidências existentes e preparar e testar a captura necessária antes de qualquer reconstrução. Não repetir uma execução que continuará incapaz de responder às perguntas do diagnóstico.
(b) Diagnosticar qualidade e custo, mantendo separadas as conclusões. Localizar o trabalho relevante por fase e distinguir reavaliação necessária de recálculo potencialmente redundante.
(c) Usar o contraste em lote no prefixo correspondente de 10k como parte do diagnóstico, com hipótese e diferenças entre os modos explicitadas. Pode ocorrer durante essa etapa e não é, por si só, pré-requisito para toda otimização de custo.
(d) Iniciar a reavaliação dirigida somente quando as evidências demonstrarem contribuição relevante da reavaliação repetida ao custo e oportunidade fundamentada de evitar trabalho sem alterar decisões e efeitos.
Não é necessário explicar toda a curva de escala ou todas as causas de qualidade para testar uma otimização localizada já justificada; isso não dispensa a continuidade do diagnóstico de qualidade.
Checkpoint ao fim de cada etapa, com evidências, limitações, custos, próxima ação e previsão de prazo. Cumpridas as condições autorizadas, prosseguir sem nova confirmação do PO.

2. EVIDÊNCIAS E UNIDADES

Começar pelos artefatos existentes. Reconciliar pessoas-base, origens, versões pendentes, origens INDEFINIDA e observações reavaliadas. Reportar quantidades e denominadores. Manter separados destinos misturados, bases afetadas, origens afetadas e pares falsos. Inventariar o que pode ser feito com os agregados e o que depende de dados individuais não preservados. Não inferir entradas, saídas, motivos ou causas individuais apenas de diferenças de saldo. O estado privado do piloto foi descartado: antes de reconstruir, preparar e testar a captura, sem alterar o comportamento do runtime.

3. DIAGNÓSTICO

Por corte e coorte, quando a evidência permitir, reconciliar entradas, saídas, persistência, idade e rendimento das reavaliações. Investigar candidatos recuperados, disponibilidade da contraparte, limiar, margem, regras de resolução, vigência, referências e propagação. Usar categorias primárias reconciliáveis e admitir causa indeterminada. Investigar a formação dos 23 destinos misturados, distinguindo a primeira associação incorreta de seus efeitos. Tratar densidade de candidatos e coincidências de atributos como hipóteses. O gabarito nunca entra no scorer nem na decisão operacional.

4. CONTRASTE EM LOTE

Pré-registrar o menor contraste útil com o #38 congelado, começando pelo prefixo de 10k da população do piloto. Comprovar identidade lógica das bases, observações, versões, ordem aplicável e gabarito; a mesma seed não basta. Definir as diferenças entre os modos (disponibilidade temporal de evidência, referências, blocking, resolução e publicação) e usar as mesmas unidades. Diagnóstico apenas: sem recalibração, reseleção ou reativação do FULL. Uma diferença não demonstra sozinha qual modo está correto. Ampliar a 40k só com lacuna, validade do instrumento e custo demonstrados no pré-registro.

5. REAVALIAÇÃO DIRIGIDA

Identificar todas as mudanças que podem afetar uma origem pendente: novos candidatos, evidências, chaves antigas e novas de blocking, vigência, referências, grupos e concorrentes da margem. Na dúvida, reavaliar. Não alterar normalizações para ocultar diferenças semânticas. Se equivalente e com gates cumpridos, integrar como classe A sem nova autorização. Se alterar resultados, não integrar como otimização; registrar e encaminhar pela classe aplicável. Não limitar, expirar ou abandonar pendências após N tentativas.

Fronteira entre equivalência, correção e aceite (precede interpretações conflitantes):
5.1. A reavaliação dirigida é classe A somente quando preserva o comportamento conforme às regras vigentes. Se o diagnóstico demonstrar defeito de implementação, classificá-lo e corrigi-lo separadamente como classe B, com prova causal e regressões. Não perpetuar defeito comprovado apenas para reproduzir digests históricos. Diferenças decorrentes da correção devem ser explicadas, não ocultadas.
5.2. A equivalência será demonstrada por confronto pareado entre a implementação incremental de referência, com reavaliação integral, e a variante dirigida. Ambas usarão as mesmas entradas, a mesma sequência de admissões, o mesmo estado inicial válido, o modelo #38 e as mesmas regras de identidade. Comparar por corte decisões por origem, vínculos, partições, pendências, vigências, efeitos publicados, referências protegidas e consequências para Gold, índice e Serving, nas regressões 10k e na trajetória até 40k. O contraste em lote é experimento diagnóstico separado e não substitui esse oráculo.
5.3. O recibo histórico do P5 até 40k serve de referência somente para os componentes que registra. Seus agregados não substituem a prova individual de equivalência. Quando necessária, reconstruir a trajetória em ambiente descartável sob custódia, após validar a captura e pré-registrar o custo completo.
5.4. Problema de qualidade decorrente de aplicação incorreta das regras existentes segue como correção de defeito. Se exigir mudar regras de identidade, limiar, margem, modelo, critérios de abstenção ou desdobramento, submeter alternativas e impactos ao PO antes de implementar.
5.5. A otimização deverá demonstrar redução de custo operacional líquido, incluindo identificação das origens afetadas, manutenção e consulta das dependências, reavaliação, índice e publicação. Comparar referência e variante em cargas equivalentes, distinguindo custo de preparação do custo recorrente. Redução do número de reavaliações, isoladamente, não comprova ganho.

6. EXECUÇÕES E ORÇAMENTO

Executar preferencialmente testes locais pequenos e reaproveitar evidências válidas. Nova campanha física depende de necessidade demonstrada, instrumento validado, SHA e entradas fixados, orçamento reconciliado e pré-registro específico. Não executar 40k novamente apenas porque o mandato menciona essa escala. Antes de cada run dedicada, pré-registrar objetivo, evidência faltante, SHA, entradas, etapas, custo completo, margem de 25%, reserva de encerramento e alocação no saldo de medições. Prever conjuntamente reconstruções, contraste, confronto da otimização e validações. O saldo é limite, não meta de gasto. Manter 330 minutos por job e o teto cumulativo; se não couber, apresentar alternativa antes do despacho. Preservar custódia, recibos progressivos e descarte. Não publicar dados individuais.

7. GOVERNANÇA E FECHAMENTO

Registrar este aditivo e sua precedência conforme GOV-DOC-01 no mandato, nos documentos técnicos afetados e no índice, como frente posterior ao piloto P5 já encerrado, sem alterar retroativamente os critérios desse encerramento, com o novo escopo e a alocação orçamentária, sem aumentar o teto. Checkpoints são marcos de documentação e controle, não pedidos de autorização: prosseguir autonomamente quando os critérios estiverem satisfeitos e parar apenas diante de bloqueios efetivos ou matérias reservadas. No fechamento, separar: diagnóstico de qualidade, atribuição do custo, equivalência da otimização, ganhos medidos e decisões reservadas ao PO. Não apresentar redução de custo com resultados idênticos como recuperação de recall ou redução de fusões.

## Inventário conferido após o piloto

O SHA-256 do ZIP 16083978197 coincide com o publicado na run 47852208561/1. A última coluna abaixo conta linhas de resultado do run corrente ligadas a uma observação admitida em outra entrega. O denominador de exposição é o estoque de observações anterior ao corte. Ele inclui observações que não eram elegíveis. O denominador das origens INDEFINIDA é o total de origens presentes ao fim do corte. A quantidade de bases observadas pode superar as completas entre marcos. [Recibo 40k](https://github.com/lucianox777/Jornada/actions/runs/47852208561/artifacts/16083978197).

| Corte | Bases completas / presentes | Versões recebidas | Observações Silver | Origens indefinidas / presentes | Resultados anteriores reavaliados / observações prévias |
|---:|---:|---:|---:|---:|---:|
| 1 | 805 / 4864 | 4864 | 4864 | 159 / 4864 | 0 / 0 |
| 2 | 1917 / 7380 | 9587 | 9587 | 650 / 9587 | 159 / 4864 |
| 3 | 3607 / 8965 | 14432 | 14432 | 1220 / 14432 | 650 / 9587 |
| 4 | 6450 / 10000 | 19357 | 19357 | 1823 / 19357 | 1220 / 14432 |
| 5 | 7220 / 10000 | 20398 | 20398 | 1790 / 19357 | 1823 / 19357 |
| 6 | 8014 / 10000 | 21377 | 21377 | 1782 / 19357 | 1818 / 20398 |
| 7 | 8930 / 10000 | 22394 | 22394 | 1769 / 19357 | 1887 / 21377 |
| 8 | 10000 / 10000 | 23464 | 23464 | 1761 / 19357 | 1976 / 22394 |
| 9 | 10809 / 14821 | 28285 | 28285 | 3052 / 24178 | 2095 / 23464 |
| 10 | 11950 / 17387 | 33072 | 33072 | 4425 / 28965 | 3386 / 28285 |
| 11 | 13691 / 18993 | 37917 | 37917 | 5791 / 33810 | 4759 / 33072 |
| 12 | 16552 / 20000 | 42726 | 42726 | 7120 / 38619 | 6125 / 37917 |
| 13 | 17290 / 20000 | 43723 | 43723 | 7077 / 38619 | 7454 / 42726 |
| 14 | 18097 / 20000 | 44676 | 44676 | 7060 / 38619 | 7649 / 43723 |
| 15 | 19017 / 20000 | 45676 | 45676 | 7044 / 38619 | 7874 / 44676 |
| 16 | 20000 / 20000 | 46659 | 46659 | 7030 / 38619 | 8127 / 45676 |
| 17 | 20766 / 24860 | 51519 | 51519 | 8760 / 43479 | 8400 / 46659 |
| 18 | 21926 / 27447 | 56345 | 56345 | 10431 / 48305 | 10130 / 51519 |
| 19 | 23633 / 29020 | 61180 | 61180 | 12098 / 53140 | 11801 / 56345 |
| 20 | 26611 / 30000 | 66110 | 66110 | 13736 / 58070 | 13468 / 61180 |
| 21 | 27359 / 30000 | 67089 | 67089 | 13709 / 58070 | 15106 / 66110 |
| 22 | 28137 / 30000 | 68046 | 68046 | 13682 / 58070 | 15354 / 67089 |
| 23 | 29014 / 30000 | 69010 | 69010 | 13669 / 58070 | 15605 / 68046 |
| 24 | 30000 / 30000 | 69996 | 69996 | 13655 / 58070 | 15924 / 69010 |
| 25 | 30789 / 34919 | 74915 | 74915 | 15629 / 62989 | 16245 / 69996 |
| 26 | 31948 / 37469 | 79787 | 79787 | 17648 / 67861 | 18219 / 74915 |
| 27 | 33679 / 38996 | 84584 | 84584 | 19517 / 72658 | 20237 / 79787 |
| 28 | 36550 / 40000 | 89447 | 89447 | 21455 / 77521 | 22105 / 84584 |
| 29 | 37314 / 40000 | 90469 | 90469 | 21430 / 77521 | 24043 / 89447 |
| 30 | 38160 / 40000 | 91467 | 91467 | 21405 / 77521 | 24347 / 90469 |
| 31 | 38993 / 40000 | 92395 | 92395 | 21376 / 77521 | 24701 / 91467 |
| 32 | 40000 / 40000 | 93402 | 93402 | 21365 / 77521 | 25018 / 92395 |

No corte 32, 21.365/77.521 origens estavam INDEFINIDA (27,56%). Houve 25.018 resultados para observações anteriores entre 92.395 observações residentes antes do corte (27,08% desse estoque). As contagens não determinam quantas versões estavam pendentes, quais entraram ou saíram, nem quantas resolveram por reavaliação. O primeiro corte tem denominador prévio zero. O piloto contou 23 destinos misturados entre os destinos publicados em REFERENCIA com origem representada. O denominador exato desses destinos não foi gravado; os 51.243 registros Gold incluem um universo diferente. O recibo conta 1.419 bases divididas entre 40.000 bases completas. Bases misturadas, origens afetadas e pares falsos têm denominadores próprios e não são recuperáveis dos 23 destinos.

**Localização do custo.** Nos pacotes de prova, a fase anterior à publicação passou de 31,601 s para 237,627 s e as consultas a páginas dessa fase de 10.904.759 a 93.565.781. No B8 da regressão da classe D, outra população (seed 355), a captura individual agregada identifica 1.917 observações anteriores entre 2.023 elegíveis, 5.130/5.407 linhas Gold e 5.854/6.120 linhas direcionais Silver atribuídas às anteriores. Das 1.917 pendentes prévias, sete saíram por resolução. O scorer passou 63,845 s na leitura e 0,309 s no cálculo dos escores. Esses tempos incluem observações novas e anteriores. O ZIP do 10k foi conferido por digest e origem. O histórico não cronometra exclusivamente o trabalho evitável nem contém a transição individual dos 23 destinos do piloto. [Recibo das três ordens na classe D](https://github.com/lucianox777/Jornada/actions/runs/47742618603/artifacts/16029997945).

**Contraste em lote proposto, sem despacho.** Comparar a publicação após oito admissões incrementais com o processamento científico do mesmo conjunto de versões já disponível de uma vez. Usar #38, normalização vigente e gabarito independente. No incremental a contraparte, a evidência Gold, os passes de blocking, as referências protegidas e a propagação podem surgir em cortes diferentes. No lote é preciso fixar o estado inicial e especificar quais referências o experimento disponibiliza. Confrontar decisões e publicações por origem, versões pendentes e partições por pares na mesma população. Registrar separadamente casos inavaliáveis em cada modo. O resultado é diagnóstico da disponibilidade temporal e das regras de cada modo.

**Limitação do prefixo histórico.** O plano preservou a ordem B dos pacotes e os respectivos hashes físicos. O campo `semanticOracleSha256` inclui os códigos opacos, e o digest de `gabarito.json` cobre o documento gerado, não a sequência individual de cada ZIP. O gerador ordena as linhas por identificador HMAC e o Processor percorre as pessoas do pacote em sequência. O experimento local com duas chaves efêmeras na seed 31709 (160 bases) conservou os dois arquivos-fonte, o gabarito, as 305 observações e o conteúdo lógico das 360 versões nos oito pacotes; a ordem individual diferiu nos oito. Esse ensaio não demonstra alteração nas decisões nem comprova a ordem histórica da seed 41709. A captura de entradas novas deve separar o conteúdo por versão da ordem de processamento e vincular as duas variantes às mesmas entradas antes de observar resultados.

## Pré-registro técnico do menor contraste e orçamento conjunto

A unidade de entrada do contraste é o primeiro grupo completo de 10.000 bases da população de 40.000, após a segunda onda e as oito entregas B, com 23.464 versões e 19.357 origens no recibo histórico. Gerar separadamente uma população de 10.000 pela seed 41709 não preserva esse prefixo. Fixar antes das variantes runtime, vencedor, contratos, parâmetros das ondas, todos os arquivos canônicos, conteúdo ordenado e não ordenado de cada pacote, mapeamento independente de observações para bases e estado inicial. O instrumento projeta por versão os atributos funcionais, sistema, gestor, onda, observação e base e substitui somente os identificadores opacos de transporte pela correspondência privada comprovada. Divergência de versão, ordem aplicável ou gabarito impede a declaração de paridade histórica.

A hipótese diagnóstica é que a disponibilidade simultânea das contrapartes no lote altere a recuperação de candidatos e a formação de grupos em comparação com as admissões sucessivas. No braço incremental, preservar a sequência de publicação, propagação, referências protegidas e índice do produto. No braço científico em lote, observar o kernel congelado sobre o grafo completo compatível com as observações disponíveis, mantendo o gabarito fora da formação de grupos, scoring e resolução. Distinguir inferência científica de destino publicado. Registrar estado inicial, tratamento das âncoras e elegibilidade comuns antes de admitir o braço. Relatar por origem e versão a contraparte disponível, pares verdadeiros/falsos, destinos misturados e partições. Comparar por interseção explicitada quando faltar efeito de publicação equivalente. Uma divergência gera investigação; não indica por si só erro no incremental. Não reativar o FULL. O formato do recibo original não permite atribuir a primeira associação errada dos 23 destinos ao longo dos 32 cortes.

**Condição independente para a classe A.** O estudo de custo pode avançar com a referência incremental sem aguardar todo o contraste. Uma origem que já existe pode ser afetada por inclusão **ou remoção** de candidatos, de chaves Gold/aliases vigentes (inclusive as antigas), de contribuinte seguro ou sua procedência e por mudança de atributos, carimbo, vigência, CPF ou referência protegida. Incluir a componente conexa Silver e os grupos que se dividem ou fundem, novos concorrentes de margem e os demais membros da origem. A lista de candidatos Gold ter ficado igual é insuficiente. Casos sem prova retornam ao caminho integral. Manter o histórico de decisões e o universo das pendências mesmo que se reutilize cálculo. Um índice de dependências só pode ser considerado se cada alteração tiver atualização transacional e recuperação comprovada. Incluir custo de escrita, consulta, invalidação, leitura, scoring, publicação e índice. A perda de conformidade segue classe B ou decisão do PO conforme a causa.

**Envelope indicativo, sem admissão.** O job anterior da regressão A/C/B custou 76min07s. O ciclo P5 até 40k custou 116min47s, e o primeiro bloco custou 13,87 minutos só nas janelas dos oito pacotes. Sem presumir ganho da variante, dois braços de regressão 10k custariam cerca de 190,29 minutos com 25% de margem e dois braços até 40k, 291,96 minutos. Uma reconstrução diagnóstica distinta até 40k acrescentaria 145,98 minutos. A soma seria 628,23 minutos **antes** do contraste em lote e do custo extra da captura. Isso ultrapassaria a reserva P5 remanescente de 543,22 minutos, embora o saldo geral de medições seja 1.497,65 minutos. Não há compromisso automático desse saldo. A hipótese de paridade de custo dos braços e o tempo do lote ainda precisam de ensaio; esses números não constituem autorização de run. Estimar separadamente serialização, leitura de estados privados, verificação, recibos e limpeza. Reservar 15 min para encerramento antes de cada admissão. Não reutilizar o agregado histórico como um dos braços do confronto.

Em ordem de menor gasto: validar primeiro as capturas no local; se houver referência admissível, pré-registrar só o prefixo 10k com captura e contraste; usar os resultados para dimensionar qualquer reconstrução de 40k e o confronto. Se um único job de 40k pareado ultrapassar 330 min com a captura e o encerramento, submeter alternativa preservando custódia e equivalência. A transferência de estado entre jobs permanece fora do aditivo.

### Validação local da captura na seed 31709

Dois bancos descartáveis receberam os mesmos oito ZIPs já fixados (160 bases, 360 versões). Os sete conjuntos de linhas publicados coincidiram por corte entre a execução de referência e a execução observada, após normalização aprovada. A captura vinculou a projeção anterior à decisão, os candidatos, grupos e escores e os efeitos persistidos ao corte e run correspondentes. O gabarito foi usado fora da decisão. Os dados individuais ficaram no diretório privado temporário.

Nos cortes 4–7, oito reavaliações alcançaram versões anteriormente pendentes. Em seis delas, o grupo, os candidatos e os escores direcionais observados permaneceram iguais aos do corte anterior. Quatro dessas versões continuaram pendentes; duas saíram no corte 7, com decisão própria e destino publicado correspondente. Dispensar reavaliações com base apenas nesses sinais perderia essas transições. A causa individual do desfecho depende também do estado de resolução. O controle com arestas empatadas do agrupador demonstrou mudança de parceiro lógico ao inverter a ordem das observações. A ocorrência desse empate no piloto histórico permanece indeterminada. [Checkpoint da captura pareada](https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7496957459).


### Perfil local de 1.000 bases na seed 31709

Oito cortes B, uma base SQL descartável, 2.364 versões e 1.939 origens. Cada linha mede o corte depois da publicação. A coluna de vizinhança compara com a avaliação anterior os membros do grupo, candidatos e escores direcionais registrados. As contagens de reavaliação são eventos e podem incluir a mesma versão em cortes sucessivos.

| Corte | Versões acumuladas | Origens INDEFINIDA | Versões pendentes | Anteriores reavaliadas | Vizinhança igual | Destas, ainda pendentes | Linhas Gold anteriores / novas |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 491 | 3 | 3 | 0 | 0 | 0 | 0 / 3 |
| 2 | 961 | 12 | 12 | 3 | 1 | 1 | 5 / 224 |
| 3 | 1450 | 22 | 22 | 12 | 2 | 2 | 24 / 312 |
| 4 | 1939 | 35 | 35 | 22 | 7 | 7 | 44 / 391 |
| 5 | 2036 | 32 | 34 | 35 | 18 | 18 | 70 / 4 |
| 6 | 2141 | 31 | 33 | 34 | 34 | 33 | 68 / 4 |
| 7 | 2251 | 31 | 36 | 33 | 26 | 26 | 71 / 8 |
| 8 | 2364 | 31 | 40 | 36 | 33 | 33 | 79 / 11 |

**Qualidade.** No corte 8 restaram 40 versões pendentes. Para 28, nenhuma contraparte da base-verdade estava publicada em destino de referência antes da decisão. Para 12, havia candidato Gold puro e a versão permaneceu pendente. Havia 31 origens INDEFINIDA entre 1.939; 1.908 origens resolvidas. Por pares de origens, TP 1.250, FP 0 e FN 108 (1.358 pares verdadeiros, 1.250 preditos). Foram observadas 51 bases divididas e nenhum destino misturado. Esses resultados locais não identificam as primeiras associações incorretas dos 23 destinos históricos.

**Custo.** Entre 175 reavaliações, 121 conservaram a vizinhança observada e uma dessas versões saiu da pendência. No corte 8, 79 das 90 linhas Gold correspondiam a anteriores, e 25 dos 34 destinos consultados eram exclusivos delas. Leitura do scorer para todo o corte: 4,507 s; cálculo dos escores: 0,021 s. O tempo exclusivo dos 25 destinos continua indeterminado. Há concentração de leitura e repetição mensurável. Ainda falta demonstrar como identificar antecipadamente um subconjunto seguro e qual o custo dessa identificação. Prosseguir pela verificação de mudanças nas dependências dos dados lidos antes de propor uma variante operacional. Nenhum ganho líquido de classe A medido.

**Controles.** Passaram 2.508 testes unitários .NET sem skips, 84 testes Python da família incremental e 36 do gate de CI. O tempo de runner de medição empregado nos dois ensaios locais foi zero. A previsão conjunta e a reserva acima continuam vigentes.

### Decisão do PO e pré-registro metodológico do contraste prospectivo

**DECIDIDO em 07/12/2026, após o checkpoint 7497114423.** O PO aceita uma referência prospectiva e delega o despacho após ensaio, gates, pré-registro do SHA e orçamento. Esta decisão resolve especificamente a falta da ordem individual histórica para o contraste. Continuam válidos o encerramento do piloto, a exigência de igualdade individual entre os braços prospectivos e os limites do aditivo.

**Entrada.** Uma execução do gerador de duas ondas, 40.000 bases, seed 41709, contratos e carimbo da classe D. Selecionar o primeiro grupo de 10.000 bases completas pelo critério já usado pelo piloto. As oito entregas em ordem B, incluindo a ordem das linhas, são seladas antes da primeira admissão. Conservar sob custódia o vínculo entre base, observação e versão. No recibo público entram somente digests e agregados. Os resultados históricos contextualizam o custo e a qualidade; a comparação individual é exclusivamente prospectiva.

**Hipótese e braços.** A disponibilidade simultânea de contrapartes pode afetar o blocking e o destino inferido. O braço incremental usa Processor, fila, referências, CPF, publicação e índice reais em SQL DEV descartável. Aguardar publicação antes da próxima entrega. O lote científico lê as mesmas linhas ordenadas, usa o blocking físico Silver, pesos, limiar, margem, agrupador e resolução do #38 congelado. Cada versão é uma observação, inclusive confirmações sucessivas da mesma origem. O lote usa apenas nome, mãe, nascimento e gestor; CPF, referências operacionais, destino Gold e gabarito ficam fora do kernel cego. Uma resolução em lote identifica um grupo inferido. O incremental mede o destino de referência publicado. Comparar por pares de versões, por origem, no universo total e na interseção com destino em ambos. Relatar FP, FN, verdadeiros pares exclusivos de cada braço e misturas. Manter separada a partição anterior à decisão no agrupador. Divergências entre esses braços têm múltiplas causas possíveis.

**Empates.** Fixar antes de observar resultados um controle que inverte a ordem das linhas dentro de cada entrega no kernel científico. A ordem B entre entregas é preservada. Reutilizar exatamente o grafo físico e conferir aresta por aresta os log-odds direcionais decimais sem arredondamento. Contar arestas com força mínima bidirecional empatada, observações com arestas empatadas incidentes e alterações de membros, destinos e mistura no controle. Identificar grupos pelos membros lógicos. Uma mudança de partição com conteúdo, grafo e escores idênticos é evidência causal de dependência da ordenação no agrupador. Uma alteração só na resolução deve ser investigada separadamente, inclusive o desempate do ranking. Classificar mudança de identidade por ordem como candidata a classe B. Uma inversão sem efeito deixa outras permutações em aberto. O controle científico não prova por si só que uma publicação Gold do piloto histórico mudou.

**Previsão inicial.** Destinar à finalidade P5 12 min para preparo/selagem, 30 min para incremental e captura (o prefixo histórico sem a nova captura somou 13,87 min nas oito janelas), 22 min para grafo e duas execuções científicas, 8 min para comparação, verificações e recibo. São 72 min previstos, 90 min com margem de 25%, mais 15 min de encerramento reservado, total de 105 min. A incerteza principal está na quantidade de arestas do lote completo. A guarda de admissão reserva 15 min para encerramento. O job do contraste tem limite de 110 min (incluindo cinco de contingência administrativa), dentro do teto de 330 min. Comprometer preventivamente 110 min no saldo até receber o custo real. Um corte incompleto impede conclusão do contraste. Uma execução de 105 min deixaria 7h18min13s da parcela P5 e 23h12min39s de saldo global. O confronto da otimização continua separado, condicionado a justificativa e orçamento próprio. Não há autorização para 70k, 100k ou transferência entre jobs. Antes do despacho, registrar SHA integrado, gates/Diagnostics, ensaio e saldo atualizados na #1851.

**Limites de observação dos tempos.** Os marcos internos do Processor e do Runner seguem o contrato do piloto. Na oitava entrega a janela externa do drain também inclui o diagnóstico em lote posterior ao fim do Runner; separar essa janela dos marcos operacionais internos. A duração do job inclui selagem, medições, verificação e descarte. A materialização prospectiva pode produzir uma ordem intraentrega diferente de outra materialização da mesma seed.

**Ensaio local.** Em SQL descartável, seed 31709, 160 bases, 360 versões, oito cortes completos. A primeira preparação revelou que as confirmações se vinculam à entrega por lote. O ensaio seguinte completou a reconciliação dessa ligação e o confronto das duas ordenações do lote, inclusive a conferência por aresta e por escore. Os resultados locais servem à validação do instrumento.
## Resultado do contraste prospectivo P5 em DEV

Master `7f4727127e815e20d2ffb24c67a3bb39202a2606`, run 47956344275/1, artefato 16122926248, digest do ZIP `sha256:801b42f0822369983f37eafb8a0c75a9cc269d7c70d1dfdf823014b6b74d3a7d`. O selo de conteúdo e ordem anterior à primeira admissão foi `4d4134c1744727681e2d70ba6f4b2d25d7bb44a51d5cca39b8febcd77caa4bcf`. Os oito cortes B passaram pelo oráculo de publicação. O confronto abrangeu 10.000 bases, 19.357 origens e 23.464 versões transportadas. A confirmação de cada versão foi reconciliada com seu destino incremental. [Run e recibo agregado](https://github.com/lucianox777/Jornada/actions/runs/47956344275).

| Universo de pares de versões | Resolvidas / versões | TP | FP | FN | Recall | FDR observado | Destinos misturados | Bases divididas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Publicado incremental | 21.369 / 23.464 | 20.975 | 7 | 2.998 | 87,494% | 0,033% | 2 | 471 |
| Decisão em lote | 17.955 / 23.464 | 20.489 | 3 | 3.484 | 85,467% | 0,015% | 1 | 293 |
| Incremental na interseção | 16.683 / 16.683 | 18.483 | 7 | 1.188 | 93,961% | 0,038% | 2 | 469 |
| Lote na interseção | 16.683 / 16.683 | 19.232 | 3 | 439 | 97,768% | 0,016% | 1 | 261 |

Na interseção de 16.683 versões com destino nos dois braços, houve 18.091 pares preditos em comum. Exclusivos do incremental: 395 pares verdadeiros e 4 falsos. Exclusivos do lote: 1.144 verdadeiros e 0 falsos. Só o incremental atribuiu destino a 4.686 versões, e só o lote a 1.272. O lote não recebe CPF nem referências Gold e observa de uma vez as versões das duas ondas. Os resultados entre braços combinam essas diferenças metodológicas.

**Controle de ordem.** Das 35.432 arestas físicas, 35.432 receberam escore bilateral. Houve 31.477 arestas empatadas em força. Entre 19.456 arestas fortes, 15.593 empataram; 9.974 observações tinham arestas fortes empatadas incidentes. A inversão pré-especificada preservou o grafo lógico e os escores direcionais exatos. Mudaram os membros de grupo para 0 versões, o destino inferido para 0 e o estado da decisão para 0. Entraram em destinos atribuídos misturados 0 versões e saíram 0. Destinos inferidos no lote são grupos científicos. A publicação incremental foi executada na ordem selada.

**Leitura por corte.** A coluna de reavaliações conta eventos sobre observações anteriores. As versões pendentes são observações persistidas, enquanto as versões transportadas também incluem confirmações.

| Corte | Versões transportadas acumuladas | Origens INDEFINIDA / origens | Observações pendentes | Anteriores reavaliadas | Misturas formadas / eliminadas / atuais | Bases afetadas pelas misturas |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4.864 | 159 / 4.864 | 159 | 0 | 0 / 0 / 0 | 0 |
| 2 | 9.587 | 650 / 9.587 | 650 | 159 | 0 / 0 / 0 | 0 |
| 3 | 14.432 | 1.220 / 14.432 | 1.220 | 650 | 0 / 0 / 0 | 0 |
| 4 | 19.357 | 1.823 / 19.357 | 1.823 | 1.220 | 2 / 0 / 2 | 4 |
| 5 | 20.398 | 1.790 / 19.357 | 1.818 | 1.823 | 0 / 0 / 2 | 4 |
| 6 | 21.377 | 1.782 / 19.357 | 1.887 | 1.818 | 0 / 0 / 2 | 4 |
| 7 | 22.394 | 1.769 / 19.357 | 1.976 | 1.887 | 0 / 0 / 2 | 4 |
| 8 | 23.464 | 1.761 / 19.357 | 2.095 | 1.976 | 0 / 0 / 2 | 4 |

**Custo.** O job consumiu 0h19min07s das 1h50min reservadas. Contador A atualizado para 23h21min28s de 48h. Saldo global 24h38min32s, parcela P5 remanescente 8h44min06s. O confronto mede a referência prospectiva da seed 41709. O piloto histórico conserva seu resultado e sua limitação de ordem. Os dados individuais foram descartados conforme o protocolo de custódia.

**Origens e pendências.** Todas as versões tiveram destino concordante em 17.596 das 19.357 origens no incremental e em 14.677 no lote. No lote, 465 origens tiveram atribuição parcial e 59 apresentaram destinos divergentes entre versões. Das 2.095 observações pendentes no último corte incremental, 2.036 ainda não tinham contraparte verdadeira em destino de referência antes da decisão, 58 tinham candidato Gold puro e uma só tinha contraparte em destino impuro. Os dois destinos misturados do incremental surgiram no corte 4: um recebeu uma origem entrante, o outro recebeu várias no mesmo corte. Persistiram até o corte 8, abrangendo seis origens de quatro bases. O recibo localiza a formação na fronteira do corte; a precedência individual entre entradas simultâneas continua indeterminada.

**Trabalho repetido.** No corte 8, observações anteriores responderam por 5.781 de 6.174 linhas Gold pontuadas e consultaram 1.056 destinos exclusivos entre 1.299 distintos. A leitura do scorer completo levou 26,653 s e o cálculo de escores, 0,226 s. Nos cortes 5–8, 14 observações saíram da pendência apesar de conservarem a vizinhança e os escores observados. Esse resultado mantém aberta a investigação das demais dependências antes de propor reavaliação dirigida. O controle da ordem testada preservou todos os grupos, destinos e estados de decisão; a conclusão se limita ao prefixo prospectivo e à inversão pré-especificada. A causa das 23 misturas do piloto histórico permanece indeterminada.
