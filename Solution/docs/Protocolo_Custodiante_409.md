# #409 · Protocolo local do custodiante · 23/12/2026

> **27/12/2026.** [Dossiê institucional da #409](Dossie_Medicao_409_20261227.md). Minuta para análise, sem permissão de acesso ou envio.

**Somente ensaio sintético autorizado.** A medição institucional depende do PO e do controlador. Antes de usar qualquer dado pessoal, revisar o [método e contrato de entrada](Medicao_Homonimos_409_20261223.md) e obter autorização específica. O kit não precisa de banco, rede, modelo, credencial ou gabarito do Jornada.

**Checklist do PO e do controlador** · [LGPD](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) e [orientação da ANPD sobre RIPD](https://www.gov.br/anpd/pt-br/canais_atendimento/agente-de-tratamento/relatorio-de-impacto-a-protecao-de-dados-pessoais-ripd)

- [ ] Documentar finalidade, necessidade de cada campo, controlador, operadores, encarregado, base legal aplicável, dados sensíveis e de crianças, transparência, direitos e condições do compartilhamento (#379).
- [ ] Avaliar riscos, inclusive vinculação, pequenas Secretarias e diferenciação entre publicações. Documentar a avaliação de necessidade do RIPD, responsáveis, mitigação e risco residual. Elaborar e revisar o RIPD quando aplicável. Confirmar a aplicação do mínimo municipal de dez, revisar risco de recomposição, aprovar destinatários, retenção, descarte e resposta a incidentes.
- [ ] Fixar período e universo, fontes e sistemas, seleção, qualidade da chave, ordenação e deduplicação, censura de seguimento, ausências e vieses. Registrar SHA da ferramenta, versão das referências e responsável pela revisão em ata local separada.

**Preparo.** Em ambiente sem dados, compilar o commit aprovado com .NET 10 e testar conforme o método. Levar ao ambiente isolado somente o binário com dependências e a referência pública verificada. Manter a estrutura relativa a `Solution`. Usar conta sem privilégios, volume protegido, sem sincronização, telemetria, dumps ou registro da entrada. A tabela que relaciona S00–S99 às Secretarias fica local.

**Execução** em diretório privado, com arquivo novo. O custodiante monta o JSONL localmente, com a chave substituída por ordinal após o agrupamento. Nunca colar conteúdo no terminal, chamado ou GitHub.

```sh
umask 077
set -euC
kit=tools/Homonimos409/bin/Release/net10.0/Homonimos409.dll
dotnet "$kit" measure < entrada.jsonl > agregado.json
dotnet "$kit" verify < agregado.json
```

**Data por CPF, 24/12.** Manter todas as versões deduplicadas e o CPF apenas no processamento local. Para ano inválido usar Birth nulo e InvalidBirthYear verdadeiro. Conferir cpfBirthPairs na ordem igual, parcial, totalmente divergente, ausente, padrão. Padrão prevalece sobre ausência. Não liberar totais complementares. Ver [classes e supressão](Medicao_Homonimos_409_20261223.md).

**Possíveis gêmeos, 24/12.** Conferir cpfTwinPairs na ordem prenome igual, parecido e diferente. Fixar a ordem das unidades e versões antes da leitura. Exigir mãe completa, data igual e CPFs válidos distintos. Avaliar datas convencionais, homônimas e falta de CPF como vieses. Não inferir parentesco, liberar total ou reconstruir células.

**Custo G4, 24/12.** Para o mesmo CPF válido, mãe completa e nascimento iguais, conferir `cpfG4Pairs` por par de versões deduplicadas na ordem igual, parecido, diferente e contido. O possível composto parcial tem precedência. Exigir dez pares e dez CPFs por célula, sem total recuperável. [Interpretação e limites](Medicao_Homonimos_409_20261223.md#custo-potencial-de-g4-por-cpf--po-24122026--409).

**Conferência.** Exigir códigos zero. Espera-se um objeto JSON compacto com vetores de faixas de dez inteiros ou `null`. Um limite inferior v é múltiplo de dez e designa v até v+9. Recusar valores abaixo de dez ou células recuperáveis por total, diferença, sobreposição ou comparação de edições. Preferir as faixas amplas `.coarse` quando houver coincidências raras. O verificador é silencioso no sucesso. Reexecutar localmente sobre a mesma entrada selada e comparar os bytes. Conferir manualmente as somas, a ausência de linhas individuais, nomes, datas, chaves, códigos livres e células recuperáveis por subtração, inclusive contra publicações anteriores. Uma célula suprimida não autoriza inferir zero. Havendo dúvida ou erro, reter a saída e comunicar apenas o código. Só liberar o agregado aprovado, sem entrada, logs ou material de apoio. Registrar a revisão e confirmar o descarte no prazo aprovado.
