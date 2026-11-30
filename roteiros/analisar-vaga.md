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
7. **modalidade**: `remote`, `hybrid` ou `on-site`, **só se a vaga disser**; senão `null`.
8. **cidade**: só se a vaga disser (cidade de trabalho); senão `null`.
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
    {"texto": "Delta Lake", "obrigatorio": true, "cobertura": "nao", "habilidade_id": null}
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
