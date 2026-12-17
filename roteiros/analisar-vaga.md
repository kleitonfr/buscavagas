# Analisar uma vaga

Para cada vaga em `trabalho/novas.json`, escreva **um** arquivo `trabalho/analises/<arquivo>`, onde
`<arquivo>` é o campo `arquivo` da própria vaga (já calculado pelo `preparar`; não calcule à mão).

Leia antes:
- a vaga (título, empresa, descrição, modalidade, cidade, salário);
- `config/perfil.yaml` — o **único** inventário de habilidades que você pode usar.

## Como preencher

1. **Requisitos**: liste cada requisito da vaga como item de `requisitos`, com `obrigatorio` = `true`
   para o que é exigido e `false` para o que é desejável. Desejável = aparece como "diferencial",
   "desejável", "será um plus", "será um diferencial", "muito valorizado" ou está em seção equivalente.
   Na dúvida entre obrigatório e desejável, marque como obrigatório.
2. **Cobertura** de cada requisito pelo perfil:
   - `sim`: uma habilidade do perfil cobre o requisito (pelo nome, por um sinônimo listado no perfil, ou
     por equivalente claro — ex.: "PostgreSQL" ↔ `sql`). Preencha `habilidade_id`.
   - `parcial`: o requisito é relacionado a uma habilidade do perfil, mas não é a mesma coisa (ex.: requisito
     "MongoDB" e o perfil tem `sql`; requisito "React" e o perfil tem `javascript`). Preencha `habilidade_id`.
   - **Requisito central:** marque `"central": true` em 1 ou 2 requisitos **obrigatórios** que definem a
     vaga — normalmente a linguagem ou ferramenta principal do cargo (ex.: "Java e Spring Boot" numa vaga de
     desenvolvedor Java; "RPA (UiPath, Power Automate)" numa vaga de RPA; "SQL" numa vaga de analista de dados).
     Nos outros requisitos, omita o campo. Central sem cobertura derruba a nota abaixo do corte; central parcial
     limita a nota a 80.
   - **Formação:** "superior completo (qualquer área)" → `sim` com `formacao_superior`; "superior completo em
     TI/Computação/ADS" → `parcial` com `graduacao_ti` (ADS em andamento, previsão 07/2027); "cursando
     graduação em TI" → `sim` com `graduacao_ti`.
   - **Inglês:** "inglês técnico/leitura/intermediário" → `sim` com `ingles`; "inglês fluente/avançado/conversação"
     → `parcial` com `ingles` (o perfil é B1).
   - O perfil **não tem nível** de habilidade. Não julgue cobertura por "básico/avançado"; só pelo que a
     habilidade é e pela evidência registrada.
   - `nao`: qualquer dúvida. `habilidade_id` = `null`.
   - **Experiência profissional prévia** (tempo na área, função ou setor: "1–3 anos em engenharia de dados",
     "experiência como analista de negócios", "experiência prévia em bancos"): marque `"experiencia": true` no
     requisito. Se for obrigatório e a cobertura for `nao`, **a vaga é descartada**. Experiência genérica que o
     perfil cobre ("experiência com SQL" = habilidade, não experiência profissional) não leva a marca.
   - **Tempo de experiência** ("1–3 anos em engenharia de dados", "3+ years as developer"): é requisito
     **obrigatório** e conta só experiência **profissional** na área pedida, pelos períodos de `experiencias` em
     `config/perfil.yaml` (estudo, curso e projeto pessoal não contam). Use o mínimo da faixa ("1–3 anos" = 1 ano)
     e conte até hoje. Cobre o mínimo → `sim`; tem experiência na área de **pelo menos metade** do mínimo →
     `parcial`; menos da metade do mínimo (ex.: pede 4+ anos e tem 1 ano e 4 meses) ou nenhuma experiência
     profissional nessa área → `nao` com `habilidade_id: null`. Referência: desenvolvimento de
     software desde 08/2025 (STII); suporte/service desk 02/2024 – 08/2025; TI no total desde 02/2024; **nenhuma**
     experiência profissional em engenharia de dados, ciência de dados ou BI. Quando a área pedida é a da própria
     vaga (ex.: "experiência em engenharia de dados" numa vaga de engenheiro de dados), marque `"central": true`.
