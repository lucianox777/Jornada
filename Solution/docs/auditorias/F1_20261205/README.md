# Entrega do pacote externo da auditoria F1

Entrega solicitada pelo Product Owner em 05/12/2026 para desbloquear a reprodução externa da PR #2027, rastreada na issue #1851. O ZIP é idêntico ao anexo entregue na conversa: 104.726 bytes, 15 membros e SHA-256 conferido antes da gravação.

- Pacote: `auditoria_causal_jornada_20261205.zip`
- SHA-256: `251bbf008fdba4f4bb1978425ecb27997801afc8d6223b65fed25e759729f673`
- Revisão histórica auditada: `39d1631a3da64ac019bfb058a993e977ab2447b9`

A etapa de publicação somente reuniu os bytes originais: textos anexados, cinco arquivos oficiais na revisão fixada e três artefatos agregados públicos já existentes. O hash final comprova identidade do ZIP completo. Não executou a auditoria, SQL, .NET, calibração ou medição científica.

## Reprodução pelo Codex

Extrair o ZIP em diretório isolado. Na pasta `auditoria_causal_jornada`, executar `python run_audit.py` com Python 3.10 ou superior. Resultado histórico esperado: `TOTAL=41 PASS=40 FAIL=1`, saída 1. O FAIL preserva a contraprova F1; não modificar a cópia histórica para fazê-la passar. Em seguida, aplicar a contraprova ao verificador corrigido da PR #2027.

Esta entrega não integra nem aprova a PR #2027, não altera critérios ou limites e não resolve as 56 diferenças causais. O branch é de entrega de evidências; a master permanece inalterada.
