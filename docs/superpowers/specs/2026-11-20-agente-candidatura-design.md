# Agente de Candidatura — Desenho

Data: 2026-11-20 · Status: rascunho para aprovação

## 1. Intenção e porquê

O usuário quer um agente de candidatura a vagas inspirado num agente descrito no LinkedIn (Claude em modo Cowork que busca vagas diariamente em LinkedIn, Gupy, Indeed, Catho, Vagas.com e sites de carreira, dá nota de compatibilidade, descarta abaixo de 65, se candidata com texto no estilo da pessoa, lê e-mails, alerta no celular e mantém um painel).

O usuário quer que seja **melhor** que o original em três pontos:

1. **Automático** — roda todo dia sem ele precisar lembrar.
2. **Passa na triagem automática** — os problemas atuais dele são *pouca resposta* e *reprovação na triagem automática* (ATS / ranking da Gupy).
3. **Custo zero além do Claude Pro** que ele já assina. Se inevitável, até R$ 20/mês — só em último caso.

Perfil-alvo: vagas de entrada em tecnologia, **júnior ou pleno**, em duas frentes — **Análise de Dados** e **Desenvolvimento** — aceitando outras áreas de tecnologia que conversem com o perfil/experiência dele. Prioridade explícita: **empresas com plano de carreira**, onde ele possa crescer internamente.

Localização: mora em **Caraguatatuba-SP**. Por enquanto aceita vagas **remotas** em qualquer lugar e **semipresenciais** só em regiões próximas (Caraguatatuba, São Paulo, Taubaté, São José dos Campos); presenciais ficam de fora por ora.

Sucesso = mais candidaturas de qualidade que **passam da triagem e geram resposta**, sem risco às contas dele e sem ele gastar tempo diário com busca.

## 2. Objetivos, não-objetivos, anti-objetivos

**Objetivos**
- Busca diária automática em: Gupy, LinkedIn (somente leitura), Indeed, Catho, Vagas.com e sites de carreira de empresas-alvo.
- Nota de compatibilidade 0–100 com motivo registrado, descarte abaixo do corte.
- Envio automático onde é seguro (Gupy e sites de carreira/ATS).
- Material por vaga que melhora a posição na triagem: currículo ajustado (sem inventar), texto de apresentação no estilo dele, respostas a perguntas de triagem a partir de um banco aprovado.
- Leitura de e-mail com alertas no celular (teste, entrevista, prazo).
- Painel com cada vaga, nota, status, motivo de descarte, tempo parado.
- Relatório semanal: termos que faltam no perfil Gupy/LinkedIn, lacunas de habilidades reais, retorno por fonte/frente/versão de currículo.

**Não-objetivos**
- Automatizar qualquer ação logada no LinkedIn (nem leitura logada, nem Candidatura simplificada).
- Fazer testes, desafios técnicos ou entrevistas pelo usuário.
- Maximizar volume de candidaturas ("disparo em massa").
- Usar o computador do trabalho.

**Anti-objetivos** (falha mesmo que "funcione")
- Conta do LinkedIn (ou outra) restringida por automação.
- Currículo ou resposta com qualquer habilidade, experiência ou dado que o usuário não tem.
- Candidatar-se a vagas sênior/irrelevantes, ou duas vezes à mesma vaga.
- Digitar senha, ou responder pergunta pessoal/salarial fora das regras sem perguntar.
- Gastar o limite do Pro a ponto de o usuário não conseguir usar o Claude no dia.
- Custo mensal novo sem o usuário decidir.

## 3. Restrições (verificadas na documentação oficial em 2026-11-20)