3. **Nunca** crie um `habilidade_id` que não esteja em `config/perfil.yaml`. Se o requisito não tem
   correspondência, é `nao` com `habilidade_id: null`. Um id inventado faz a vaga virar "Erro na análise".
   **Estágio:** se a vaga exigir conclusão do curso antes de 07/2027, ou não aceitar quem está cursando
   a graduação até lá, acrescente um requisito obrigatório "conclusão do curso até 07/2027" com `cobertura: "nao"`
   e `habilidade_id: null`. Isso derruba a nota; não é motivo para descartar à mão.
4. **frente**: `dados` (análise, BI, dados, engenharia de dados junto a analytics), `dev` (desenvolvimento
   de software), `outra_tech` (tecnologia que não é dados nem desenvolvimento: suporte, infra, QA…),
   `fora` (não é tecnologia).
5. **nivel**: `estagio`, `trainee`, `junior`, `pleno`, `senior`, `especialista`, `lideranca`, ou
   `nao_informado` quando a vaga não diz. Use pistas explícitas ("júnior", "pleno", "sênior", "liderança"
   de equipe, "estágio" etc.), não a sua impressão.
6. **sinais_carreira**: trechos curtos (até ~8 palavras) da vaga que indicam crescimento interno:
   "plano de carreira", "PDI", "trilha de carreira", "mentoria", "promoção interna", "auxílio educação",
   "crescimento". Lista vazia se não houver.
7. **modalidade**: `remote`, `hybrid` ou `on-site`, conforme a vaga. Vaga que informa um local de trabalho
   (cidade, endereço, "Local de trabalho: …", "atuação em …") e **não** diz remoto nem híbrido = `on-site`.
   Só use `null` quando a vaga não disser nem a modalidade nem um local de trabalho.
8. **cidade**: a cidade de trabalho que a vaga informar (no texto ou no "Local de trabalho"); senão `null`.
9. **afirmativa**: `outro_grupo` se a vaga for afirmativa ou exclusiva **só** para grupos que não incluem
   pessoas LGBTQIA+ (ex.: "exclusiva para PCD", "para mulheres", "para pessoas negras", "para pessoas trans");
   `inclui_perfil` se for afirmativa e incluir pessoas LGBTQIA+ (sozinhas ou junto com outros grupos);
   `nao` se não for afirmativa. Frases como "todas as pessoas são bem-vindas" ou "preferência por…" sem
   exclusividade = `nao`. Na dúvida, `nao`. `outro_grupo` descarta a vaga.
10. **salario_min / salario_max**: números em reais por mês, **só se a vaga informar**; senão `null`.
   "A combinar", "a definir" ou ausente = `null`. Não deduza.

## Formato

Exatamente as chaves de `tests/fixtures/analise_valida.json`:

```json
{
  "frente": "dados",
  "nivel": "junior",
  "requisitos": [
    {"texto": "SQL", "obrigatorio": true, "cobertura": "sim", "habilidade_id": "sql"},
    {"texto": "Delta Lake", "obrigatorio": true, "cobertura": "nao", "habilidade_id": null},
    {"texto": "1 ano de experiência em análise de dados", "obrigatorio": false, "cobertura": "nao",
     "habilidade_id": null, "experiencia": true}
  ],
  "sinais_carreira": ["Auxílio Educação"],
  "modalidade": "remote",
  "cidade": null,
  "salario_min": null,
  "salario_max": null,
  "afirmativa": "nao"
}
```

Escreva apenas o JSON, em UTF-8, sem comentários. Se a vaga não tiver nenhum requisito claro, use
`"requisitos": []` — não invente requisitos para preencher a lista.
