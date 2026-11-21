# Fase 1 — Busca, Nota e Painel: Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Duas vezes por dia, sem o usuário fazer nada, vagas novas da Gupy e do LinkedIn (público) são analisadas contra o perfil real dele, recebem nota 0–100 com motivo, e aparecem no painel do Notion com um resumo no Telegram. Nada é enviado nesta fase.

**Architecture:** Uma rotina na nuvem do Claude Code (plano Pro) segue um roteiro em Markdown (`roteiros/ciclo.md`). O Claude faz o que exige conector ou julgamento (buscar na Gupy via conector, ler o Notion, analisar cada vaga contra o perfil e escrever JSON). Um pacote Python faz tudo o que é determinístico e testável (normalizar, deduplicar, raspar o LinkedIn público, validar a análise, calcular a nota, montar as linhas do painel, enviar o Telegram). Os dois conversam por arquivos JSON numa pasta `trabalho/` descartável.

**Tech Stack:** Python 3.11, PyYAML, BeautifulSoup4, tzdata, pytest · Claude Code routines (nuvem) · conectores claude.ai Gupy – Candidato e Notion · Telegram Bot API · GitHub (repositório privado).

**Spec:** `docs/superpowers/specs/2026-11-20-agente-candidatura-design.md`

## Global Constraints

- Custo novo: R$ 0. Nenhum serviço pago. Dependências Python permitidas: `pyyaml`, `beautifulsoup4`, `tzdata`, `pytest`.
- Python 3.11 (local: 3.11.4, Windows). Datas/horas em `America/Sao_Paulo` via `zoneinfo` (por isso `tzdata`).
- LinkedIn: só endpoints públicos `https://www.linkedin.com/jobs-guest/...`, sem login, sem cookies, User-Agent genérico de navegador sem dados pessoais, pausa ≥ 2 s entre requisições.
- Nunca inventar habilidade: uma vaga só conta requisito como coberto se apontar um `habilidade_id` que existe em `config/perfil.yaml`.
- Valores iniciais: nota de corte **65**; **5** envios por ciclo (usado na Fase 3); no máximo **40** análises por ciclo; ciclos **08:00** e **13:00** America/Sao_Paulo.
- Dados pessoais só no repositório GitHub **privado**. `trabalho/` e `privado/` no `.gitignore`. Segredos (token do Telegram) só em variáveis de ambiente, nunca no repositório.
- Localização (decisão do usuário): mora em **Caraguatatuba-SP**. Por enquanto: **remota** em qualquer lugar; **semipresencial (hybrid)** só em Caraguatatuba, São Paulo, Taubaté e São José dos Campos; **presencial (on-site) descartada**. Em `config/regras.yaml`: `modalidades: [remote, hybrid]`, `cidades: [Caraguatatuba, São Paulo, Taubaté, São José dos Campos]`.
- Todo texto que o usuário lê (painel, Telegram, motivos) em português.
- **Nenhuma candidatura é enviada nesta fase.**
- Commits terminam com `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **Vaga sem lista clara de requisitos** (descrição genérica) → não pode ganhar nota alta nem quebrar; obrigatórios contam como 0,5. Teste em Task 8 (`test_vaga_sem_requisitos`).
2. **A mesma vaga em duas fontes** (vaga do LinkedIn cujo "Candidatar-se" leva à Gupy; ou título com caixa/acento/“Jr” diferentes) → uma linha só no painel, preferindo a da Gupy. Testes em Task 4 (`test_chave_gupy_igual_entre_fontes`, `test_normalizar_*`, `test_deduplicar_prefere_gupy`).
3. **LinkedIn bloqueia ou devolve erro** (429, 999, HTML vazio — comum a partir de IPs de nuvem) → o ciclo continua com a Gupy e o resumo avisa "Fontes com falha: linkedin". Testes em Task 6 (`test_buscar_falha_http`) e Task 11 (`test_preparar_continua_sem_linkedin`).
4. **Análise do Claude malformada ou com cobertura inventada** → a vaga vira "Erro na análise", não recebe nota. Testes em Task 7 e Task 11 (`test_pontuar_todas_marca_erros`).
5. **Salário não informado / "a combinar"** → não é descartada pelo filtro de salário. Teste em Task 8 (`test_salario_nao_informado_nao_descarta`).

---

## Estrutura de arquivos

```
BuscaVagas/
  requirements.txt            dependências
  pytest.ini                  testpaths = tests
  .gitignore                  trabalho/ privado/ .venv/ __pycache__/ .pytest_cache/
  config/perfil.yaml          perfil real (Task 3)
  config/regras.yaml          regras, pesos, termos, id do Notion (Task 3, Task 9)
  curriculos/dados.md         currículo base Dados (Task 3; usado na Fase 2)
  curriculos/dev.md           currículo base Dev (Task 3; usado na Fase 2)
  agente/__init__.py
  agente/config.py            carregar/validar perfil e regras
  agente/vaga.py              modelo Vaga, normalização, chave, destino, deduplicação
  agente/fontes/__init__.py
  agente/fontes/gupy.py       converte itens do conector Gupy em Vaga
  agente/fontes/linkedin.py   busca pública do LinkedIn
  agente/analise.py           schema e validação da análise feita pelo Claude
  agente/nota.py              nota 0–100 e decisão
  agente/painel.py            linha do Notion a partir de vaga+análise+nota
  agente/telegram.py          resumo e envio
  agente/ciclo.py             CLI: preparar | pontuar | resumo
  roteiros/ciclo.md           roteiro que a rotina na nuvem segue
  roteiros/analisar-vaga.md   instruções para o Claude analisar uma vaga
  scripts/manter-acordado.ps1 mantém o Windows acordado N minutos (Task 1)
  docs/spike-resultados.md    resultado do teste do envio (Task 1)
  tests/fixtures/...          perfil/regras de teste, Gupy real, HTML real do LinkedIn, análises
  tests/test_*.py
  trabalho/                   (ignorado) arquivos de cada ciclo
  privado/entrada/            (ignorado) currículos originais do usuário