- **Rotinas na nuvem do Claude Code** (`/schedule`, claude.ai/code/routines): disponíveis no Pro, rodam com o computador desligado, usam os conectores do claude.ai do usuário (Gupy, Notion, Google Drive, Gmail quando autorizado). O ambiente padrão ("Limited") **bloqueia sites fora de uma lista**; é preciso configurar o ambiente como "Full" ou liberar os domínios das fontes de vagas e do Telegram. Rotinas rodam sobre um repositório GitHub.
- **Limite diário de rotinas no Pro**: fontes secundárias falam em ~5 execuções/dia, não confirmado. O desenho usa no máximo 2 execuções de rotina por dia.
- **Cowork (Claude Desktop)**: pode abrir sites, clicar e preencher formulários, inclusive no Chrome do usuário via Claude in Chrome. **Não confirmado** se uma tarefa *agendada* consegue usar o Chrome logado sem o usuário presente → precisa de teste (ver §6, passo 0).
- **Limite de uso do Pro**: compartilhado entre claude.ai, Claude Code, Desktop e rotinas; janela de 5 horas + teto semanal; valores não publicados. Envio pelo navegador é a parte mais cara.
- **Notificação no celular**: não há push oficial para rotinas na nuvem ou Cowork.
- **Gmail**: conector existe mas **precisa ser autorizado** pelo usuário nas configurações de conectores do claude.ai.
- **Conector Gupy – Candidato**: já conectado; só **busca e lê** vagas e empresas (`search_jobs`, `get_job_by_id`, `list_companies`, `get_company_by_id`). **Não envia candidatura.**
- **LinkedIn**: proíbe automação e detecta bots. Só fontes que não usam a conta: busca pública de vagas sem login e e-mails de alerta de vagas.
- **Ranking da Gupy** usa o perfil único do candidato na plataforma — não dá para ajustar por vaga.
- Computador: o pessoal do usuário (de mesa ou notebook, a confirmar na configuração). Ele **suspende normalmente** e é acordado pelo **Agendador de Tarefas do Windows** ("despertar o computador para executar esta tarefa") 5 min antes de cada ciclo, voltando a suspender depois. Motivo: deixar o PC ligado o dia todo custaria ~R$ 10–15/mês de luz, quase todo o teto de R$ 20. Requer "Exigir entrada ao voltar: Nunca" (decisão do usuário). Em notebook, só funciona na tomada e com a ação de tampa ajustada.
- **Ser o primeiro a se candidatar não aumenta a nota** do ranking (que vem da compatibilidade perfil × vaga), mas aumenta a **visibilidade** (recrutadores olham os primeiros lotes; vagas fecham cedo). Empresas publicam mais em horário comercial, principalmente de manhã (tendência geral, não dado exato). Por isso: dois ciclos de busca + envio por dia.
- **Janelas de 5 h do Pro**: cada ciclo fica numa janela própria (intervalo ≥ 5 h entre ciclos), para não disputar limite entre si. O teto semanal não muda.

## 4. Abordagens consideradas

| | Como funciona | Troca |
|---|---|---|
| **A) Nuvem + envio com 1 clique** | Rotina na nuvem (madrugada) busca, dá nota, prepara material e monta a fila. De manhã o usuário abre o Claude Desktop e dispara "enviar fila". | Garantido pela documentação. Exige 1 clique por dia. |
| **B) Nuvem + envio agendado no PC** ✅ | Igual à A, mas o envio também é uma tarefa agendada no Cowork (logo após a busca de cada ciclo) com o PC acordado. Se o teste do passo 0 falhar, cai para A sem mudar o resto. | Mais automático. Depende de comportamento não confirmado; tem fallback. |
| **C) Tudo no PC** (como o original) | Uma única tarefa Cowork faz tudo. | Mais simples, mas nada roda se o PC não ligar e todo o uso cai numa janela de limite. |

**Escolhida: B** (com A como fallback). O usuário pediu automático e disse "se for a melhor opção pode seguir"; a escolha entre A/B/C foi decisão do Claude. A divisão nuvem/PC também espalha o uso do Pro em duas janelas de 5 h.

Também foi considerado e descartado: scripts Python + GitHub Actions com API gratuita do Gemini (sugestão de comentário da publicação original) — descartado porque o usuário quer usar o Claude Pro que já paga, e manter raspadores próprios aumenta manutenção. Raspadores simples podem ser usados *dentro* da rotina quando ajudarem (decisão do builder).

