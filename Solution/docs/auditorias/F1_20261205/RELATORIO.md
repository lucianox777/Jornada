# Jornada do Cidadão — auditoria independente do recibo causal

**Data:** 05/12/2026  
**Repositório:** `lucianox777/Jornada`  
**Revisão auditada:** `39d1631a3da64ac019bfb058a993e977ab2447b9`  
**Escopo:** execução local de verificadores Python e auditoria de agregados publicados. **Não é uma reprodução física HTTP → SQL → Processor → Runner → Gold/Serving.**

## Conclusão executiva

Executei **41 verificações locais: 40 passaram e uma demonstrou uma lacuna de reconciliação no verificador secundário de recibos**. A função original `verify_order` rejeita corretamente o recibo histórico da ordem A com `INCREMENTAL_ORDER_CAUSAL_INCOMPLETE`.

O resultado histórico permanece: **23.161 diferenças comparadas, 23.105 conformes, nenhuma classificada como incompatível e 56 sem explicação comprovada**. Esta auditoria não resolve a causa individual das 56 diferenças, não concede aceite, não altera o modelo e não autorizou nem disparou execução remota.

### Achado F1 — reconciliação incompleta dos resumos com os componentes

**Prioridade sugerida:** corrigir junto da próxima revisão instrumental. É uma deficiência de robustez da verificação independente, não evidência de falso aceite ocorrido.

**Local:** `Solution/scripts/incremental_p3_target_receipts.py`, função `verify_order`, linhas 63–70 da revisão auditada.

O código confere a quantidade total de remoções e adições, a igualdade entre os resumos de cobertura e a declaração de zero incompatíveis/zero não explicadas. Entretanto, não recalcula as categorias conforme/incompatível/não explicada a partir dos contadores detalhados dos sete componentes.

**Contraprova executada em uma cópia sintética na memória:**

1. Carregar o recibo original, sem alterar o ZIP publicado.
2. Manter os contadores detalhados dos componentes, incluindo as 36 diferenças não explicadas em A7 e as 20 em A8.
3. Alterar apenas as três representações resumidas de cobertura — total por corte, resumo de cada detalhe e arquivo de progresso da comparação — para declarar todas as diferenças conformes.
4. Chamar a função original `verify_order`, com `compare_cut` e `load_reference` originais.

**Observado:** a função isolada aceita a cópia contraditória, embora os componentes ainda somem 56 diferenças não explicadas. O teste que exige a rejeição dessa cópia falha. O caso está reproduzido em `run_audit.py`.

**Limites da conclusão:**

- O recibo real é internamente consistente e continua corretamente reprovado.
- Não modifiquei o artefato publicado, sua assinatura nem o workflow.
- A guarda externa de SHA-256 rejeita um ZIP alterado quando comparado ao digest original. Este controle passou.
- A função `main` também exige workflow com conclusão `success`; um teste local com metadados de execução reprovada confirmou a rejeição.
- O produtor de classificações, `incremental_p3_causal.py`, possui seu próprio somatório e guarda de reconciliação. A lacuna está na validação secundária: um resumo incorreto produzido e legitimamente assinado poderia não ser detectado por esse segundo nível, se os demais controles fossem satisfeitos.
- Não há comprovação, nesta auditoria, de que isso tenha acontecido em qualquer execução real.

**Correção proposta, somente local:** `coverage_guard.py` recalcula todas as categorias a partir dos componentes, verifica inteiros não negativos, esquema, balanço por lado (adições/remoções) e igualdade dos resumos. Rejeita a contraprova e preserva as 56 pendências do recibo original. Não transforma classificação em prova causal: as evidências privadas continuam necessárias.

## Resultados conferidos nos artefatos

| Corte | Comparadas | Conformes | Incompatíveis | Não explicadas |
|---|---:|---:|---:|---:|
| A1–A4 | 0 | 0 | 0 | 0 |
| A5 | 2.418 | 2.418 | 0 | 0 |
| A6 | 4.698 | 4.698 | 0 | 0 |
| A7 | 6.914 | 6.878 | 0 | 36 |
| A8 | 9.131 | 9.111 | 0 | 20 |
| **Total** | **23.161** | **23.105** | **0** | **56** |

São diferenças de linhas/componentes, por remoção e adição, acumuladas entre cortes. Não são 56 pessoas e não constituem uma estimativa de taxa de erro.

### Decomposição residual auditada

| Componente | A7 | A8 |
|---|---:|---:|
| Decisões por origem | 16 | 20 |
| Partições | 2 | 0 |
| Pendências | 1 | 0 |
| Vigência/índice | 12 | 0 |
| Efeitos publicados | 3 | 0 |
| Bases fundidas | 2 | 0 |
| Bases divididas | 0 | 0 |
| **Total** | **36** | **20** |

A7 registra cinco decisões próprias alteradas, mudança no conjunto de candidatos e evidências Gold nos cinco casos, uma passagem de abstenção para associação, um vínculo diferente e sete pares falsos introduzidos. Essas contagens localizam o problema; não comprovam a cadeia individual de blocking e composição Gold.

### Integridade e equivalência observável