```

---

### Task 1: Teste de viabilidade do envio (manual, com o usuário)

Decide entre a abordagem **B** (envio agendado) e **A** (envio com 1 clique) do spec. Não bloqueia as Tasks 2–12; pode ser feito em paralelo, mas precisa do usuário no PC.

**Files:**
- Create: `scripts/manter-acordado.ps1`
- Create: `docs/spike-resultados.md`

- [ ] **Step 1: Escrever `scripts/manter-acordado.ps1 -Minutos <int>`**

Chama `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)` (via `Add-Type` com P/Invoke de `kernel32.dll`) e dorme `Minutos` minutos; ao sair, restaura `ES_CONTINUOUS`. Motivo: o Windows, ao ser acordado por um temporizador, volta a dormir em ~2 min sem atividade ("tempo limite de suspensão autônoma"); sem isso o ciclo seria cortado no meio. Padrão: 45 minutos.

- [ ] **Step 2: Pré-requisitos com o usuário**

Claude Desktop instalado e logado; extensão Claude in Chrome instalada e logada; Windows: *Energia → Suspender* com valor normal (ex.: 30 min), *Exigir entrada ao voltar: Nunca*, `powercfg /SETACVALUEINDEX SCHEME_CURRENT SUB_SLEEP RTCWAKE 1` e `powercfg /SETACTIVE SCHEME_CURRENT` (permitir temporizadores de despertar). Perguntar se o PC é de mesa ou notebook; em notebook, testar na tomada e com a tampa aberta.

- [ ] **Step 3: Teste T1 — tarefa agendada preenche formulário no Chrome sem ninguém**

No Cowork, criar tarefa agendada para daqui a 3 min: "Abra https://httpbin.org/forms/post no Chrome, preencha Customer name = Teste Agente, Pizza size = Medium, envie, e me diga o que a página respondeu." Usuário não toca no PC.
Esperado: o histórico da tarefa mostra a resposta do httpbin contendo `"custname": "Teste Agente"`.

- [ ] **Step 4: Teste T2 — mesmo teste com o monitor desligado**

Repetir T1 com o monitor desligado (botão do monitor ou tela apagada por energia). Esperado: igual a T1.

- [ ] **Step 5: Teste T3 — PC suspenso, acordado pelo Agendador de Tarefas**

Criar tarefa no Agendador do Windows (via `Register-ScheduledTask` com `-Settings (New-ScheduledTaskSettingsSet -WakeToRun)`) que roda `powershell -File scripts\manter-acordado.ps1 -Minutos 20` às T+10 min; tarefa do Cowork às T+12 min (mesmo pedido de T1); suspender o PC (Iniciar → Suspender).
Esperado: o PC acorda sozinho, a tarefa do Cowork roda com sucesso (sem tela de login no caminho) e o PC volta a suspender ~20 min depois.

- [ ] **Step 6: Teste T4 — disparo pelo celular**

Com o PC ligado em casa, a partir do app Claude no celular, disparar o mesmo pedido de T1 numa sessão do PC (Remote Control do Claude Code, ou o recurso equivalente do Cowork disponível na versão instalada). Esperado: a resposta do httpbin aparece no celular.

- [ ] **Step 7: Registrar e decidir**

`docs/spike-resultados.md`: tabela T1–T4 (passou/falhou, observação), data, versão do Claude Desktop, tipo de PC, e a decisão: **B** se T1 e T3 passaram; **A** caso contrário (com T4 dizendo se o clique pode ser pelo celular). Se T3 falhou mas T1 passou: B com PC acordado de 07:55 a 13:40.

- [ ] **Step 8: Commit** (após Task 2 criar o repositório)

```bash
git add scripts/manter-acordado.ps1 docs/spike-resultados.md
git commit -m "docs: resultado do teste de viabilidade do envio"
```

---

### Task 2: Repositório, esqueleto e configuração

**Files:**
- Create: `requirements.txt`, `pytest.ini`, `.gitignore`, `agente/__init__.py`, `agente/fontes/__init__.py`, `agente/config.py`
- Create: `tests/fixtures/perfil.yaml`, `tests/fixtures/regras.yaml`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces:
  - `class ErroConfig(ValueError)`
  - `@dataclass Habilidade(id: str, nome: str, sinonimos: list[str], nivel: str, evidencia: str)` — `nivel ∈ {"basico","intermediario","avancado"}`
  - `@dataclass Perfil(nome: str, cidade: str, resumo: str, habilidades: list[Habilidade], experiencias: list[dict], projetos: list[dict], formacao: list[dict])` com `ids() -> set[str]` e `habilidade(id: str) -> Habilidade | None`
  - `@dataclass Pesos(obrigatorios: int, desejaveis: int, nivel: int, frente: int, bonus_carreira_por_sinal: int, bonus_carreira_max: int)`
  - `@dataclass Regras(corte: int, niveis_aceitos: list[str], niveis_rejeitados: list[str], salario_minimo: int | None, modalidades: list[str], cidades: list[str], termos_busca: dict[str, list[str]], linkedin_local: str, gupy_tipos: list[str], empresas_alvo: list[str], max_dias_publicacao: int, max_analises_por_ciclo: int, envios_por_ciclo: int, pesos: Pesos, notion_data_source_id: str)`
  - `carregar_perfil(caminho: Path) -> Perfil`, `carregar_regras(caminho: Path) -> Regras`
  - CLI: `python -m agente.config verificar <pasta>` → imprime `OK` e sai 0, ou imprime o erro e sai 1.

Formato YAML: `regras.yaml` tem as chaves de `Regras` no topo, com `pesos:` aninhado e `notion: {data_source_id: ...}`. Valores padrão quando ausentes: `corte 65`, `max_dias_publicacao 7`, `max_analises_por_ciclo 40`, `envios_por_ciclo 5`, `linkedin_local "Brasil"`, `gupy_tipos ["vacancy_type_effective","vacancy_type_trainee"]`, pesos `55/15/15/15`, bônus `5` por sinal até `10`.

Fixtures: `perfil.yaml` com habilidades `sql`, `python`, `power_bi`, `excel` (com evidência); `regras.yaml` com `salario_minimo: 3000`, `cidades: ["São Paulo"]`, `modalidades: [remote, hybrid, on-site]`, `niveis_aceitos: [junior, pleno]`, `niveis_rejeitados: [senior, especialista, lideranca]`, termos `dados: ["analista de dados"]`, `dev: ["desenvolvedor junior"]`.

- [ ] **Step 1: Inicializar repositório**

`git init -b main`; criar `.gitignore`, `requirements.txt` (`pyyaml`, `beautifulsoup4`, `tzdata`, `pytest`), `pytest.ini` (`[pytest]\ntestpaths = tests`); `python -m venv .venv`; `.venv\Scripts\pip install -r requirements.txt`.
Esperado: `.venv\Scripts\python -m pytest` roda e diz "no tests ran".

- [ ] **Step 2: Testes que falham**

```python
def test_carrega_exemplos():
    p = carregar_perfil(FIX / "perfil.yaml")
    r = carregar_regras(FIX / "regras.yaml")
    assert p.habilidade("sql").nome == "SQL"
    assert "power_bi" in p.ids()
    assert r.corte == 65 and r.pesos.obrigatorios == 55 and r.salario_minimo == 3000