## 5. Como funciona

### 5.1 Visão do dia

Dois ciclos completos (busca + envio), cada um numa janela de 5 h do Pro, mais uma checagem leve de e-mail à noite:

```
07:55  Windows acorda o PC (monitor pode ficar apagado)
08:00  CICLO 1 — janela 08:00–13:00
       ROTINA NA NUVEM: buscar → normalizar → remover duplicadas → nota
         → decidir destino → preparar material → ler e-mails
         → atualizar painel → alerta Telegram
       ~08:20 TAREFA COWORK NO PC (B) — ou "enviar fila" manual (A):
         ler respostas do usuário no Notion → enviar até 5 da fila
         → parar e perguntar quando bater numa regra → atualizar painel
       PC volta a suspender
       Pega: vagas da tarde anterior e da noite (antes do recrutador abrir o sistema)

12:55  Windows acorda o PC
13:00  CICLO 2 — janela 13:00–18:00
       mesma sequência; a busca só processa vagas novas (barata)
       Pega: o pico de publicação da manhã, no mesmo dia

20:00  ROTINA NA NUVEM, só e-mail (leve; PC pode estar dormindo)
       convites de teste/entrevista/prazos do dia → painel + alerta

Domingo  RELATÓRIO SEMANAL (dentro do ciclo 1 de domingo)
```

- Se o PC não acordar, a parte da nuvem roda mesmo assim (busca, nota, "envie você", alertas); só o envio automático espera o próximo ciclo.
- Se o limite do Pro acabar no meio de um ciclo, o restante da fila passa para o próximo ciclo, sem perda.
- Horário exato de cada etapa é ajustável na configuração.

### 5.2 Perfil e regras (escritos pelo usuário, uma vez)

Arquivos de configuração que o agente lê em toda execução:
- **Perfil real**: experiências, projetos, formação, habilidades com nível honesto (ex.: "SQL — uso diário", "React — projeto pessoal"). É a única fonte de verdade para ajustes de currículo.
- **Dois currículos base**: Dados e Desenvolvimento (a partir dos currículos atuais do usuário).
- **Alvos**: cargos/palavras-chave por frente; níveis aceitos (júnior, pleno); outras áreas de tecnologia aceitas.
- **Filtros duros**: salário mínimo, localização/modalidade, níveis rejeitados (sênior, especialista, liderança).
- **Empresas-alvo**: lista de empresas cujos sites de carreira o agente verifica.
- **Amostras de escrita**: 2–3 textos do usuário para o tom da apresentação.
- **Banco de respostas aprovadas**: respostas a perguntas comuns de triagem (pretensão, disponibilidade, por que a empresa, etc.).
- **Nunca fazer**: inventar habilidade/experiência; digitar senha; **criar conta** em qualquer site; responder pergunta pessoal, de saúde, diversidade ou salário fora do banco sem perguntar; aceitar qualquer termo além do consentimento padrão de dados pessoais (ver §5.7); fazer teste.
- **Pode fazer sozinho** (decidido pelo usuário): aceitar o consentimento padrão de privacidade/LGPD da candidatura; responder **"não" com honestidade** a perguntas diretas de sim/não ("Você tem experiência com X?") quando o perfil real não cobre, e seguir.
- **Nota de corte**: começa em 65, ajustável.
- **Limite de envios automáticos** (proposta: 5 por ciclo, 10/dia, ajustável) para proteger o limite do Pro.

### 5.3 Busca (nuvem)

| Fonte | Como |
|---|---|
| Gupy | Conector `search_jobs` com as palavras-chave das duas frentes + `get_job_by_id` para descrição completa. |
| LinkedIn | Busca pública de vagas sem login + e-mails de alerta de vagas do LinkedIn (Gmail). Nunca usa a conta. |
| Indeed, Catho, Vagas.com | Páginas públicas quando acessíveis; **e-mails de alerta** dessas plataformas como fonte robusta (sites com bloqueio anti-bot não quebram a busca). |
| Sites de carreira | Lista de empresas-alvo. Muitas usam Gupy (cobertas pelo conector); outras ATS comuns têm páginas públicas de vagas. |

