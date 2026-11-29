# Teste de viabilidade do envio (Task 1)

Data da decisão: 2026-11-28.

**Decisão: abordagem A (envio com 1 clique)**, por preferência do usuário.

| Teste | Resultado |
|---|---|
| T1 — tarefa agendada preenche formulário | Não executado: o usuário não encontrou o Cowork no Claude Desktop |
| T2 — com a tela apagada | Não executado (só importa para o envio agendado) |
| T3 — PC suspenso, acordado pelo Agendador | Não executado (só importa para o envio agendado) |
| T4 — disparo pelo celular | Não executado; fica para a Fase 3 |

PC: aparenta ser notebook (o Windows detecta bateria), com suspensão S3 disponível. A versão do Claude
Desktop não foi registrada. Nenhuma configuração de energia ou de entrada do Windows foi alterada.

**Em aberto para a Fase 3:** qual ferramenta preenche os formulários no Chrome (Cowork, se disponível, ou
Claude Code com a extensão Claude in Chrome). Nenhuma das duas foi testada. `scripts/manter-acordado.ps1`
não é necessário na abordagem A.