def test_rejeita_habilidade_sem_evidencia(tmp_path): ...   # pytest.raises(ErroConfig, match="evidencia")
def test_rejeita_ids_duplicados(tmp_path): ...             # match="duplicad"
def test_rejeita_nivel_invalido(tmp_path): ...             # nivel "expert" → match="nivel"
def test_pesos_principais_somam_100(tmp_path): ...         # 50/15/15/15 → match="100"
def test_padroes_quando_ausentes(tmp_path): ...            # regras só com termos_busca → corte 65, max_analises 40, envios 5
```

- [ ] **Step 3: Rodar e ver falhar** — `.venv\Scripts\python -m pytest tests/test_config.py -v` → FAIL (ImportError).

- [ ] **Step 4: Implementar `agente/config.py`** com as interfaces acima e o CLI `verificar`.

- [ ] **Step 5: Rodar e ver passar** — mesmo comando → 6 passed. E `python -m agente.config verificar tests/fixtures` → `OK`.

- [ ] **Step 6: Criar repositório GitHub privado e enviar**

Via conector GitHub (`create_repository`, nome `buscavagas`, `private: true`); `git remote add origin <url>`; commit; `git push -u origin main` (o Git Credential Manager pode abrir o navegador para login — o usuário conclui). Esperado: repositório visível como **Private** no GitHub. Commitar também `docs/superpowers/` (spec e este plano).

```bash
git add .
git commit -m "feat: esqueleto do projeto e carregamento de configuração"
git push -u origin main
```

---

### Task 3: Perfil e regras reais (com o usuário)

**Files:**
- Create: `config/perfil.yaml`, `config/regras.yaml`, `curriculos/dados.md`, `curriculos/dev.md`

**Interfaces:**
- Consumes: `python -m agente.config verificar config` (Task 2)

- [ ] **Step 1: Usuário coloca os currículos atuais em `privado/entrada/`** (PDF/DOCX; pasta ignorada pelo git).

- [ ] **Step 2: Rascunhar `config/perfil.yaml`** a partir dos currículos: cada habilidade com `id`, `nome`, `sinonimos` (ex.: Power BI → "dashboards", "DAX"), `nivel` e `evidencia` (onde se comprova: emprego, projeto, curso). Experiências, projetos e formação como listas de dicionários com `titulo`, `onde`, `periodo`, `descricao`.

- [ ] **Step 3: Perguntar ao usuário, numa mensagem, só o que os currículos não dizem:** salário mínimo; (modalidades e cidades já decididas — ver Global Constraints; só confirmar se quer acrescentar cidades vizinhas como Ubatuba, São Sebastião, Ilhabela ou Jacareí); se **estágio** e **trainee** entram (padrão do plano: não rejeitados, mas com encaixe de nível 0,5); empresas-alvo; termos de busca extras por frente. Montar `config/regras.yaml` (`notion.data_source_id` fica vazio até a Task 9).

- [ ] **Step 4: Revisão de honestidade** — mostrar ao usuário a lista `habilidade → nível → evidência` e corrigir até ele confirmar que nada está exagerado. É a única fonte de verdade da nota e dos currículos ajustados.

- [ ] **Step 5: Currículos base** — `curriculos/dados.md` e `curriculos/dev.md` em Markdown, só com conteúdo do perfil, cada um priorizando sua frente. Usuário aprova.

- [ ] **Step 6: Verificar** — `python -m agente.config verificar config` → `OK`.

- [ ] **Step 7: Commit**

```bash
git add config/ curriculos/
git commit -m "feat: perfil, regras e currículos base"
```

---

### Task 4: Modelo de vaga, chave e deduplicação

**Files:**
- Create: `agente/vaga.py`
- Test: `tests/test_vaga.py`

**Interfaces:**
- Produces:
  - `@dataclass Vaga(fonte: str, id_fonte: str, titulo: str, empresa: str, cidade: str | None, modalidade: str | None, url: str, url_candidatura: str | None, destino: str, descricao: str, publicada_em: str | None, salario_min: float | None, salario_max: float | None)` — `fonte ∈ {"gupy","linkedin"}`; `modalidade ∈ {"remote","hybrid","on-site", None}`; `destino ∈ {"gupy","site_carreira","linkedin_simplificada","desconhecido"}`; `publicada_em` ISO `YYYY-MM-DD`
  - `Vaga.chave() -> str`, `Vaga.id_alternativo() -> str` (`f"{'li' if fonte=='linkedin' else fonte}:{id_fonte}"`), `Vaga.para_dict() -> dict`, `Vaga.de_dict(d: dict) -> Vaga`
  - `normalizar(texto: str | None) -> str`
  - `extrair_id_gupy(url: str | None) -> str | None`
  - `classificar_destino(url: str | None) -> str`
  - `deduplicar(vagas: list[Vaga], vistas: set[str]) -> list[Vaga]`
  - `nome_arquivo(chave: str) -> str`

Regras:
- `normalizar`: minúsculas, sem acentos (NFKD), tudo que não é letra/número vira espaço, espaços colapsados; tokens `jr→junior`, `pl→pleno`, `sr→senior`.
- `chave`: se `extrair_id_gupy(url_candidatura or url)` achar id → `f"gupy:{id}"`; senão `f"txt:{normalizar(empresa)}|{normalizar(titulo)}|{normalizar(cidade)}"`.
- `extrair_id_gupy`: só para host terminando em `gupy.io`; aceita `/jobs/<dígitos>`, `/job/<dígitos>` e `/job/<base64 de JSON com jobId>`.
- `classificar_destino`: `None` → `"desconhecido"`; host `*.gupy.io` → `"gupy"`; host contendo algum de `myworkdayjobs.com, greenhouse.io, lever.co, inhire.app, solides.jobs, kenoby.com, recrutei.com.br, abler.com.br, pandape.com.br, 99jobs.com, smartrecruiters.com, breezy.hr, taleo.net` → `"site_carreira"`; qualquer outro → `"desconhecido"`.
- `deduplicar`: descarta vagas cuja `chave()` ou `id_alternativo()` está em `vistas`; entre duplicadas pela chave, mantém a de `fonte == "gupy"`, senão a primeira; preserva a ordem da primeira ocorrência.
- `nome_arquivo`: primeiros 16 caracteres hex do SHA-1 da chave.

- [ ] **Step 1: Testes que falham**

```python
URL_MCP = "https://finx.gupy.io/job/eyJqb2JJZCI6MTI5MDMzMjYsInNvdXJjZSI6Im1jcF9jYW5kaWRhdGUifQ==?jobBoardSource=mcp_candidate"

def test_normalizar_caixa_acento_abreviacao():
    assert normalizar("ANALISTA DE DADOS JR") == normalizar("Analista de Dados Júnior") == "analista de dados junior"

def test_extrair_id_gupy():
    assert extrair_id_gupy(URL_MCP) == "12903326"
    assert extrair_id_gupy("https://acme.gupy.io/jobs/12903326?jobBoardSource=linkedin") == "12903326"
    assert extrair_id_gupy("https://example.com/jobs/1") is None

def test_chave_gupy_igual_entre_fontes():
    g = vaga(fonte="gupy", id_fonte="12903326", url=URL_MCP, destino="gupy")
    l = vaga(fonte="linkedin", id_fonte="401", url="https://www.linkedin.com/jobs/view/401",
             url_candidatura="https://finx.gupy.io/jobs/12903326?jobBoardSource=linkedin", destino="gupy")
    assert g.chave() == l.chave() == "gupy:12903326"

