> **SUSPENSO por decisão expressa do PO em13/12/2026:** escalas70k e100k. O plano abaixo conserva somente a proposta histórica e seus custos/incertezas; não há preparo de execução, reserva ou despacho autorizado. A consolidação histórica E01 foi aceita sem certificar a master atual. [Precedência](Fechamento_Pendencias_Simples_20261213.md).

# Preparação da escala de 70 mil pessoas-base — proposta ao PO

**ID:** GOV-V9-ESCALA-70K-PREPARACAO-20261213. **Estado: PROPOSTA TÉCNICA**, preparada por autorização do PO em13/12/2026; execução, contratação, provisionamento, transferência de estado privado e novas medições **não autorizados**. Relacionada a #1851/#1931, ao [quadro único](Registro_Consolidado_Pendencias.md) e à [matriz de aceite](Matriz_Aceite_E2E_Incremental_20261213.md). Não constitui nova frente experimental nem altera a política operacional vigente.

## Resultado pretendido e referências disponíveis

Próximo marco proposto: trajetória B incremental de zero a **70.000 pessoas-base completas**, com modelo#38 e política operacional vigente, sem inferior experimental. Preservar geração, distribuições, datas, ordem durável, contratos e limites de lote/entrega/ZIP. Sete grupos de10k, duas ondas e oito entregasB por grupo:56cortes. Número de versões e origens será derivado do corpus e selado antes dos braços/jobs; não tratar70kversões como70kbases, não inflar por retransmissão, nem mudar a massa para obter custo favorável. Gabarito externo ao processamento.

O [piloto40k](Relatorio_P5_DEV_Trajetoria_B_40k_20261207.md) já completou40.000bases/93.402versões/77.521origens/32cortes na run47852208561/1, SHA `c0ee98b7c9138548e4dc2b1c277bb1598ea0b8b9`, runtime `cd15cda528ed329f150d79d92cc6aac750ebc265`, seed41709. Artefato16083978197 novamente autenticado por envelope `c600c315bef1fa75ae4f2ca04b4430da6f5fe8b8a17a4b62e020bcc910330e2e`. Custo7007s=116min47s, incluindo preparo/encerramento; 28pacotes de formação6006,605s, quatro provas787,555s e custos compartilhados212,840s. Não repetir40k sópara reconstruir um relatório.

**O estoque individual foi descartado.** Os digests e recibos públicos não recuperam SQL, Bronze, cursor ou materialização anterior. Qualquer continuação real exige reconstruir legitimamente o prefixo uma vez, incluir seu custo e selar as novas entradas. Entre execuções pseudonimizadas, comparar conteúdo lógico/relacionamentos/ordem autorizada, sem afirmar igualdade física não demonstrada. Dentro da nova trajetória todos os jobs usariam os mesmos materiais selados, sob custódia autorizada.

O braço de referência do20k49118902397/1 terminou16/16cortes, com2198,739s nas janelas e índices/efeitos verificados, mas esse número **não é o custo de um job isolado completo**. O job4931s continha também13cortes experimentais e seu preparo/descarte. A população e sua ordem pseudonimizada não são individualmente provadas iguais ao prefixo do40k. Não usar36,65min como fator de aceleração para70k.

Otimizações de leituraGold, contagem independente, lookup/hidrataçãoSilver/identity_map, blocking e publicação permanecem integradas e úteis nos seus ensaios de equivalência. Microperfil e benchmarks locais não mediram a trajetória inteira até70k. Não multiplicar seus ganhos isolados para fabricar uma previsão global favorável. A preparação agora é exclusivamente documental, sem novo benchmark nem acesso#38.

## Tendência medida e custos que precisam permanecer visíveis

| Estoque completo | Versões na prova | Pendências anteriores reavaliadas | Tempo por prova | Linkage antes da publicação | Publicação |
|---:|---:|---:|---:|---:|---:|
|10k|1070|1976|76,067s|31,601s|22,826s|
|20k|983|8127|134,723s|ver recibo por corte|ver recibo por corte|
|30k|986|15924|217,312s|ver recibo por corte|ver recibo por corte|
|40k|1007|25018|359,453s|237,627s|73,882s|

O estoque quadruplicou e o tempo da prova cresceu4,73vezes; por versão cresceu5,02vezes. A fase anterior à publicação cresceu7,52vezes e a publicação3,24vezes. O desenho não separa causalmente tamanho do estoque, aumento de reavaliações, candidatos e cache. Contadores de consultas/páginas durante linkage cresceram de10.904.759 a93.565.781; isso é outro escopo que leituras de arquivo do banco e não deve ser somado como se fosse uma unidade única.

