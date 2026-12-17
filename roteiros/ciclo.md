# Roteiro do ciclo (rotina na nuvem — 08:00 e 13:00, America/Sao_Paulo)

Siga na ordem. Os arquivos de trabalho ficam em `trabalho/` (ignorado pelo git). Não faça commit nem push
de nada em `trabalho/`. **Nunca enviar candidatura nesta fase.**

**Se qualquer passo falhar** (conector fora, Notion indisponível, comando com erro, limite de uso chegando):
rode `python -m agente.telegram falha "passo N: <motivo em poucas palavras>"` e pare. Não invente dados para
completar o ciclo.

1. Preparar: `python -m pip install -r requirements.txt` se ainda não estiver instalado (use `python -m pip`,
   não `pip`: na nuvem o `pip` pertence a outro Python); apagar `trabalho/` se existir e criar
   `trabalho/brutos` e `trabalho/analises`.
2. **Não leia nem escreva no Notion por conta própria** (nem pelo conector): o passo 4 lê as vagas já vistas e
   o passo 7 cria as linhas, pela API, sem você copiar nada. Nunca escreva à mão `trabalho/vistas.json`.
3. **Não busque vagas por conta própria.** O passo 4 busca sozinho na Gupy e no LinkedIn. Não chame
   `search_jobs`, e **nunca** escreva, copie ou monte à mão `trabalho/brutos/gupy.json`, links ou ids de vaga.
4. `python -m agente.ciclo preparar` — lê as vagas já vistas no Notion, busca as vagas e gera `trabalho/novas.json`,
   `trabalho/pre_descartadas.json` e `trabalho/falhas.json`. Pode demorar vários minutos: rode com timeout de
   600000 ms e não rode de novo enquanto não terminar (cada execução gasta crédito do Apify). Leia a saída.
   Confira:
   - Se a saída começar com `ERRO notion`, trate como falha (veja o topo) e informe a mensagem.
   - `linhas_notion` e `vistas`: se `linhas_notion` for maior que 0 e `vistas` for 0, trate como falha.
   - `falhas`: se houver um item começando com `gupy`, trate como falha (veja o topo) e informe o motivo que
     veio entre parênteses. Não tente buscar pelo conector no lugar. Falha só do `linkedin` não para o ciclo:
     siga em frente e repita o motivo na resposta final.
5. Analise cada vaga de `trabalho/novas.json` (a descrição já vem no arquivo; leia poucas vagas por vez, sem
   imprimir o arquivo inteiro). Só se `descricao` vier vazia e `fonte` for `gupy`, chame `get_job_by_id` da
   Gupy com `id_fonte`. Siga `roteiros/analisar-vaga.md` e grave a análise em `trabalho/analises/<arquivo>`,
   usando o campo `arquivo` da própria vaga. Se não conseguir analisar uma vaga (descrição indisponível,
   limite de uso chegando), **não grave o arquivo**: ela fica para o próximo ciclo, sem linha no painel.
6. `python -m agente.ciclo pontuar` — gera `trabalho/resultados.json`, `trabalho/contagens.json` e
   `trabalho/material_pendente.json`. Se `material_pendente.json` tiver itens, siga `roteiros/material.md` e
   grave `trabalho/material/<arquivo>` para cada um; depois rode `python -m agente.ciclo material`. Se a saída
   listar `invalidos`, corrija **uma vez** cada arquivo citado (o motivo vem na mensagem) e rode `material` de
   novo; o que continuar inválido fica sem material (não é falha do ciclo). Se faltar limite de uso, pule o
   material: as linhas são gravadas sem ele.
7. `python -m agente.ciclo gravar` — cria no Notion uma linha por item de `trabalho/resultados.json`. Leia a
   saída: `faltam` deve ser 0 e `erros` vazio. `antigas_descartadas` é a limpeza automática de vagas abertas
   antigas e não enviadas (só informe o número; aviso de limpeza não é falha). Se vier `ERRO notion` ou `erros` não vazio, rode o comando
   **mais uma vez** (ele pula as linhas já criadas, não duplica); se falhar de novo, trate como falha.
   Não crie, altere nem apague linhas pelo conector.
8. `python -m agente.ciclo resumo --enviar` — envia o resumo ao Telegram. Na resposta final, use as contagens
   exatamente como o comando imprimiu; não recalcule de cabeça.