Para cada vaga do LinkedIn, o agente segue o link "Candidatar-se" e registra o **destino real** (Gupy, ATS da empresa, ou Candidatura simplificada do LinkedIn).

**Duplicadas**: mesma vaga em fontes diferentes vira um item só (empresa + título normalizado + local, e URL de destino). Vaga já vista em dias anteriores não é reprocessada.

### 5.4 Nota (0–100)

Componentes (pesos são decisão do builder, registrados na configuração):
- Cobertura de requisitos **obrigatórios** pelo perfil real.
- Cobertura de requisitos **desejáveis**.
- Encaixe de nível (júnior/pleno) e de frente (Dados, Dev, outra área aceita).
- **Bônus de crescimento**: sinais de plano de carreira — "plano de carreira", "PDI", trilha/programa de desenvolvimento, mentoria, promoção interna.
- Filtros duros (salário, local, nível) → descarte direto, com motivo.

Toda vaga recebe **nota + motivo em uma frase** no painel, inclusive descartadas.

### 5.5 Destino

- Nota ≥ corte **e** destino Gupy/site de carreira → fila **envio automático**.
- Nota ≥ corte **e** destino Candidatura simplificada do LinkedIn (ou destino desconhecido) → lista **"envie você"**, com link, nota, motivo, texto de apresentação e currículo ajustado prontos.
- Nota < corte → **descartada** (fica no painel com motivo).

### 5.6 Material por vaga (o que melhora a triagem)

- **Currículo ajustado** (PDF), a partir do currículo base da frente: usa os termos exatos da vaga para o que o perfil real comprova, reordena experiências/projetos pela relevância, ajusta o resumo. Usado onde o site aceita currículo por candidatura. **Validação obrigatória**: toda habilidade/termo no currículo ajustado tem que existir no perfil real; se não existir, não entra.
- **Texto de apresentação** no tom das amostras do usuário, citando 1–2 pontos concretos da vaga.
- **Respostas de triagem**: só do banco aprovado; pergunta nova → para e pergunta ao usuário, e a resposta dele entra no banco.
- Material fica acessível ao PC para o envio (local exato é decisão do builder; ex.: Google Drive ou repositório).

### 5.7 Envio (PC, Cowork)

- Navegador com o usuário já logado na Gupy e nos sites de carreira onde ele **criou conta manualmente** (empresas que mais quer). O agente nunca digita senha nem cria conta.
- Site que exige login/conta que o usuário não tem → vaga vai para **"envie você"** (não é erro).
- Processa a fila por nota decrescente até o limite diário.
- **Segue sozinho** em: consentimento padrão de privacidade/LGPD; pergunta direta sim/não sobre requisito (responde com a verdade do perfil real, inclusive "não"); perguntas cobertas pelo banco de respostas.
- **Para e pergunta** quando: pergunta aberta fora do banco, pedido de senha/login, teste/desafio, qualquer termo além do consentimento padrão (contrato, exclusividade, cobrança), formulário que não entende.
- **Canal de resposta**: a pergunta vai para o painel do Notion (status "aguardando você", com a pergunta escrita) + alerta Telegram. O usuário responde no campo **"sua resposta"** do Notion, pelo celular. A próxima execução lê a resposta, conclui o envio e, quando for pergunta de triagem reutilizável, a adiciona ao banco de respostas.
- Pendências não bloqueiam as próximas vagas.
- Registra status final e horário no painel.
- No Gupy, testes de perfil/lógica que aparecem no fluxo **não** são feitos pelo agente: vaga fica "teste pendente" com alerta.

### 5.8 E-mail e alertas