- Os três ZIPs conferidos coincidem com seus SHA-256 de referência.
- As três cópias de arquivos Python utilizadas coincidem byte a byte com os blobs Git informados pelo conector.
- As duas referências JSON, reconstruídas a partir dos agregados, coincidem exatamente com seus hashes fixados e seus blobs Git.
- Comparei diretamente os **56 hashes da candidata otimizada em A** com os hashes do P3 histórico: todos coincidem.
- Recalculei as 24 comparações históricas P3/P1 com a função `compare_cut`: coincidem com os recibos.
- Nos oito cortes da candidata, os censos de qualidade, unidade individual, pendências, comparações, proteção e novas versões coincidem com o P3 medido anteriormente.
- Para a referência P1 reexecutada, o artefato de progresso **declara** sete componentes coincidentes em cada corte. Ele não exporta as linhas privadas nem a lista dos hashes físicos da referência reexecutada. Não tratei essa declaração como nova recomputação independente das linhas SQL.

## Desempenho: leitura adicional dos contadores

Soma das janelas registradas na ordem A, em segundos:

| Janela | P3 histórico, run 47480324632 | P3 otimizado, run 47555926376 |
|---|---:|---:|
| Processor | 2.920,974 | 698,721 |
| Linkage | 982,566 | 963,621 |

A janela observada do Processor foi aproximadamente 76,08% menor. Isso reforça a evidência de melhora na ordem A. São execuções diferentes e a janela inclui observação/polling; não é medida exclusiva de CPU ou SQL, nem prova de desempenho em C, B ou 100k. A causalidade da otimização e seus limites continuam vinculados às provas e aos controles do projeto.

## O que foi realmente executado

O ambiente local dispõe de Python e Git; não foram encontrados .NET, Docker, Podman, `sqlcmd` nem socket Docker. Não houve chamada a SQL Server, reprodução do modelo, processamento da seed 355, acesso a dados privados de custódia ou uso do runner do GitHub.

As funções `verify_order`, `archive` e `main` foram extraídas pela AST do arquivo oficial preservado, sem reescrever seus corpos. `compare_cut`, `load_reference`, `require` e `metrics` foram executadas das cópias oficiais. Os testes de transporte/metadata usam adaptadores locais declarados; não fazem chamadas de rede. Não foi executada a suíte completa do repositório nem todo o classificador causal que depende de testemunhos privados.

As verificações incluem integridade, reprodução da rejeição original, contagens e comparações históricas, 12 controles de adulteração de envelope/ciência, testes de guarda do ZIP e de run reprovada, seis verificações da proteção adicional proposta e cinco cenários de censo sintético.

**A extensão sugerida de rastreamento por chave de blocking ainda não estava integrada no SHA auditado.** Não é possível aprovar uma implementação que ainda não foi examinada. A auditoria se refere exclusivamente ao estado fixado neste relatório.

## Recomendação técnica

Corrigir a reconciliação secundária junto da extensão observacional. Acrescentar o teste que exige rejeição quando os resumos dizem zero pendências, mas os componentes ainda contêm pendências. Preservar o FAIL original e as regras de aceite.

A nova coleta deve demonstrar a cadeia anterior à decisão — condição de presença/ausência do candidato, observação contribuinte da Gold, evento D4–D6, escore e vínculo — e também suas ligações intermediárias. Resumos iguais ou diferentes não bastam para inferir a causa.

Nada nesta auditoria justifica liberar C/B ou conceder aceite excepcional. A prova individual residual permanece pendente.

## Como reproduzir

Em uma pasta contendo este pacote, com Python 3.10 ou superior:

```sh
python run_audit.py
```

Não são necessárias dependências externas. O programa grava `results/audit_results.json`, `results/hash_manifest.json` e `results/tests.txt`.

**Resultado esperado nesta versão:** `TOTAL=41 PASS=40 FAIL=1` e código de saída 1. O FAIL é intencionalmente preservado para demonstrar o achado F1 no código oficial não corrigido. Os testes da proteção proposta local passam. Não significa falha de instalação.

O arquivo `coverage_guard.py` é uma proposta externa para adaptação pelo Codex, não uma alteração aplicada ao projeto. As referências oficiais na pasta `official` foram preservadas; não executar o entrypoint original de verificação para despachar nada — ele não é necessário para esta auditoria.

## Rastreabilidade

- Código auditado: https://github.com/lucianox777/Jornada/tree/39d1631a3da64ac019bfb058a993e977ab2447b9
- Verificador: https://github.com/lucianox777/Jornada/blob/39d1631a3da64ac019bfb058a993e977ab2447b9/Solution/scripts/incremental_p3_target_receipts.py#L63-L70
- Resultado A: https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7444463034
- Limite do diagnóstico: https://github.com/lucianox777/Jornada/issues/1851#issuecomment-7444543331
- Artefato A: https://github.com/lucianox777/Jornada/actions/runs/47555926376/artifacts/15950331169
- P3 histórico: https://github.com/lucianox777/Jornada/actions/runs/47480324632/artifacts/15923039332
- P1 histórico: https://github.com/lucianox777/Jornada/actions/runs/47272111210/artifacts/15814452692

Todos os hashes completos estão em `results/hash_manifest.json`. Não foram alterados arquivos, issues, PRs, políticas ou autorizações no GitHub.