def test_chave_texto():
    v = vaga(empresa="ACME S.A.", titulo="Analista de Dados Jr", cidade="São Paulo", url="https://x.com/1", destino="desconhecido")
    assert v.chave() == "txt:acme s a|analista de dados junior|sao paulo"

def test_classificar_destino():
    assert classificar_destino("https://acme.gupy.io/jobs/1") == "gupy"
    assert classificar_destino("https://acme.wd1.myworkdayjobs.com/x") == "site_carreira"
    assert classificar_destino("https://boards.greenhouse.io/acme/jobs/1") == "site_carreira"
    assert classificar_destino("https://acme.com.br/carreiras") == "desconhecido"
    assert classificar_destino(None) == "desconhecido"

def test_deduplicar_prefere_gupy_e_respeita_vistas():
    # [linkedin→gupy:1, gupy:1, txt:b, li:9 (vista)] com vistas={"li:9"} → [gupy:1 (fonte gupy), txt:b]

def test_nome_arquivo_estavel():
    assert nome_arquivo("gupy:1") == nome_arquivo("gupy:1") and len(nome_arquivo("gupy:1")) == 16

def test_ida_e_volta_dict():
    assert Vaga.de_dict(v.para_dict()) == v
```

(`vaga(**kw)` é um helper do teste com valores padrão para os demais campos.)

- [ ] **Step 2: Rodar e ver falhar** — `python -m pytest tests/test_vaga.py -v` → FAIL.
- [ ] **Step 3: Implementar `agente/vaga.py`** com as regras acima.
- [ ] **Step 4: Rodar e ver passar** — 8 passed.
- [ ] **Step 5: Commit** — `git commit -m "feat: modelo de vaga, chave e deduplicação"`

---

### Task 5: Fonte Gupy

**Files:**
- Create: `agente/fontes/gupy.py`, `tests/fixtures/gupy_busca.json`
- Test: `tests/test_gupy.py`

**Interfaces:**
- Consumes: `Vaga`, `classificar_destino` (Task 4)
- Produces: `de_gupy(item: dict) -> Vaga`, `carregar_gupy(caminho: Path) -> list[Vaga]` (arquivo = **lista JSON de itens** de `search_jobs`, isto é, a concatenação de `data.data` de cada chamada)

Mapeamento: `id_fonte=str(id)`, `titulo=name`, `url=url_candidatura=jobUrl`, `destino="gupy"`, `descricao=description`, `cidade=city` (ou `None`), `modalidade=workplaceType`, `publicada_em=publishedDate[:10]`, `salario_min/max` de `salary.min/max` quando `salary.status ∈ {"disclosed","range"}`, senão `None`. `empresa = careerPageName`, exceto quando `normalizar(careerPageName) ∈ {"oportunidades","carreiras","vagas","trabalhe conosco","careers","jobs"}` → subdomínio de `jobUrl` (`bancorbras.gupy.io` → `"bancorbras"`).

- [ ] **Step 1: Fixture** — salvar em `tests/fixtures/gupy_busca.json` a lista com os 2 itens reais de `search_jobs(term="analista de dados júnior", limit=2, sortBy="publishedDate")` (ids 12903326 e 12848395). Se o conector devolver outros itens no momento, usar os que vierem e ajustar os valores esperados abaixo a eles, mantendo um item com salário em faixa e outro sem salário e sem cidade.

- [ ] **Step 2: Testes que falham**

```python
def test_item_com_faixa_salarial():
    v = carregar_gupy(FIX / "gupy_busca.json")[0]
    assert (v.titulo, v.empresa, v.cidade, v.modalidade) == ("Marketing - Analista Junior de Dados & IA", "Finx", "Ribeirão Preto", "on-site")
    assert (v.salario_min, v.salario_max, v.publicada_em, v.destino) == (2500, 3500, "2026-11-17", "gupy")
    assert v.chave() == "gupy:12903326"

def test_item_sem_salario_sem_cidade_pagina_generica():
    v = carregar_gupy(FIX / "gupy_busca.json")[1]
    assert v.empresa == "bancorbras" and v.cidade is None and v.modalidade == "remote"
    assert v.salario_min is None and v.salario_max is None
```

- [ ] **Step 3: Rodar e ver falhar.** - [ ] **Step 4: Implementar.** - [ ] **Step 5: Rodar e ver passar** (2 passed).
- [ ] **Step 6: Commit** — `git commit -m "feat: fonte Gupy"`

---

### Task 6: Fonte LinkedIn (pública, sem login)

**Files:**
- Create: `agente/fontes/linkedin.py`
- Create: `tests/fixtures/linkedin_lista.html`, `tests/fixtures/linkedin_detalhe_simplificada.html`, `tests/fixtures/linkedin_detalhe_externa.html`
- Test: `tests/test_linkedin.py`

**Interfaces:**
- Consumes: `Vaga`, `classificar_destino`, `normalizar` (Task 4)
- Produces:
  - `url_busca(termo: str, local: str, horas: int = 24, inicio: int = 0) -> str` → `https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=<termo>&location=<local>&f_TPR=r<horas*3600>&start=<inicio>` (com `urllib.parse.quote`)
  - `url_detalhe(id_vaga: str) -> str` → `https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/<id>`
  - `obter_html(url: str) -> str` (urllib, User-Agent genérico de navegador, timeout 20 s; levanta exceção em HTTP ≠ 200)
  - `parse_lista(html: str) -> list[dict]` com chaves `id, titulo, empresa, local, url, publicada_em`
  - `parse_detalhe(html: str) -> dict` com chaves `descricao: str, simplificada: bool, url_candidatura: str | None`
  - `buscar(termos: list[str], local: str, vistas: set[str], obter: Callable[[str], str] = obter_html, pausa: float = 2.0, max_detalhes: int = 40) -> tuple[list[Vaga], list[str]]` — devolve `(vagas, falhas)`; `falhas == ["linkedin"]` se qualquer requisição falhar (o que já foi coletado é mantido)

Regras: lista vem de cartões `div.base-card` (id do `data-entity-urn` `urn:li:jobPosting:<id>`, título `h3.base-search-card__title`, empresa `h4.base-search-card__subtitle`, local `span.job-search-card__location`, data `time[datetime]`). Detalhe: descrição em `div.show-more-less-html__markup` (texto); candidatura externa quando existe `code#applyUrl` cujo comentário HTML contém a URL — se for um redirecionamento do LinkedIn com parâmetro `url=`, devolver o valor decodificado; sem isso, `simplificada=True`. **Os seletores acima são o ponto de partida; os fixtures reais mandam** — se o HTML capturado for diferente, ajustar os seletores e registrar no docstring. Pula detalhe de cartões cujo `f"li:{id}"` está em `vistas`. `cidade` = parte antes da primeira vírgula do local; `modalidade` = `"remote"` se o local contém "Remoto"/"Remote", `"hybrid"` se "Híbrido"/"Hybrid", senão `None`. `destino = "linkedin_simplificada"` se simplificada, senão `classificar_destino(url_candidatura)`. Uma página (25 cartões) por termo.