- **Uma única conta Gmail** (pessoal, nunca a do trabalho), autorizada pelo usuário no conector do claude.ai. O usuário também cria **alertas de vagas** no LinkedIn, Indeed, Catho e Vagas.com apontando para esse e-mail (com filtros das duas frentes e níveis). Esses alertas são a fonte principal dessas quatro plataformas; páginas públicas são complemento.
- Lê e-mails novos e classifica em teste, entrevista, prazo, retorno/avanço, rejeição, alerta de vaga (vira fonte de busca).
- Atualiza o status da vaga correspondente no painel.
- **Alertas no celular via bot do Telegram** (gratuito): resumo diário (encontradas / enviadas / "envie você" / pendências) e alerta imediato para teste, entrevista ou prazo.

### 5.9 Painel

Base de dados no **Notion** (já conectado, gratuito, tem app de celular). Campos mínimos: vaga, empresa, fonte, destino, link, frente, nota, motivo, status, data encontrada, data de envio, versão de currículo usada, dias sem resposta, próxima ação, **pergunta do agente**, **sua resposta**.

Visões: Hoje · Envie você · Aguardando você · Em processo (testes/entrevistas) · Enviadas aguardando · Descartadas.

Status: nova → descartada | fila automática | envie você → enviada → em processo → entrevista → oferta | rejeitada | sem resposta (após N dias).

### 5.10 Relatório semanal (domingo)

- Termos que mais aparecem nas vagas-alvo e que faltam ou estão fracos no perfil Gupy/LinkedIn, com texto sugerido — **o usuário atualiza o perfil** (o agente não edita perfis).
- Lacunas reais: habilidades frequentes que o usuário não tem → lista "vale estudar".
- Funil por fonte, frente e versão de currículo: enviadas → resposta → avanço.
- Sugestão de ajuste na nota de corte se o funil indicar.

## 6. Ordem de construção (prioridade do usuário: automático e seguro)

0. **Teste (spike)**, que decide B ou A:
   - uma tarefa agendada do Cowork consegue preencher um formulário no Chrome logado sem o usuário presente?
   - com o monitor apagado e sem tela de bloqueio, funciona?
   - o Agendador de Tarefas acorda o PC e o Claude Desktop (aberto) executa a tarefa agendada após acordar? O PC volta a suspender depois?
   - no fallback A, dá para disparar o "enviar fila" pelo app do Claude no celular com o PC em casa (Remote Control ou equivalente para Cowork)?
   - fallback se acordar sozinho falhar: PC acordado só entre ~07:55 e ~13:40.
1. Perfil, regras e currículos base (com o usuário). Usuário autoriza o Gmail, cria os alertas de vagas e cria/loga contas nos sites de carreira das empresas que mais quer.
2. Busca + nota + painel (nuvem), sem envio — usuário valida as notas por alguns dias.
3. Material por vaga + lista "envie você".
4. Envio automático na Gupy, depois sites de carreira.
5. E-mail + Telegram.
6. Relatório semanal.

## 7. Decisões do Claude (o usuário pode mudar)

- Abordagem B com fallback A.
- Painel no Notion; alertas por Telegram (só envio; respostas do usuário voltam pelo campo "sua resposta" do Notion).
- Corte inicial 65; limite de 5 envios automáticos por ciclo (10/dia).
- E-mails de alerta das plataformas como fonte principal de LinkedIn, Indeed, Catho e Vagas.com.
- Ciclos às 08:00 e 13:00 (busca + envio), e-mail às 20:00 — a ideia de ciclos separados por ≥ 5 h e de juntar busca + envio foi do usuário; os horários foram proposta do Claude.
- PC suspende e é acordado pelo Agendador de Tarefas (usuário concordou).

## 8. Deixado para o builder

- Linguagem/ferramentas dentro da rotina (scripts auxiliares, geração de PDF).
- Pesos exatos da nota e normalização de duplicadas.
- Onde o material por vaga é guardado para o PC acessar.
- Estrutura do repositório GitHub (privado, gratuito) que a rotina usa.
- Formato dos arquivos de configuração.