No novo pré-registro, decompor por corte: preparo/HTTP; reserva e marcos internos doProcessor; congelação/leiturasGold e candidatos; contagem independente; Silver/identity_map/hidratação; scoring e resolução; publicação/Gold; manutenção doíndice; API/recibos/oráculos; compartilhados e limpeza. Medir volumes novos, residentes, reavaliados, confirmados e propagados, além de candidatos e identidades afetadas. Não somar publicação dentro doRunner novamente ao total. Amostrar leiturasSQL/RSS/disco com escopo declarado, relógio/resolução e limites de observação. Não atribuir retroativamente o resíduo90,678s da classeA a esses dados.

## Previsão com 25% e alternativas

Blocos de10k do piloto:13,87/20,18/30,66/48,53min, arredondados. Custos compartilhados medidos3,55min/job. Cenário constante: cada bloco futuro custa48,53min. Cenário de incremento: aumenta17,87min por bloco, última diferença observada. Ambos são **extrapolações históricas**, não intervalos de confiança nem garantia de teto; custos maiores continuam possíveis. A margem25% já está incluída nos números seguintes, antes da custódia ainda não medida.

| Alternativa | Cenário constante | Incremento constante | Compatibilidade atual |
|---|---:|---:|---|
|A. Um job0→70k, reconstruindo o prefixo|327,95min|461,97min|extremo alto supera330min; baixo deixa2,05min antes de custódia/imprevistos, sem encerramento robusto |
|B. Dois jobs0→40k e40→70k|145,98+186,40=332,38min|145,98+320,42=466,40min|segundo job deixa9,58min no cenário alto antes da custódia; insuficiência não resolvida |
|C. Três jobs0→30k,30→50k e50→70k|85,33+125,76+125,76≈336,85min|85,33+148,10+237,45≈470,88min|melhor folga por job, mas duas fronteiras privadas novas; depende da prova de retomada e do custo da custódia |
|D. Runner próprio isolado, job longo0→70k|mesmos327,95min de referência|mesmos461,97min de referência|não elimina custo ou regra330min por ser próprio; exige decisão expressa de limite, ambiente, recursos e custódia |
|E. Mais otimizações técnicas antes da escala|não medido|não medido|só hipótese de redução; não abrir nova campanha/benchmark por este documento |

ParaC, os valores derivam dos blocos históricos arredondados e3,55min compartilhados por job:0–30k=1,25×(13,87+20,18+30,66+3,55);30–50k constante=1,25×(48,53+48,53+3,55), alto=1,25×(48,53+66,40+3,55);50–70k alto=1,25×(84,27+102,14+3,55). Pequenas diferenças de arredondamento não são medições. No último jobC, a folga histórica até330min é92,55min antes dos custos adicionais; **não** é orçamento disponível nem prova de viabilidade.

O custo adicional deve entrar na soma **antes** da margem: criar/checkpointar estado, transferir/custodiar, recuperar, validar, limpar e concluir. Não aplicar25% duas vezes aos blocos da tabela. O último pacote só seria admitido com previsão de conclusão e encerramento seguro; preservar a folga mínima e as regras já vigentes, sem aumentos de timeout ou truncamento de cobertura. Um job que não alcance o marco publica o estoque efetivo e o motivo, sem declarar70k.

**Recomendação prospectiva:** planejarC, com blocos contíguos e confirmação de custo por fronteira antes de sua admissão; não admitirA/B com a previsão atual. Se a custódia de estado não for autorizada/viável, apresentar o custo do prefixo repetido integralmente e um plano diferente antes de qualquer despacho. Essa recomendação não escolhe destino privado nem cria nova autorização de pesquisa.70k não certifica100k, independência da ordem ou produção;100k/P6 continuam reservados.

## Menor alteração de custódia necessária para a alternativa C

Hoje a custódia aprovada termina na área temporária privada do runner, com descarte ao fim. **C requer uma autorização nova para preservar estado entre jobs**, limitada à tentativa e ao prazo de conclusão/recuperação aprovado. Não exportar estado individual em artefato público do repositório. Não usarNAS/JornadaLocal/IBGE como destino implícito.

```mermaid
flowchart LR
 A[Job 1: zero a 30k] --> B[Checkpoint privado consistente e selado]
 B --> C[Job 2: recuperar, verificar, 30k a 50k]
 C --> D[Segundo checkpoint privado consistente]
 D --> E[Job 3: recuperar, verificar, 50k a 70k]
 E --> F[Recibo público agregado e descarte comprovado]
```

