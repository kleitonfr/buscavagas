# Roteiro do ciclo (rotina na nuvem — 08:00 e 13:00, America/Sao_Paulo)

Siga na ordem. Os arquivos de trabalho ficam em `trabalho/` (ignorado pelo git). Não faça commit nem push
de nada em `trabalho/`. **Nunca enviar candidatura nesta fase.**

**Se qualquer passo falhar** (conector fora, Notion indisponível, comando com erro, limite de uso chegando):
rode `python -m agente.telegram falha "passo N: <motivo em poucas palavras>"` e pare. Não invente dados para
completar o ciclo.

1. Preparar: `python -m pip install -r requirements.txt` se ainda não estiver instalado (use `python -m pip`,
   não `pip`: na nuvem o `pip` pertence a outro Python); apagar `trabalho/` se existir e criar
   `trabalho/brutos` e `trabalho/analises`.
2. Vistas: consultar o banco "Vagas" do Notion (`notion.data_source_id` em `config/regras.yaml`) selecionando
   **só** as colunas **Chave** e **ID fonte** das linhas cuja **Encontrada** está nos últimos 30 dias. Se a
   resposta vier paginada (`has_more`), continue até o fim. Grave em `trabalho/vistas.json` uma lista JSON de
   strings com todos os valores (Chave e ID fonte de cada linha). Anote quantas linhas vieram.
3. Gupy: para cada termo de `termos_busca` (todas as frentes) e cada empresa de `empresas_alvo` (como
   `careerPageName`), chamar `search_jobs` da Gupy com `sortBy="publishedDate"` (mais recentes primeiro), `limit=5`,
   `jobTypes` = `gupy_tipos` separados por vírgula, `workplaceTypes` = `modalidades` separados por vírgula e
   `excludeIds` = os ids numéricos das chaves `gupy:<id>` de `trabalho/vistas.json`, separados por vírgula.
   Concatenar todos os `data.data` numa única lista JSON em `trabalho/brutos/gupy.json`, **sem o campo
   `description`** (copie só `id`, `name`, `careerPageName`, `publishedDate`, `city`, `state`, `jobUrl`,
   `workplaceType`, `isConfidentialCareerPage` e `salary`). A descrição só é buscada no passo 5, e só para as
   vagas que passarem no pré-filtro — copiar todas as descrições gasta muito do limite de uso.
4. `python -m agente.ciclo preparar` — gera `trabalho/novas.json`, `trabalho/pre_descartadas.json` e
   `trabalho/falhas.json`. Leia a saída. Confira o campo `vistas`: se for 0 mas o passo 2 trouxe linhas, a
   lista de vistas foi gravada errada — trate como falha (veja o topo).
5. Para cada vaga de `trabalho/novas.json`: se `descricao` estiver vazia e `fonte` for `gupy`, chame
   `get_job_by_id` da Gupy com `id_fonte` para ler a descrição. Depois siga `roteiros/analisar-vaga.md` e grave
   a análise em `trabalho/analises/<arquivo>`, usando o campo `arquivo` da própria vaga. Se não conseguir
   analisar uma vaga (descrição indisponível, limite de uso chegando), **não grave o arquivo**: ela fica para
   o próximo ciclo, sem linha no painel.
6. `python -m agente.ciclo pontuar` — gera `trabalho/resultados.json` e `trabalho/contagens.json`.
7. Criar no Notion uma linha por item de `trabalho/resultados.json` (`notion-create-pages` no banco "Vagas",
   em lotes de até 50, com o campo `propriedades` exatamente como veio). Não altere nem apague linhas
   existentes.
8. `python -m agente.ciclo resumo --enviar` — envia o resumo ao Telegram.
