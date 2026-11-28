# Roteiro do ciclo (rotina na nuvem — 08:00 e 13:00, America/Sao_Paulo)

Siga na ordem. Os arquivos de trabalho ficam em `trabalho/` (ignorado pelo git). Não faça commit nem push
de nada em `trabalho/`. **Nunca enviar candidatura nesta fase.**

1. Preparar: `pip install -r requirements.txt` se ainda não estiver instalado; criar `trabalho/brutos` e
   `trabalho/analises`.
2. Vistas: consultar o banco "Vagas" do Notion (`notion.data_source_id` em `config/regras.yaml`) e gravar em
   `trabalho/vistas.json` a lista com os valores de **Chave** e **ID fonte** das linhas cuja **Encontrada**
   está nos últimos 60 dias. Formato: lista JSON de strings.
3. Gupy: para cada termo de `termos_busca` (todas as frentes) e cada empresa de `empresas_alvo` (como
   `careerPageName`), chamar `search_jobs` da Gupy com `sortBy="publishedDate"` (mais recentes primeiro), `limit=5`,
   `jobTypes` = `gupy_tipos` separados por vírgula, `workplaceTypes` = `modalidades` separados por vírgula e
   `excludeIds` = os ids numéricos das chaves `gupy:<id>` de `trabalho/vistas.json`, separados por vírgula.
   Concatenar todos os `data.data` numa única lista JSON em `trabalho/brutos/gupy.json`, **sem o campo
   `description`** (copie só `id`, `name`, `careerPageName`, `publishedDate`, `city`, `state`, `jobUrl`,
   `workplaceType`, `isConfidentialCareerPage` e `salary`). A descrição só é buscada no passo 5, e só para as
   vagas que passarem no pré-filtro — copiar todas as descrições gasta muito do limite de uso.
4. `python -m agente.ciclo preparar` — gera `trabalho/novas.json`, `trabalho/pre_descartadas.json` e
   `trabalho/falhas.json`. Leia a saída.
5. Para cada vaga de `trabalho/novas.json`: se `descricao` estiver vazia e `fonte` for `gupy`, chame
   `get_job_by_id` da Gupy com `id_fonte` para ler a descrição. Depois siga `roteiros/analisar-vaga.md` e grave
   `trabalho/analises/<nome_arquivo(chave)>.json`. Não pule vaga: se não conseguir analisar, não grave o arquivo
   (ela vira "Erro na análise").
6. `python -m agente.ciclo pontuar` — gera `trabalho/resultados.json` e `trabalho/contagens.json`.
7. Criar no Notion uma linha por item de `trabalho/resultados.json` (`notion-create-pages` no banco "Vagas",
   em lotes de até 50, com o campo `propriedades` exatamente como veio). Não altere nem apague linhas
   existentes.
8. `python -m agente.ciclo resumo --enviar` — envia o resumo ao Telegram (se as variáveis estiverem definidas).
9. Se algum passo falhar (conector fora, Notion indisponível), registre a falha no resumo final da execução
   e pare; não invente dados para completar o ciclo.
