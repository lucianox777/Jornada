# Gate PowerShell e contrato de origem obrigatória

**GOV-OPS-POWERSHELL-ORIGEM-20261220 · 20/12/2026 · PO · DECIDIDO**

O PO determinou corrigir a paridade da fixture AA01 e dos instrumentos Bash e PowerShell segundo o contrato de origem obrigatória integrado pela [#2091](https://github.com/lucianox777/Jornada/pull/2091). O [gate da tag v9.1.0](https://github.com/lucianox777/Jornada/actions/runs/50687004938) reprovou porque ainda exigia origem de pessoa vazia. A execução histórica permanece reprovada e as notas da tag registram a limitação. [Acompanhamento na #2113](https://github.com/lucianox777/Jornada/issues/2113).

**IMPLEMENTADO na candidata.** A fixture já contém o código persistente exigido. Os dois scripts consultam o recibo SQL e exigem a retransmissão da pessoa com esse código e do fato com seu código persistente, exatamente dois itens no total. As verificações de replay e da versão Gold vigente continuam obrigatórias. O gate exige as duas asserções e passa a ser disparado também por mudanças na fixture, no script Bash e no gerador do ZIP de retransmissão. A validação final exige o workflow aprovado na master.

O inventário usa as execuções da master desde a integração da #2091 e identifica workflows automáticos acionados exclusivamente por caminhos. Executar manualmente os que aceitam despacho e cabem nos limites vigentes. Corrigir incompatibilidades com o contrato, preservando as asserções, e parar diante de falha de outra natureza. O mandato preserva runtime, política, guardas, modelo, parâmetros, TEST lacrado, JornadaLocal, NAS e IBGE.