O checkpoint deve ocorrer entre entregas, sem execução/publicação/lease pendente: bloquear novas admissões, confirmarcursor/recibo/publicação/índice, capturarSQL eBronze no mesmo ponto lógico e fixar hashes. Incluir fila/ordinal/cursor, admissões, lotes, ledger, A7/confirmações/vigências, resultados brutos/propostas/autorizações quando houver, vínculo corrente, Gold/Serving/índice e sua configuração, histórico eBronze. Não transportar autorização de uso único como se fosse nova; a política vigente não usa concessão do inferior.

Vincular runtime, modelo original, configuração, corpus, ZIPs, gabarito externo, ordens individuais e próxima entrega por digest. Separar gabarito do processamento. Proteção em trânsito/repouso, chave fora doslogs/artefatos públicos, acesso mínimo de recuperação e prazo limitado; nenhum endpoint público, conexão a ambiente persistente ou permissão extra ao consumidor para instalar/alterar sua própria autoridade. O destino/custodiante/TTL e confirmação do descarte devem ser aprovados peloPO antes da implementação.

Na recuperação: verificar origem/envelope/hashes antes de abrirSQL; restaurar em recursos novos descartáveis; confrontar **digests semânticos e conjuntos individuais**, não somente contagens, para cursor, observações, vigências, vínculos, ledger, efeitos, fatos e índice; confrontar oráculo corrente, últimas confirmações, recibo e próxima admissão. Não repetir efeitos jáconfirmados. A prova de engenharia mínima da retomada teria de incluir recuperação positiva e negativas de arquivo ausente/corrompido, checkpoint misto oucomSHAdivergente, cursor/ordem divergentes, quebra da integridadeBronze, duplicidade e rollback. Reutilizar drillSQL+Bronze e fila existentes, sem novo organizador. **Esse ensaio futuro não está autorizado neste mandato**; aqui só se define o que precisará ser demonstrado.

## Recursos, orçamento e condições de admissão

O piloto observou RSS agregado máximo12,04GiB e filesystem ocupado70,18GiB, incluindo uso prévio dohost. Não são alocações exclusivas nem dimensionamento suficiente de70k. O índice, Silver/identity_map, histórico de resultados, backups e materiais de retomada competem por espaço; snapshots podem exigir armazenamento adicional ainda não medido. Infra própria é apenas alternativa de planejamento; não foi contratado/provisionado runner ou alterada configuração/limite. Recursos e isolamento externo devem ser comprovados na futura configuração versionada, sem exigência de prova negativa de acesso.

| Conta | Estado desta proposta |
|---|---:|
|A dedicada já consumida|115312s=32h01min52s|
|Saldo globalA, teto48h|57488s=15h58min08s|
|P5 remanescente|3681s=61min21s|
|Reserva nova autorizada|zero|
|CenárioC, sem custódia|336,85–470,88min|
|RealocaçãoP5 mínima a deliberar paraC|275,50–409,53min adicionais, **mais custódia com25%**|

O saldo global cobre numericamente esses cenários antes de outras obrigações e da custódia, mas não constitui autorização de alocação ou suficiência confirmada. Não usarP5reservado como se fosse indisponível para elepróprio, nem devolver custo jáconsumido. Reconciliar todos os compromissos antes de futura admissão. B desta rodada inclui só análise/documentação/CI; C financeiro significaA+B e não a alternativaC da tabela.

Antes de qualquer execução futura, exigir conjuntamente: decisão doPO de desenho/alocação/custódia/limites; fechamento do escopoE2E aplicável; runtime protegido e gates/Diagnostics verdes; ensaio de preparo aplicável sem corpus custodiado; prova de retomada se houverfronteira; pré-registro de entradas/seed/gabarito/ordem/perfil/custo completo/margem/encerramento; previsão individual≤330min e total dentrodo saldo autorizado. Nenhumaregraestatística, denominador novo, novo recallmínimo ou alteraçãoD1–D7 será introduzido pelo planejamento.

**Decisões ao PO, em um lote com E01 da matriz:** confirmar o alcance da consolidaçãoE2E; escolher ou diferir70k; se escolherC, autorizar especificamente destino privado/custodiante/TTL e prova de retomada, alocaçãoP5 e teto completo revisado; se escolherD, decidir limite/ambiente antes de provisionamento. Enquanto isso, não há despacho de escala, nova mediçãoA/P5, realocação, ativaçãoHML/PROD ou acesso adicional#38.