- [ ] **Step 1: Capturar fixtures reais** — no PC, com `obter_html`: uma página de `url_busca("analista de dados", "Brasil")` → `linkedin_lista.html`; um detalhe com Candidatura simplificada e um com candidatura externa → os outros dois arquivos. Remover do HTML qualquer cookie/token se houver.

- [ ] **Step 2: Testes que falham**

```python
def test_parse_lista():
    itens = parse_lista((FIX / "linkedin_lista.html").read_text(encoding="utf-8"))
    assert len(itens) >= 5
    assert all(i["id"].isdigit() and i["titulo"] and i["empresa"] for i in itens)

def test_parse_detalhe_simplificada():
    d = parse_detalhe(ler("linkedin_detalhe_simplificada.html"))
    assert d["simplificada"] is True and d["url_candidatura"] is None and len(d["descricao"]) > 100

def test_parse_detalhe_externa():
    d = parse_detalhe(ler("linkedin_detalhe_externa.html"))
    assert d["simplificada"] is False
    assert d["url_candidatura"].startswith("http") and "linkedin.com" not in d["url_candidatura"]

def test_buscar_monta_vagas_e_pula_vistas():
    # obter falso: url de busca → lista; url de detalhe → externa; registra URLs pedidas
    # vistas = {f"li:{primeiro_id}"} → nenhuma chamada a url_detalhe(primeiro_id); vagas têm fonte "linkedin", descricao preenchida

def test_buscar_falha_http():
    # obter falso levanta urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
    assert buscar(["x"], "Brasil", set(), obter=falha, pausa=0) == ([], ["linkedin"])
```

- [ ] **Step 3: Rodar e ver falhar.** - [ ] **Step 4: Implementar.** - [ ] **Step 5: Rodar e ver passar** (5 passed).
- [ ] **Step 6: Commit** — `git commit -m "feat: fonte LinkedIn pública"`

---

### Task 7: Análise da vaga (o que o Claude escreve, e a validação)

**Files:**
- Create: `agente/analise.py`, `roteiros/analisar-vaga.md`, `tests/fixtures/analise_valida.json`
- Test: `tests/test_analise.py`

**Interfaces:**
- Consumes: `Perfil` (Task 2)
- Produces:
  - `class ErroAnalise(ValueError)`
  - `@dataclass Requisito(texto: str, obrigatorio: bool, cobertura: str, habilidade_id: str | None)` — `cobertura ∈ {"sim","parcial","nao"}`
  - `@dataclass Analise(frente: str, nivel: str, requisitos: list[Requisito], sinais_carreira: list[str], modalidade: str | None, cidade: str | None, salario_min: float | None, salario_max: float | None)` — `frente ∈ {"dados","dev","outra_tech","fora"}`; `nivel ∈ {"estagio","trainee","junior","pleno","senior","especialista","lideranca","nao_informado"}`
  - `validar_analise(dados: dict, perfil: Perfil) -> Analise`
  - `carregar_analise(caminho: Path, perfil: Perfil) -> Analise` (JSON inválido → `ErroAnalise`)

Validação: enums acima; `cobertura ∈ {"sim","parcial"}` exige `habilidade_id` presente **e** em `perfil.ids()`; `cobertura == "nao"` aceita `habilidade_id` nulo.

`roteiros/analisar-vaga.md` (instrução para o Claude) deve dizer: ler a vaga em `trabalho/novas.json` e o `config/perfil.yaml`; separar requisitos obrigatórios de desejáveis ("diferencial", "desejável", "será um plus" = desejável); marcar `sim` só quando uma habilidade do perfil (nome, sinônimo ou equivalente claro, ex. "PostgreSQL" ↔ `sql`) cobre o requisito, `parcial` quando é relacionada mas mais fraca, `nao` em qualquer dúvida; **nunca** criar `habilidade_id` que não está no perfil; `sinais_carreira` = trechos curtos da vaga que indicam crescimento interno ("plano de carreira", "PDI", trilha, mentoria, promoção interna, auxílio educação); preencher modalidade/cidade/salário só se a vaga disser; escrever um JSON por vaga em `trabalho/analises/<nome_arquivo(chave)>.json` exatamente no formato de `tests/fixtures/analise_valida.json`.

- [ ] **Step 1: Fixture** — `analise_valida.json`: frente `dados`, nível `junior`, 5 requisitos (3 obrigatórios: `sql` sim, `excel` sim, "Delta Lake" nao; 2 desejáveis: `python` parcial, "Azure DevOps" nao), `sinais_carreira: ["Auxílio Educação"]`, modalidade `remote`.

- [ ] **Step 2: Testes que falham**

```python
def test_analise_valida(): a = carregar_analise(FIX/"analise_valida.json", perfil); assert a.frente == "dados" and len(a.requisitos) == 5
def test_rejeita_habilidade_inexistente(): # cobertura "sim", habilidade_id "kubernetes" → pytest.raises(ErroAnalise, match="kubernetes")
def test_rejeita_cobertura_sem_habilidade(): # cobertura "parcial", habilidade_id None → ErroAnalise
def test_rejeita_frente_invalida(): # "marketing" → ErroAnalise
def test_rejeita_nivel_invalido(): # "senior2" → ErroAnalise
def test_json_quebrado(tmp_path): # arquivo "{nao é json" → ErroAnalise
```

- [ ] **Step 3: Rodar e ver falhar.** - [ ] **Step 4: Implementar `analise.py` e escrever `roteiros/analisar-vaga.md`.** - [ ] **Step 5: Rodar e ver passar** (6 passed).
- [ ] **Step 6: Commit** — `git commit -m "feat: schema e validação da análise de vaga"`

---

### Task 8: Nota e decisão

**Files:**
- Create: `agente/nota.py`
- Test: `tests/test_nota.py`

**Interfaces:**
- Consumes: `Vaga` (Task 4), `Analise` (Task 7), `Regras` (Task 2), `normalizar`
- Produces: `@dataclass Resultado(nota: int, decisao: str, motivo: str)` — `decisao ∈ {"descartar","fila_automatica","envie_voce"}`; `pontuar(vaga: Vaga, analise: Analise, regras: Regras) -> Resultado`

Algoritmo (modalidade/cidade/salário: valor da `vaga` se houver, senão da `analise`):

