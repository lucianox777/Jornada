# Escala V9 DEV em degraus

**GOV-V9-DEV-ESCALA-1931-20261220 · PO · 20/12/2026 · DECIDIDO**

O PO levanta a suspensão de 13/12 exclusivamente para esta campanha de escala da [#1931](https://github.com/lucianox777/Jornada/issues/1931). A [v9.1.0](https://github.com/lucianox777/Jornada/releases/tag/v9.1.0) é a referência de runtime e perfil. O ensaio usa o perfil DEV completo D1–D8, primeira âncora CPF e leitura Gold otimizada, em um braço com dados sintéticos. A limitação medida na [#2099](Relatorio_Gold_Cpf_2099_Completo_20261216.md) é o crescimento do custo CPF por avaliação à medida que a Gold cresce. A campanha mede também o leitor, a publicação, a pressão de memória e tempdb e as esperas SQL. A evidência anterior permanece atribuída ao SHA medido.

## Degrau de 40k

A ordem B admite 40 mil pessoas-base em quatro grupos de 10 mil, com oito cortes por grupo, quatro gestores e duas ondas. O gerador do 20k da #2099 já produzia o universo de 40 mil com seed 41709 e selecionava os primeiros 16 cortes. Reutilizar as regras e a seleção lógica, conferir o perfil histórico dos 16 cortes e o censo de 46.659 versões nesse prefixo. Uma nova chave efêmera muda os bytes e pode mudar a ordem individual intrapacote. Preservar um único conjunto prospectivo selado em custódia antes da primeira admissão. Gabarito fora dos contêineres de decisão.

Em cada corte, medir tempos parentais e fases do Runner, janela e marcos internos do Processor, custo CPF por avaliação, leitura de candidatos e publicação. As fases aninhadas são subconjuntos do relógio parental. Medir a Gold e o índice antes e depois, RSS e disco do host amostrados, tempdb e version store, inclusive o associado ao banco da tentativa. As esperas cumulativas do SQL isolado incluem atividade de fundo e não se somam ao tempo de parede. Conservar recibos agregados e descartar o estado privado ao fim.

Avaliar por corte pares de versões com numeradores e denominadores, recall, bases divididas e fundidas, INDEFINIDA, primeiras âncoras corretas e erradas e guardas de resolução, CPF, publicação, propagação e grant. Empate no melhor candidato entre pessoas distintas com âncora aprovada é parada. O valor exato da margem Best−Second do V9 comprova empate, sem comparar posteriores arredondados. FDR observado por pares superior a 1%, conflito de âncora, corte acima de 3.600 s, falta de memória ou tempdb e falha sem causa demonstrada interrompem. Processor acima de 1.200 s é achado de desempenho. Trajetória dependente e braço único não sustentam certificação estatística nem efeito causal isolado de política.

## Previsão e admissão

Referência medida do braço B em 20k, 2.679,365 s em 16 cortes. A diferença entre a duração integral de 5.209 s e as somas dos braços A+B foi cerca de 153 s. Para 40k, extrapolar a soma por grupo pela tendência dos dois grupos históricos e tratar o resultado como planejamento, não limite de confiança. Reservar preparo, verificações e descarte com margem de 25%, mantendo o job em até 330 minutos e a janela de encerramento de 15 minutos. O pré-registro na #1931 fixa os valores, o SHA final, o modo e as evidências de admissão antes do despacho.

Relatar curvas por fase e tamanho da Gold, gargalo dominante e projeção para 100k com incerteza. A projeção para a Fase 1 é indicativa. O 100k exige prova de que a previsão com margem cabe em seis horas e que o observador de 3.600 s comporta cada corte. Caso contrário, encaminhar opções de otimização, divisão com custódia ou infraestrutura ao PO antes de despachar.

Otimização classe A segue o rito de 16/12, com decisões e digests iguais na fixture pública, contraprovas, gates e uma repetição após a otimização. Defeito técnico com causa demonstrada pode ser corrigido por PR e repetido até duas vezes por degrau. Alterações em decisões, política, limites, parâmetros ou guardas exigem decisão do PO. TEST lacrado e #38, filho D3, configuração, JornadaLocal, NAS, IBGE e workflows desabilitados preservados. Chaves seguem OFF por padrão. Nenhuma autorização HML ou PROD.

**Estado.** Implementação instrumental em validação, com resultados e consumo a registrar na #1931. O aceite DEV da release é histórico e não certifica capacidade de escala.
