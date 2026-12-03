# Material por vaga (currículo ajustado e texto de apresentação)

Para cada item de `trabalho/material_pendente.json`, escreva **um** arquivo `trabalho/material/<arquivo>`
(o campo `arquivo` do item). Leia antes, para cada vaga:
- a vaga em `trabalho/novas.json` (mesmo `arquivo`) e a sua análise em `trabalho/analises/<arquivo>`;
- o currículo base escolhido (`curriculos/dados.md` ou `curriculos/dev.md`);
- `config/perfil.yaml`, principalmente `destaques`, `projetos`, `premios` e `certificacoes`.

## Formato

```json
{
  "base": "dados",
  "objetivo": "Analista de Dados Júnior",
  "resumo": "…",
  "projetos": ["Dashboard de análise de e-commerce", "Estudos de Apache Spark / PySpark"],
  "apresentacao": "…"
}
```

- **base**: `dados` para vagas de dados/BI/analytics; `dev` para desenvolvimento. Na dúvida, a `frente` da análise.
- **objetivo** (até 60 caracteres): o cargo da vaga, como aparece no anúncio (sem código, cidade ou "Vaga
  exclusiva…"). Vai no topo do PDF, em "Objetivo profissional".
- **resumo** (até 700 caracteres): reescreva o resumo do currículo base para a vaga, usando os termos exatos da
  vaga **só para o que o perfil comprova**. Mantenha os fatos (cargo atual, graduação com previsão 07/2027).
- **projetos**: títulos (exatamente como aparecem em negrito na seção "Projetos" do currículo base) na ordem de
  relevância para a vaga. Os que você não listar continuam depois, na ordem original.
- **apresentacao** (até 1500 caracteres, 2 a 3 parágrafos curtos): texto para colar no campo de mensagem ou
  enviar ao recrutador. Cite 1 ou 2 pontos concretos da vaga e ligue cada um a um fato real do perfil.

O código monta o currículo a partir do base e gera o PDF no formato do modelo do usuário (colunas "Currículo"
e "Apresentação" da linha da vaga no Notion): experiência, formação e certificações não mudam e as datas ficam
sempre da mais recente para a mais antiga. Não reescreva essas seções.

## Regras de verdade

- **Nunca** cite tecnologia, ferramenta ou experiência que não esteja em `config/perfil.yaml`. Requisitos da
  vaga com `cobertura: "nao"` na análise **não podem aparecer** no resumo nem na apresentação: o código recusa.
- Chame o curso da EBAC de "curso profissionalizante" (não é especialização nem pós). Não aumente tempo de experiência, nível de inglês (B1) nem resultados. Use o nome do prêmio como está no
  perfil. Projeto de estudo é de estudo; não diga que foi em produção.
- Para o que é parcial, seja honesto ("tenho base em…", "venho estudando…"), sem prometer domínio.

## Tom (do próprio Kleiton, Roteiro de Entrevista)

Primeira pessoa, frases diretas, sem exagero nem jargão de RH; fatos concretos em vez de adjetivos. Exemplos:

> Sou o tipo de pessoa metódica e isso influencia bastante a forma como eu trabalho: antes de iniciar algo, eu
> pesquiso, desenho estratégias; gosto de ser eficiente, saber que estou executando minhas atividades da
> melhor maneira.

> Tenho facilidade para aprender rápido. Um exemplo forte disso foi quando fui chamado para criar o design
> system da secretaria onde trabalho — eu nunca tinha feito design UX antes. […] em duas semanas já estava
> começando a construir o nosso.

> Gosto de aprender, gosto de resolver problemas e, principalmente, gosto de perceber que aquilo que eu fiz
> teve algum impacto para quem vai usar.

Comece com uma saudação simples ("Olá, equipe de recrutamento da <empresa>,") e termine agradecendo e se
colocando à disposição. Vaga em inglês → apresentação em inglês, no mesmo tom; o currículo continua em português.

Se a vaga não der base para um texto honesto (quase nada coberto), **não grave o arquivo**: a vaga fica sem
material e o resto do ciclo segue.