1. **Filtros duros** → `Resultado(0, "descartar", motivo)`, nesta ordem:
   - `nivel ∈ niveis_rejeitados` → `"nível {nivel} rejeitado"`
   - `frente == "fora"` → `"fora das frentes"`
   - `salario_minimo` definido e `salario_max` conhecido e `< salario_minimo` → `"salário até R$ {max:.0f} < mínimo R$ {min}"` (sem separador de milhar)
   - modalidade conhecida e `∉ modalidades` → `"modalidade {modalidade} não aceita"`
   - modalidade `∈ {"on-site","hybrid"}`, `cidades` não vazia, cidade conhecida e `normalizar(cidade) ∉ {normalizar(c) for c in cidades}` → `"presencial/híbrido fora das cidades aceitas"`
2. **Nota**: `cob(lista) = (sim + 0,5·parcial) / len(lista)`; obrigatórios vazios → `0,5`; desejáveis vazios → `0,5`.
   `encaixe_nivel = 1,0` se `nivel ∈ niveis_aceitos`; `0,7` se `"nao_informado"`; `0,5` nos demais.
   `encaixe_frente = 1,0` (dados/dev), `0,6` (outra_tech).
   `bruto = P.obrigatorios·cob_obr + P.desejaveis·cob_des + P.nivel·encaixe_nivel + P.frente·encaixe_frente + min(len(sinais)·P.bonus_carreira_por_sinal, P.bonus_carreira_max)`
   `nota = min(100, int(bruto + 0.5))` (arredondamento comum).
3. **Motivo**: `"{sim}/{n} obrigatórios"` + `" (+{parcial} parcial)"` se houver parcial; `", {sim}/{n} desejáveis"` (mesma regra) ou `", sem desejáveis"`; se não há obrigatórios, a primeira parte é `"sem requisitos claros"`; depois `", {nível legível}, {frente}"` (`junior→júnior`, `nao_informado→nível não informado`, `outra_tech→outra área tech`); `", +carreira"` se há sinais.
4. **Decisão**: `nota < corte` → `"descartar"`; `destino ∈ {"gupy","site_carreira"}` → `"fila_automatica"`; senão `"envie_voce"`.

- [ ] **Step 1: Testes que falham** (com `regras` da fixture: corte 65, salário mínimo 3000, cidades ["São Paulo"])

```python
def test_exemplo_completo():
    # 5 obr (4 sim, 1 nao), 3 des (1 sim, 2 nao), junior, dados, 1 sinal, remote, destino gupy
    r = pontuar(vaga_gupy, analise, regras)
    assert r == Resultado(84, "fila_automatica", "4/5 obrigatórios, 1/3 desejáveis, júnior, dados, +carreira")

def test_parcial_vale_meio():
    # 2 obr (1 sim, 1 parcial), sem desejáveis, pleno, dev, destino linkedin_simplificada
    assert pontuar(...) == Resultado(79, "envie_voce", "1/2 obrigatórios (+1 parcial), sem desejáveis, pleno, dev")

def test_vaga_sem_requisitos():
    # nenhum requisito, nao_informado, dados → 27,5+7,5+10,5+15 = 60,5 → 61
    r = pontuar(...); assert (r.nota, r.decisao) == (61, "descartar")
    assert r.motivo == "sem requisitos claros, sem desejáveis, nível não informado, dados"

def test_senior_descarta(): assert pontuar(...) == Resultado(0, "descartar", "nível senior rejeitado")
def test_fora_das_frentes(): ...  # Resultado(0, "descartar", "fora das frentes")
def test_salario_abaixo(): ...    # salario_max 2500 → "salário até R$ 2500 < mínimo R$ 3000"
def test_salario_nao_informado_nao_descarta(): ...  # salario_min/max None → decisao != "descartar" no cenário completo
def test_presencial_outra_cidade(): ...  # on-site, "Ribeirão Preto" → "presencial/híbrido fora das cidades aceitas"
def test_remoto_qualquer_cidade(): ...   # remote, "Ribeirão Preto" → não descarta
def test_cidade_com_acento_casa(): ...   # on-site, "SAO PAULO" → não descarta
def test_bonus_carreira_limitado(): ...  # cenário completo com 3 sinais → nota 89 (79 + 10)
def test_outra_tech_e_trainee(): ...     # 1/1 obr sim, sem des, trainee, outra_tech → 55+7,5+7,5+9 = 79
def test_destino_desconhecido_vai_para_voce(): ...  # cenário completo, destino "desconhecido" → "envie_voce"
```

- [ ] **Step 2: Rodar e ver falhar.** - [ ] **Step 3: Implementar.** - [ ] **Step 4: Rodar e ver passar** (13 passed).
- [ ] **Step 5: Commit** — `git commit -m "feat: nota de compatibilidade e decisão"`

---

### Task 9: Painel no Notion

**Files:**
- Create: `agente/painel.py`
- Modify: `config/regras.yaml` (`notion.data_source_id`)
- Test: `tests/test_painel.py`

**Interfaces:**
- Consumes: `Vaga`, `Analise`, `Resultado`
- Produces: `para_propriedades(vaga: Vaga, analise: Analise | None, resultado: Resultado | None, hoje: date, erro: str | None = None) -> dict` no formato de propriedades do conector Notion (`notion-create-pages`)

Banco **"Vagas"** (numa página privada "Busca de Vagas"), propriedades:

| Propriedade | Tipo | Valores |
|---|---|---|
| Vaga | título | `vaga.titulo` |
| Empresa | texto | |
| Fonte | seleção | gupy, linkedin |
| ID fonte | texto | `vaga.id_alternativo()` |
| Chave | texto | `vaga.chave()` |
| Destino | seleção | gupy, site_carreira, linkedin_simplificada, desconhecido |
| Link | URL | `url_candidatura or url` |
| Link da fonte | URL | `url` |
| Frente | seleção | dados, dev, outra_tech, fora |
| Nível | seleção | os 8 níveis de `Analise` |
| Nota | número | |
| Motivo | texto | |
| Status | seleção | Fila automática, Envie você, Descartada, Erro na análise |
| Encontrada | data | `hoje` |
| Sua avaliação | seleção | Nota certa, Nota alta demais, Nota baixa demais (preenchida pelo usuário; calibração) |

Mapeamento de Status: `fila_automatica → "Fila automática"`, `envie_voce → "Envie você"`, `descartar → "Descartada"`; `erro` não nulo → `"Erro na análise"`, sem Nota/Frente/Nível, `Motivo = f"análise inválida: {erro}"`. Datas no formato do conector (`"date:Encontrada:start": "YYYY-MM-DD"`, `"date:Encontrada:is_datetime": 0`) — **confirmar o formato exato lendo o schema da ferramenta `notion-create-pages` antes do Step 3** e ajustar o teste se diferir.

- [ ] **Step 1: Criar o banco** via conector Notion (`notion-create-pages` para a página "Busca de Vagas", `notion-create-database` com a tabela acima) e as visões (`notion-create-view`): **Hoje** (Encontrada = hoje, ordenada por Nota desc), **Envie você**, **Fila automática**, **Descartadas**, **Erros**. Gravar o id da fonte de dados em `config/regras.yaml` → `notion.data_source_id`.

