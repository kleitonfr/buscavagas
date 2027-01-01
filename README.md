# BuscaVagas

Agente que busca vagas de tecnologia todos os dias, avalia cada uma com uma nota de 0 a 100 de acordo com um
perfil profissional, descarta o que não encaixa e organiza o resultado num painel no Notion. Para as vagas que
valem a pena, prepara um currículo ajustado em PDF e um texto de apresentação. A candidatura continua sendo
feita por uma pessoa.

## Como funciona

A rotina roda duas vezes por dia, em dias úteis, e segue o roteiro em [`roteiros/ciclo.md`](roteiros/ciclo.md):

1. **Busca.** Coleta vagas na API pública da Gupy e, uma vez por dia, no LinkedIn (via Apify). Vagas já vistas
   no painel não são analisadas de novo.
2. **Análise.** Para cada vaga nova, o Claude lê a descrição e preenche uma análise estruturada: requisitos
   obrigatórios e desejáveis, nível, frente (dados ou desenvolvimento), modalidade, cidade e salário. O critério
   está em [`roteiros/analisar-vaga.md`](roteiros/analisar-vaga.md).
3. **Nota.** O código calcula a nota a partir da análise e do perfil (`agente/nota.py`). Filtros duros
   (modalidade, cidade, nível, salário e afirmativas) vêm antes da pontuação. Requisito central só parcialmente
   coberto limita a nota.
4. **Painel.** Cada vaga vira uma linha no banco "Vagas" do Notion, com status *Fila automática*,
   *Envie você* ou *Descartada*.
5. **Material.** Para as vagas *Envie você* com nota alta, gera um currículo em PDF no modelo do usuário e um texto
   de apresentação, gravados na própria linha da vaga. O que o texto afirma precisa existir no perfil; se
   a vaga pede algo que o perfil não cobre, o código recusa o material (`agente/material.py`).
6. **Resumo.** Envia um resumo do ciclo pelo Telegram.

A nota e as decisões são reproduzíveis: o mesmo perfil e a mesma análise sempre dão o mesmo resultado.

## Estrutura

```
agente/
  ciclo.py          CLI do ciclo: preparar, pontuar, material, gravar, resumo
  fontes/           Gupy (API pública), LinkedIn e Apify
  analise.py        validação da análise preenchida por vaga
  nota.py           filtros duros e pontuação 0–100
  material.py       currículo ajustado e texto de apresentação, com validação
  pdf.py            gera o PDF com Chromium (scripts/pdf.js)
  notion.py         leitura e gravação no Notion pela API
  painel.py         propriedades da linha no painel
  telegram.py       resumo do ciclo
config/
  perfil.yaml       fonte de verdade do perfil: habilidades, experiências, projetos e evidências
  regras.yaml       cortes, pesos, modalidades, cidades, níveis, limites de custo e afirmativas
curriculos/         currículos-base (dados e desenvolvimento) em Markdown
roteiros/           instruções do ciclo, da análise e do material para o Claude
tests/              testes automatizados (pytest)
```

Os arquivos de trabalho de cada execução ficam em `trabalho/`, que não vai para o git.

## Configuração

Requisitos: Python 3 (testado com 3.13) e Node.js com o Playwright e o Chromium, para gerar os PDFs.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

Variáveis de ambiente (os valores nunca devem ir para o repositório):

| Variável | Uso |
|---|---|
| `NOTION_TOKEN` | integração com o Notion (leitura das vagas já vistas e gravação do painel) |
| `APIFY_TOKEN` | busca de vagas no LinkedIn pelo Apify |
| `TELEGRAM_BOT_TOKEN` | envio do resumo pelo bot do Telegram |
| `TELEGRAM_CHAT_ID` | chat que recebe o resumo |

Para descobrir o `chat_id` depois de mandar uma mensagem ao bot: `python -m agente.telegram chat-id`.
Para testar o envio: `python -m agente.telegram teste`.

Os ajustes do agente ficam em `config/`. Em `config/regras.yaml`, por exemplo, estão a nota mínima para a fila,
as modalidades e cidades aceitas, os limites de custo do Apify e os termos de vagas afirmativas. Para mudar o
perfil, edite `config/perfil.yaml`: a nota e os currículos usam só o que está lá.

## Uso

Cada etapa do ciclo é um comando, e o Claude faz a análise entre a busca e a pontuação:

```bash
python -m agente.ciclo preparar    # busca as vagas e gera trabalho/novas.json
# análise de cada vaga em trabalho/analises/<arquivo>.json, seguindo roteiros/analisar-vaga.md
python -m agente.ciclo pontuar     # calcula as notas e decide o que vai para o painel
python -m agente.ciclo material    # valida e gera os currículos em PDF
python -m agente.ciclo gravar      # cria as linhas no Notion, sem duplicar
python -m agente.ciclo resumo --enviar
```

## Princípios

- **Nada inventado.** O material só afirma o que está em `config/perfil.yaml`. Requisitos não cobertos não
  aparecem no currículo nem no texto de apresentação.
- **Candidatura não é automática.** A rotina não envia candidaturas: ela só busca, avalia e prepara o material.
- **Custo controlado.** O LinkedIn roda uma vez por dia e tem teto de itens e de dólares por execução. O valor
  pode ser zerado em `config/regras.yaml`.
- **Sem segredos no repositório.** Tokens ficam só em variáveis de ambiente.

## Testes

```bash
python -m pytest -q
```

Os testes usam fixtures em `tests/fixtures/` (páginas salvas da Gupy e do LinkedIn, e análises de exemplo) e não
chamam APIs externas.
