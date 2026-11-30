# M1 — recusa antecipada de credencial Tipo incompatível

**28/11/2026.** Incremento técnico autorizado de continuidade M1a/M1b/M1c, PR #1948, requisito #1194. Não é uma nova decisão do PO nem modifica a decisão de escopo AA01/CRA1 ou os índices na #1946. GOV-DOC-01.

O serviço `SqlIngestionService.ReceivePackageAsync` agora recusa, antes de abrir conexão SQL, adquirir `applock` ou gravar Bronze, requisição BENEFICIO/SERVICO cuja natureza ou código do manifesto não correspondam ao recurso vinculado e autorizado no contexto autenticado. O erro utiliza `IngestionAccessDeniedException`, com tratamento HTTP 403 preexistente. A credencial GESTOR conserva seu caminho anterior.

A checagem é de defesa em profundidade e NÃO substitui autenticação, scopes, catálogo ativo, versão contratual, sistema de origem ou políticas de borda. Esses controles seguem necessários; os controles de catálogo e origem ainda são consultados depois da gravação content-addressed de Bronze. Portanto não declarar ausência de objeto órfão para toda rejeição. Nenhuma permissão foi aberta: `AllowType=false`, `enviar=false`, sem fallback GESTOR.

Oito testes NUnit sem SQL verificam rejeição por natureza, código, conjunto autorizado e manifesto cadastral em contexto Tipo. Dependências SQL e Bronze deliberadamente nulas permitem comprovar a ordem da rejeição quando executados, mas não provam recebimento positivo nem persistência física.

**Estado:** mudança funcional e teste submetidos na branch #1948, ainda requerem CI do SHA exato. Testes SQL de pertencimento e concorrência, prova HTTP→Gold/Serving, catálogo, Resultado.Api e Apoio permanecem pendentes. Não considerar M1a/M1b/M1c concluídos, não mesclar nem ativar ambiente. Divergências de formato CRA1 continuam registradas nos relatórios anteriores.

## Decisão superveniente de congelamento M1 — PO 28/11/2026

Prevalece [GOV-M1-CONGELAMENTO-FASE-A-20261128](Decisao_GOV_M1_Congelamento_Fase_A_20261128.md): exclusivamente remover a ambiguidade CS0121 do teste NUnit, comprovar compilação no SHA resultante e registrar resultado; nenhum desenvolvimento adicional na PR #1948 até fechar Fase A. Outra falha é relatada sem correção expansiva. O §4.2 decidirá a posição no caminho crítico; a funcionalidade M1 continua exigida para E2E integral. Não converter CI ainda em execução em PASS.

## Retomada da #1948 em 30/11

DECIDIDO PELO EXECUTOR POR DELEGAÇÃO conforme o inventário §4.2 integrado em c56349abb. Reutilizar a PR e reconciliar a master. O HEAD 8679e3290 reproduziu localmente os dois CS0618 que reprovaram a CI 46210983080/1. O tipo do delegado foi atualizado para Func<Task> mantendo a chamada, o tipo da exceção e as oito combinações do teste. A compilação após a mudança teve zero avisos e erros. A bateria dirigida na worktree descartável executou 115 testes, todos aprovados, incluindo as oito negativas pré-Bronze. A verificação de pertencimento em SQL real e o aceite por recurso têm evidências próprias pendentes. Os registros do congelamento anterior são históricos.