- [ ] **Step 2: Testes que falham**

```python
def test_propriedades_vaga_pontuada():
    p = para_propriedades(vaga_gupy, analise, Resultado(84, "fila_automatica", "4/5 ..."), date(2026, 11, 21))
    assert p["Vaga"] == vaga_gupy.titulo and p["Status"] == "Fila automática" and p["Nota"] == 84
    assert p["Chave"] == "gupy:12903326" and p["ID fonte"] == "gupy:12903326"
    assert p["date:Encontrada:start"] == "2026-11-21"

def test_propriedades_erro():
    p = para_propriedades(vaga_gupy, None, None, date(2026, 11, 21), erro="habilidade 'kubernetes' não existe")
    assert p["Status"] == "Erro na análise" and "Nota" not in p
    assert p["Motivo"] == "análise inválida: habilidade 'kubernetes' não existe"
```

- [ ] **Step 3: Rodar e ver falhar.** - [ ] **Step 4: Implementar.** - [ ] **Step 5: Rodar e ver passar.**
- [ ] **Step 6: Verificar no Notion** — criar uma linha com `para_propriedades` de teste via conector; conferir no Notion que todos os campos aparecem certos; apagar a linha.
- [ ] **Step 7: Commit** — `git commit -m "feat: painel no Notion"`

---

### Task 10: Resumo no Telegram

**Files:**
- Create: `agente/telegram.py`
- Test: `tests/test_telegram.py`

**Interfaces:**
- Produces:
  - `montar_resumo(contagens: dict[str, int], quando: datetime, falhas: list[str]) -> str` — chaves de `contagens`: `novas, fila_automatica, envie_voce, descartadas, erros, adiadas`
  - `enviar(texto: str, token: str, chat_id: str, abrir: Callable = urllib.request.urlopen) -> None` — POST `https://api.telegram.org/bot{token}/sendMessage` com `chat_id` e `text` (form-urlencoded)
  - `enviar_do_ambiente(texto: str) -> bool` — lê `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`; ausentes → imprime aviso e devolve `False` (não quebra o ciclo)

- [ ] **Step 1: Testes que falham**

```python
def test_montar_resumo():
    c = {"novas": 37, "fila_automatica": 8, "envie_voce": 3, "descartadas": 25, "erros": 1, "adiadas": 0}
    assert montar_resumo(c, datetime(2026, 11, 21, 8, 0), ["linkedin"]) == (
        "🔎 Busca de vagas — 21/11 08:00\n"
        "Novas analisadas: 37\n"
        "✅ Fila automática: 8\n"
        "✋ Envie você: 3\n"
        "🗑️ Descartadas: 25\n"
        "⚠️ Erros de análise: 1\n"
        "Fontes com falha: linkedin")

def test_montar_resumo_sem_falhas_com_adiadas():
    # falhas [] → sem a última linha; adiadas 5 → linha "⏭️ Para o próximo ciclo: 5" antes de "Fontes..."/fim

def test_enviar_monta_requisicao():
    # abrir falso captura Request: full_url termina em "/botTOKEN/sendMessage"; corpo contém chat_id=123 e o texto

def test_sem_variaveis_nao_quebra(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert enviar_do_ambiente("oi") is False
```

- [ ] **Step 2: Rodar e ver falhar.** - [ ] **Step 3: Implementar.** - [ ] **Step 4: Rodar e ver passar** (4 passed).
- [ ] **Step 5: Criar o bot (com o usuário)** — no Telegram, @BotFather → `/newbot` → token; usuário manda "oi" ao bot; obter `chat_id` em `https://api.telegram.org/bot<token>/getUpdates`. Guardar token e chat_id só como variáveis de ambiente do usuário (`setx TELEGRAM_BOT_TOKEN ...`, `setx TELEGRAM_CHAT_ID ...`). Verificar: `python -c "from agente.telegram import enviar_do_ambiente; enviar_do_ambiente('teste')"` → mensagem chega no celular.
- [ ] **Step 6: Commit** — `git commit -m "feat: resumo no Telegram"`

---

### Task 11: Ciclo de ponta a ponta (CLI + roteiro) e execução local

**Files:**
- Create: `agente/ciclo.py`, `roteiros/ciclo.md`
- Test: `tests/test_ciclo.py`

**Interfaces:**
- Consumes: tudo acima — `carregar_perfil`, `carregar_regras`, `carregar_gupy`, `linkedin.buscar`, `deduplicar`, `nome_arquivo`, `carregar_analise`, `ErroAnalise`, `pontuar`, `para_propriedades`, `montar_resumo`, `enviar_do_ambiente`
- Produces:
  - `preparar(trabalho: Path, regras: Regras, hoje: date, buscar_linkedin: Callable = linkedin.buscar) -> dict` → escreve `trabalho/novas.json` (lista de `Vaga.para_dict()` com campo extra `"chave"`) e `trabalho/falhas.json`; devolve `{"novas": int, "adiadas": int, "falhas": list[str]}`
  - `pontuar_todas(trabalho: Path, perfil: Perfil, regras: Regras, hoje: date) -> dict` → escreve `trabalho/resultados.json` (lista de `{"chave": str, "propriedades": dict}`) e `trabalho/contagens.json`; devolve as contagens
  - CLI: `python -m agente.ciclo preparar|pontuar|resumo [--trabalho trabalho] [--config config] [--enviar]` (`hoje`/hora em America/Sao_Paulo)

`preparar`: lê `trabalho/vistas.json` (lista de strings; ausente → vazio) e `trabalho/brutos/gupy.json` (ausente → falha `"gupy"`); descarta Gupy com `publicada_em` anterior a `hoje − max_dias_publicacao`; chama `buscar_linkedin(termos de todas as frentes, regras.linkedin_local, vistas, max_detalhes=regras.max_analises_por_ciclo)`; junta Gupy primeiro, depois LinkedIn; `deduplicar`; ordena por `publicada_em` desc (sem data por último) e corta em `max_analises_por_ciclo` — o excedente é contado em `adiadas` e **não** é marcado como visto (entra no próximo ciclo).
`pontuar_todas`: para cada vaga de `novas.json`, `carregar_analise(trabalho/analises/<nome_arquivo(chave)>.json)`; ausente ou `ErroAnalise` → `para_propriedades(..., erro=str(e))` e conta em `erros`; senão `pontuar` + `para_propriedades`. `adiadas` vem de `preparar`: `trabalho/falhas.json` tem o formato `{"falhas": [str], "adiadas": int}`.
`resumo`: lê `contagens.json` e `falhas.json`, imprime `montar_resumo`, e com `--enviar` chama `enviar_do_ambiente`.

`roteiros/ciclo.md` — passos que o Claude segue em cada ciclo (texto do roteiro, em português):
1. `pip install -r requirements.txt` se necessário; criar `trabalho/brutos` e `trabalho/analises`.
2. Consultar o banco do Notion (`notion.data_source_id`) e gravar em `trabalho/vistas.json` os valores de **Chave** e **ID fonte** das linhas com **Encontrada** nos últimos 60 dias.
3. Para cada termo de `termos_busca` (todas as frentes) e cada empresa de `empresas_alvo` (como `careerPageName`), chamar `search_jobs` da Gupy com `sortBy="publishedDate"`, `limit=30`, `jobTypes` = `gupy_tipos` separados por vírgula, `workplaceTypes` = `modalidades`; concatenar todos os `data.data` em `trabalho/brutos/gupy.json`.
4. `python -m agente.ciclo preparar`.
5. Para cada vaga de `trabalho/novas.json`, seguir `roteiros/analisar-vaga.md`.
6. `python -m agente.ciclo pontuar`.
7. Criar no Notion uma linha por item de `trabalho/resultados.json` (`notion-create-pages` em lotes de até 50, com as `propriedades` exatamente como vieram).
8. `python -m agente.ciclo resumo --enviar`.
9. Não fazer commit nem push de nada em `trabalho/`. Nunca enviar candidatura.

- [ ] **Step 1: Testes que falham** (com `tmp_path`, fixtures da Gupy e um `buscar_linkedin` falso)

```python
def test_preparar_remove_duplicada_entre_fontes():
    # linkedin falso devolve 1 vaga com url_candidatura ".../jobs/12903326" → novas tem só a da Gupy p/ essa chave

def test_preparar_filtra_gupy_antiga():
    # hoje 2026-11-21, max_dias 7 → 12848395 (publicada 2026-11-06) fora; 12903326 dentro

def test_preparar_respeita_vistas():
    # vistas.json = ["gupy:12903326"] → não aparece em novas

def test_preparar_limita_e_adia():
    # max_analises_por_ciclo 1 com 2 vagas válidas → novas 1 (a mais recente), adiadas 1

def test_preparar_continua_sem_linkedin():
    # buscar_linkedin falso devolve ([], ["linkedin"]) → falhas == ["linkedin"] e a Gupy está em novas

def test_preparar_sem_arquivo_gupy():
    # sem brutos/gupy.json → falhas contém "gupy", não levanta exceção

def test_pontuar_todas_marca_erros():
    # 3 vagas: análise válida, análise ausente, análise com habilidade inexistente
    # → contagens["erros"] == 2; resultados tem 3 itens; 2 com Status "Erro na análise"
```

- [ ] **Step 2: Rodar e ver falhar.** - [ ] **Step 3: Implementar `ciclo.py` e escrever `roteiros/ciclo.md`.** - [ ] **Step 4: Rodar e ver passar** (7 passed), e a suíte inteira: `python -m pytest` → todos passam.

- [ ] **Step 5: Execução local real** — nesta sessão do Claude Code no PC (os conectores Gupy e Notion funcionam aqui), seguir `roteiros/ciclo.md` do passo 1 ao 8 com `max_analises_por_ciclo` temporariamente em 10.
Esperado: linhas novas no Notion na visão **Hoje** com nota e motivo; mensagem no Telegram com as contagens; `git status` sem nada de `trabalho/`. Mostrar ao usuário 3 vagas com a nota e o motivo e perguntar se fazem sentido. Restaurar 40.

- [ ] **Step 6: Commit** — `git commit -m "feat: ciclo completo de busca, análise, nota e painel"` e `git push`.

---

### Task 12: Rotina na nuvem e calibração

**Files:**
- Modify: `config/regras.yaml` (corte/pesos após calibração)

- [ ] **Step 1: Ambiente na nuvem (usuário, com instruções do Claude)** — em claude.ai/code, criar ambiente `buscavagas`: acesso de rede **Personalizado** com o padrão + `www.linkedin.com` e `api.telegram.org` (ou **Completo** se o personalizado não existir); variáveis `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`; script de preparação `pip install -r requirements.txt`.

- [ ] **Step 2: Criar a rotina** com `/schedule` (ou claude.ai/code/routines): repositório `buscavagas`, ambiente `buscavagas`, conectores **só** Gupy – Candidato e Notion, horários **08:00 e 13:00 America/Sao_Paulo** todos os dias (uma rotina com os dois horários, ou duas rotinas se só um horário por rotina for aceito), prompt: `Siga exatamente o roteiro em roteiros/ciclo.md.`

- [ ] **Step 3: "Executar agora"** — esperado: rotina termina sem erro; linhas novas no Notion; mensagem no Telegram. Se o resumo disser `Fontes com falha: linkedin` em execuções seguidas, registrar no `docs/spike-resultados.md` (seção "LinkedIn na nuvem") — o LinkedIn passa a depender dos e-mails de alerta da Fase 4.

- [ ] **Step 4: Conferir no dia seguinte** — as rotinas das 08:00 e 13:00 rodaram sozinhas (histórico em claude.ai/code/routines; mensagens no Telegram nos dois horários) e o uso em claude.ai/settings/usage está confortável.

- [ ] **Step 5: Calibração (5 dias, com o usuário)** — o usuário marca **Sua avaliação** em ~20 vagas no Notion. Depois, nesta sessão, ler essas linhas pelo conector, propor ajuste de `corte` e `pesos` com o porquê, aplicar com o aceite do usuário, `python -m agente.config verificar config` → `OK`.

- [ ] **Step 6: Commit** — `git commit -m "chore: calibração de nota após 5 dias"` e `git push`.

---

## Próximas fases (um plano cada, escrito quando a anterior terminar)

- **Fase 2 — Material por vaga:** currículo ajustado em PDF (só termos do perfil, com validação), texto de apresentação no tom do usuário (pede 2–3 amostras de escrita), banco de respostas aprovadas, lista "envie você" com kit pronto.
- **Fase 3 — Envio:** depende de `docs/spike-resultados.md` (B ou A). Tarefas do Cowork após cada ciclo, Agendador de Tarefas + `scripts/manter-acordado.ps1`, consentimento LGPD padrão e "não" honesto liberados, para-e-pergunta via campos "Pergunta do agente"/"Sua resposta" no Notion, 5 envios por ciclo. Usuário cria contas nas empresas-alvo antes.
- **Fase 4 — E-mail e alertas:** usuário autoriza o Gmail (uma conta) e cria alertas no LinkedIn, Indeed, Catho e Vagas.com; e-mails de alerta viram fonte; e-mails de resposta atualizam o painel; checagem das 20:00; alertas imediatos no Telegram. Também aqui: sites de carreira das empresas-alvo que **não** usam Gupy (páginas públicas de ATS como Greenhouse/Lever/Workday) — na Fase 1 só as empresas-alvo na Gupy são cobertas.
- **Fase 5 — Relatório semanal:** termos que faltam no perfil Gupy/LinkedIn, lacunas reais, funil por fonte/frente/versão de currículo.
