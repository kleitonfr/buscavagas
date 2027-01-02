# Perfil Gupy: mudanças a fazer (02/01/2027)

Atualização da análise de 17/12/2026. Base: prints do perfil Gupy de 17/12, leitura do LinkedIn de 01/01/2027,
`config/perfil.yaml`, repositórios do GitHub e dicionário de termos das vagas (16 a 28/12/2026). O perfil Gupy não foi
lido de novo: se você já aplicou algo desde 17/12, pule o item.

## 1. O que fazer, em ordem

- [ ] Trocar os textos das experiências 1 a 5 (seção 2)
- [ ] Incluir o estágio em Administração, que não estava no perfil: são 2 anos de experiência (seção 2)
- [ ] Pôr "Prefeitura de Caraguatatuba" no nome da empresa nas experiências 1 a 3 e no estágio
- [ ] Habilidades: tirar 11, adicionar 13 e clicar em Salvar (seção 3)
- [ ] Cadastrar os projetos em Conquistas, começando pelos de dados (seção 4)
- [ ] Certificados e reconhecimentos: incluir os que faltam e trocar descrições que só têm link (seção 5)
- [ ] EBAC: tirar de "Curso técnico" na Formação e cadastrar como certificado (seção 5)
- [ ] Atualizar o "Apresente-se" a cada candidatura (seção 6)

### Novidades em relação a 17/12

- **Power BI** entra nas habilidades: o projeto de Londres comprova, com dashboard e medidas DAX.
- Cinco projetos novos: crimes em Londres, pipeline da COVID-19, IA e programação, Citi Bike e BuscaVagas.
- Experiência 3 com Power Query, indicadores e as 42 horas.
- Textos novos para a iniciação científica e o estágio.
- Certificados com palavras-chave das vagas e com onde cada conhecimento foi aplicado.
- Reconhecimentos com as competências comportamentais que cada um comprova.
- Sistema de agendamento corrigido: o projeto é o `JAPA_BARBEARIA`. O texto antigo citava relatórios, lembretes, DTOs e
  bloqueios de agenda, que não estão prontos no código.

## 2. Experiências

### Experiência 1: Desenvolvedor Full Stack (08/2025 – atual)

**Empresa:** Prefeitura de Caraguatatuba – Secretaria de Tecnologia da Informação e Inovação

```text
Desenvolvimento full stack (back-end e front-end) de sistemas institucionais em PHP 8 / Laravel 12, JavaScript, Livewire e Tailwind CSS, com bancos MySQL e PostgreSQL, da modelagem do banco ao deploy em produção. Rotina com modelagem de dados, migrations versionadas, consultas SQL, manutenção e sustentação dos sistemas. Levantamento de requisitos e regras de negócio com as áreas demandantes.

• Portal LGPD360 (Prêmio InovaCidade 2026, Instituto Smart City Business America): integração de sistemas com consulta simultânea a 4 bases municipais (saúde, Central 156, ERP e RH) por três conexões de banco, painel de indicadores de adequação das 22 secretarias, mascaramento de CPF e login gov.br (OAuth 2.0 + PKCE).
• Sistema de Mapeamento LGPD (ROPA/RIPD), em produção: transações com rollback, soft delete, trilha de auditoria, rotina agendada diária de reavaliação de registros, relatórios em PDF e 3 perfis de acesso.
• Automação de processos: conversor de arquivos bancários .RET (padrão CNAB, largura fixa) para Excel, com tratamento de múltiplos layouts e de encoding.

Também: redesign do portal Estratégia Digital, front-end do Diário Oficial com acessibilidade e Design System no Figma. Uso de IA no desenvolvimento (Claude com MCP). Versionamento com Git e GitHub.

Portfólio: kleitonfr.github.io/portfolio · GitHub: github.com/kleitonfr
```

### Experiência 2: Analista de Service Desk (02/2024 – 08/2025)

**Empresa:** Prefeitura de Caraguatatuba – Secretaria de Tecnologia da Informação e Inovação

```text
Suporte técnico N1/N2 a usuários de todas as secretarias municipais. Identificação, registro e classificação de incidentes em sistemas corporativos, estações de trabalho, impressoras, servidor de e-mail e rede local, com atendimento dentro do SLA. Investigação de falhas recorrentes até a causa raiz, acompanhando o problema depois do atendimento em vez de encerrar o chamado no primeiro reparo, e documentação das soluções aplicadas. Comunicação com usuários não técnicos. Reconhecido três vezes como o colaborador que mais atendeu chamados no mês.
```

### Experiência 3: Agente Administrativo (07/2022 – 02/2024)

**Empresa:** Prefeitura de Caraguatatuba – Secretaria de Serviço Público. Confira o nome oficial: o print da Gupy tinha
"Serviços Público", e o LinkedIn usa "Serviço Público".

```text
Registro dos serviços executados pela secretaria e apoio à liderança na gestão de indicadores (KPIs).

Por iniciativa própria, automatizei em Excel avançado um relatório mensal que era montado copiando e colando entre planilhas:

• Unifiquei planilhas de vários anos em uma base de dados única, com importação e tratamento de dados no Power Query.
• Corrigi inconsistências, valores nulos e duplicidades, melhorando a qualidade dos dados.
• Fiz a análise exploratória com Tabelas Dinâmicas, cruzando categoria de serviço e período.
• Criei um dashboard navegável por ano e categoria.

Resultado: a geração do relatório mensal caiu de cerca de 42 horas para minutos, e a liderança passou a consultar os indicadores direto no dashboard.
```

### Experiência 4: Assistente de loja, Rensz Calçados (10/2021 – 06/2022)

```text
Atendimento ao cliente e apoio às áreas de vendas, caixa e estoque, com maior atuação no estoque: recebimento, conferência e armazenamento de mercadorias, e cadastro e controle de notas fiscais (DANFE) em sistema ERP.

Resultado: propus um modelo de organização do estoque que foi adotado por outras lojas da rede.
```

### Experiência 5: Iniciação Científica, CNPq / IFSP (07/2019 – 06/2020)

```text
Pesquisa com bolsa do CNPq, durante a graduação em Processos Gerenciais no IFSP, sobre o valor propagandístico das fake news.

• Coleta de dados com questionário respondido por mais de 150 participantes.
• Tratamento de dados, análise de dados e interpretação dos resultados.
• Pesquisa bibliográfica, pensamento crítico e escrita científica.

Resultado: artigo aprovado e apresentado no 31º ENANGRAD, o encontro nacional dos cursos de Administração (ANGRAD).
```

### Experiência nova: Estagiário em Administração (05/2019 – 05/2021)

**Empresa:** Prefeitura de Caraguatatuba

```text
Análise diária de documentos administrativos, registro e acompanhamento de informações em planilhas de Excel e alimentação de banco de dados, com organização e atenção a detalhes. Atendimento ao público, cadastro e acompanhamento da agenda diária de pacientes e busca ativa por telefone.
```

## 3. Habilidades: as 30 que eu deixaria

As 28 do print de 17/12 eram todas técnicas. Esta lista põe dados em primeiro lugar e inclui as comportamentais.

**Tirar (11):** SLA · Gerenciamento de Serviços de TI · Suporte Técnico · MVC · SOLID · Arquitetura de Software · MCP ·
LGPD · Gestão de Documentação Técnica · Programação Orientada a Objetos · Clean Code

Vários desses termos continuam nos textos das experiências. Se a vaga for de suporte, volte com Suporte Técnico.

**Adicionar (13):** Power BI · Estatística · ETL · Indicadores de Desempenho (KPI) · TypeScript · Integração de
Sistemas · Automação de Processos · Testes Automatizados · Comunicação · Resolução de Problemas · Trabalho em Equipe ·
Proatividade · Pensamento Analítico

**Lista final (30):**

- **Dados (11):** Análise de Dados · SQL · Python · Power BI · Excel · Dashboards · Estatística · Pandas · ETL ·
  Modelagem de Dados · Indicadores de Desempenho (KPI)
- **Desenvolvimento (14):** PHP · Laravel · JavaScript · TypeScript · API REST · Integração de Sistemas · MySQL ·
  PostgreSQL · Automação de Processos · Inteligência Artificial · Levantamento de Requisitos · Git · Docker · Testes
  Automatizados
- **Comportamentais (5):** Comunicação · Resolução de Problemas · Trabalho em Equipe · Proatividade · Pensamento
  Analítico

Se o autocompletar oferecer "Excel Avançado", use no lugar de "Excel". Reservas, caso algum nome não exista na lista da
Gupy: DAX, Google BigQuery, Visualização de Dados, Apache Spark, CI/CD, Node.js, HTML e CSS. Não incluir Scrum, Kanban nem
React enquanto não houver prática.

## 4. Projetos, para cadastrar em Conquistas

Os projetos só chegam à Gupy se você os cadastrar em Conquistas (tipo Reconhecimento, ou outro que caiba melhor).
Estão do mais recente para o mais antigo. Se for cadastrar poucos, escolha os marcados com ★.

### ★ Projeto: Crimes em Londres com Power BI (01/2027)

```text
Análise de dados de 6,4 milhões de crimes registrados em Londres de 2008 a 2016. Em Python e SQL no Google BigQuery, validei a base (13,5 milhões de linhas) e criei um modelo com tabelas de dimensões e fatos. No Power BI, montei um dashboard de quatro páginas com medidas DAX, indicadores (KPIs), sazonalidade, comparação entre bairros e score de prioridade. Achado: de 2011 a 2016, a violência contra a pessoa subiu 58%, e os crimes violentos passaram de 25% para 35% do total. github.com/kleitonfr/AnaliseLondonCrimes
```

### ★ Projeto: Pipeline de dados da COVID-19 (12/2026)

```text
Pipeline de dados (ETL) em Python: extração com SQL no Google BigQuery e limite de custo por consulta, limpeza e padronização com Pandas, 23 validações automáticas de qualidade dos dados, que interrompem a execução se algo falhar, e carga em CSV e Parquet. github.com/kleitonfr/AnaliseCovid
```

### ★ Projeto: A IA melhora os resultados, mas desenvolve quem programa? (EBAC, 12/2026)

```text
Projeto final do curso de Análise de Dados. Mais de 200 mil respostas do Stack Overflow Survey (2023 a 2025) e dados do Google Trends, com Python, Pandas, NumPy e SQL (DuckDB). Sete hipóteses testadas com estatística (qui-quadrado, V de Cramér e Spearman), testes automatizados com pytest e dashboard no Looker Studio. github.com/kleitonfr/IAeDesenvolvimento
```

### ★ Projeto: Viagens de bicicleta em Nova York (EBAC, 12/2026)

```text
Análise exploratória de 53,1 milhões de viagens do Citi Bike com SQL no Google BigQuery e Python: CTEs, funções de janela (LAG, RANK, SUM OVER), percentis e validação de nulos, duplicidades e durações. github.com/kleitonfr/AnaliseCitiBike
```

### Projeto: Portfólio com Docker e CI/CD (12/2026)

```text
Site em Laravel, Livewire, Tailwind CSS e Vite, com Dockerfile multi-stage e pipeline de CI/CD no GitHub Actions com deploy no GitHub Pages. kleitonfr.github.io/portfolio
```

### Projeto: BuscaVagas, agente de IA (11/2026 – atual)

Sem link de propósito: o repositório mostra seu salário mínimo e suas anotações de entrevista.

```text
Agente em Python que busca vagas, avalia cada uma com um LLM (Claude) e regras de negócio em código, e organiza o resultado em um painel. Automação de processos e integração de sistemas por API REST (Gupy, Apify, Notion e Telegram), com testes automatizados em pytest.
```

### Projeto: Estudos de Apache Spark / PySpark (12/2026)

```text
Cinco notebooks em Python com RDDs, leitura e escrita em CSV e Parquet, limpeza com DataFrames, integração com joins, feature engineering, Spark SQL e análise de dados do YouTube. github.com/kleitonfr/apache-spark-rdd
```

### Projeto: Sistema de agendamento para barbearias (pessoal, em andamento)

```text
Base de um sistema de agendamento multi-tenant em PHP 8.3 e Laravel 13, com UUID e soft delete. Regras de negócio de clientes, serviços, horário de funcionamento, feriados e férias. Desenvolvido com TDD e testes automatizados em Pest. github.com/kleitonfr/JAPA_BARBEARIA
```

### Projeto: Agentes de IA com LangChain e MCP (estudo, 10/2026)

```text
Dois agentes em Python com LangChain e Claude: um escolhe entre ferramentas conforme a pergunta, e o outro carrega as ferramentas de um servidor MCP próprio. github.com/kleitonfr/first-agent-with-mcp
```

### ★ Projeto: Dashboard de análise de e-commerce (EBAC, 08/2026)

```text
Análise exploratória em Python com Pandas, correlação de Pearson e dashboard interativo com Plotly e Dash, com seis visualizações. github.com/kleitonfr/dashboard_ecommerce_analysis
```

### Projeto: Nest Florestal (extensão IFSP)

```text
API REST de fiscalização ambiental, feita em equipe com Node.js, TypeScript, NestJS, Prisma e MySQL. Atuei na autenticação com JWT, nas rotas de administrador, nos autos de infração e na rotina de backup. github.com/kleitonfr/nest-florestal
```

## 5. Certificados e reconhecimentos

A Gupy não tem campo de data nas conquistas: ponha emissor, carga horária e data na descrição e deixe o link do
certificado no final. Ordem: do mais recente para o mais antigo.

| Tipo | Título | Descrição |
|---|---|---|
| Certificado | Análise de Dados (em andamento) | EBAC, curso profissionalizante (02/2025 – 02/2027). Análise de dados com Python, Pandas, SQL, estatística, regressão, visualização de dados e PySpark (Apache Spark). Apliquei em projetos com Google BigQuery, análise exploratória de dados, tratamento de dados, testes de hipótese e dashboards no Power BI, no Looker Studio e no Plotly/Dash. |
| Certificado | Agentic AI Certified Foundations Associate | Oracle (10/2026). Fundamentos de IA agêntica (Agentic AI): agentes de IA, LLMs e uso de ferramentas. Apliquei em projetos em Python com LangChain, servidor MCP (Model Context Protocol), prompt engineering e integração de sistemas por API REST. |
| Certificado | n8n – Essentials: Your First Workflows | n8n (09/2026). Automação de processos e integração de sistemas com workflows no n8n, ferramenta low-code. Complementa minha prática com automação em Python, PHP e Excel e com APIs REST. |
| Certificado | Inteligência Artificial | EBAC (09/2026). Inteligência artificial, IA generativa e LLMs. Apliquei na análise de dados sobre o uso de IA por programadores, com Python, SQL e estatística, e em um agente de IA que automatiza a busca de vagas. |
| Certificado | AI Fluency: Framework & Foundations | Anthropic (08/2026). Uso responsável e eficaz de IA generativa no trabalho, com pensamento crítico na avaliação das respostas. Uso o Claude no desenvolvimento de software, com prompt engineering, MCP e validação por testes e documentação técnica. |
| Reconhecimento | Hackathon IFSP 2026 – Vaga Fácil | IFSP (07/2026). Plataforma de busca de vagas escolares criada em 30 horas, com Laravel, Livewire e MySQL. Trabalho em equipe com quatro pessoas, gestão do tempo, adaptabilidade e resolução de problemas sob prazo curto. |
| Reconhecimento | Prêmio InovaCidade 2026 – Portal LGPD360 | Instituto Smart City Business America, categoria Iniciativas (06/2026). Portal que desenvolvi da arquitetura ao deploy na Prefeitura de Caraguatatuba, com PHP/Laravel, MySQL, PostgreSQL e login gov.br (OAuth 2.0 + PKCE). Exigiu autonomia, levantamento de requisitos, comunicação com áreas não técnicas e foco no cidadão. |
| Certificado | Construindo uma Aplicação MVC com Laravel para Consulta de CEP | DIO (08/2025). Desenvolvimento web back-end em PHP e Laravel, arquitetura MVC, consumo de API REST externa (ViaCEP), validação de dados e banco de dados com migrations e Eloquent ORM. Uso PHP e Laravel em sistemas em produção. |
| Certificado | Laravel: Construindo uma API do Zero | DIO (08/2025). Construção de API REST em PHP e Laravel: back-end e integração de sistemas. Aplico Laravel no trabalho, com MySQL, PostgreSQL e autenticação OAuth 2.0, e participei do desenvolvimento de uma API REST em NestJS e TypeScript, com JWT. |
| Reconhecimento | TOP 1 – Analista de Service Desk | Prefeitura de Caraguatatuba (entre 02/2024 e 08/2025). Reconhecido três vezes como o colaborador que mais atendeu chamados no mês. Resultado de resolução de problemas com foco na causa raiz, organização e priorização de demandas, e comunicação clara com usuários não técnicos. |
| Certificado | Formação JavaScript Developer | DIO, 39 h (01/2024). JavaScript, lógica de programação e desenvolvimento front-end. Aplico com HTML, CSS, Bootstrap e Livewire em interfaces responsivas e acessíveis, e com Node.js e TypeScript em projetos de back-end. |
| Certificado | Versionamento de Código com Git e GitHub | DIO (01/2024). Controle de versão com Git e GitHub: repositórios, commits e branches. Uso no desenvolvimento de sistemas, em projetos em equipe e em CI/CD com GitHub Actions. |
| Certificado | Algoritmo e Lógica de Programação | Udemy (11/2023). Algoritmos, lógica de programação e resolução de problemas, base que aplico em Python, PHP, JavaScript e SQL. |
| Certificado | Imersão Cloud na Prática | The Cloud Bootcamp, 15 h (11/2023). Fundamentos de cloud computing (computação em nuvem). Em projetos, usei Google Cloud com BigQuery para analisar Big Data com SQL, e Cloudflare Workers em uma API REST. |
| Certificado | Sábado Tech: Iniciando a Área de Dados | GDG São Paulo (10/2023). Evento de introdução à área de dados e à carreira em análise de dados. Parte do meu aprendizado contínuo, seguido pelo curso de Análise de Dados da EBAC. |
| Certificado | Excel Avançado | Fundação Bradesco, 30 h (02/2023). Microsoft Excel avançado: tabelas dinâmicas, filtro avançado, subtotais, cenários, importação e exportação de dados. Apliquei com Power Query e dashboard de indicadores (KPIs) na automação de um relatório mensal, que caiu de cerca de 42 horas para minutos. |
| Certificado | Linux Fundamentos | FIAP, 40 h (04/2022). Sistema operacional Linux: terminal, linha de comando, arquivos e permissões. Apliquei em shell script no Ubuntu para automatizar a execução de um programa em Python e em contêineres Docker. |
| Reconhecimento | Apresentação de trabalho – SemeAd (FEA-USP) | SemeAd, Seminários em Administração da FEA-USP (11/2021). Meu TCC em Processos Gerenciais, sobre cultura empreendedora e sociedade do cansaço na pandemia, foi aprovado pela banca e apresentado no evento. Exigiu comunicação oral e escrita, pensamento crítico, organização e capacidade de explicar um tema complexo com clareza. |
| Certificado | Excel Intermediário | Fundação Bradesco (05/2021). Microsoft Excel: planilhas e organização de dados. Base para o Excel avançado, as tabelas dinâmicas e o dashboard que criei depois como agente administrativo. |
| Reconhecimento | Apresentação de artigo – 31º ENANGRAD | Encontro nacional dos cursos de Administração (ANGRAD). Artigo da iniciação científica (CNPq), sobre o valor propagandístico das fake news, aprovado e apresentado. Desenvolvi pensamento analítico na análise de dados de um questionário com mais de 150 participantes, comunicação na apresentação dos resultados e colaboração com o orientador ao longo da pesquisa. |

Cada certificado traz primeiro o tema do curso e depois onde você usou aquilo. Assim as palavras-chave das vagas entram
sem atribuir ao curso algo que ele não ensinou. Se algum tema não bater com o curso, ajuste.

**EBAC na Formação:** estava como "Curso técnico", mas o curso é profissionalizante (livre), e um recrutador pode
questionar. Se preferir manter na Formação, use o nome "Análise de Dados (curso profissionalizante livre)" e não
cadastre o certificado.

## 6. "Apresente-se" (até 1.500 caracteres)

### Para vagas de dados

```text
Transformar registros soltos em informação que ajuda a decidir é o que me levou para a área de dados. Na Prefeitura de Caraguatatuba, por iniciativa própria, automatizei em Excel, com Power Query e Tabelas Dinâmicas, um relatório mensal que levava cerca de 42 horas e passou a sair em minutos. A liderança passou a consultar os indicadores direto no dashboard.

Hoje sou desenvolvedor full stack na mesma prefeitura, com rotina de SQL (MySQL e PostgreSQL), modelagem de dados e integração de sistemas. Um dos portais que desenvolvi, o LGPD360, recebeu o Prêmio InovaCidade 2026.

Curso Análise de Dados (EBAC) e Análise e Desenvolvimento de Sistemas (IFSP, conclusão em 07/2027). Nos projetos mais recentes, analisei 53 milhões de viagens com SQL no BigQuery, testei hipóteses estatísticas em Python com mais de 200 mil respostas e montei um dashboard em Power BI sobre 6,4 milhões de crimes em Londres.

Projetos: github.com/kleitonfr
```

### Para vagas de desenvolvimento

```text
Sou desenvolvedor full stack na Prefeitura de Caraguatatuba, onde construo sistemas em produção com PHP/Laravel e SQL (MySQL e PostgreSQL), do levantamento de requisitos ao deploy. O Portal LGPD360, que integra quatro sistemas municipais e usa login gov.br, recebeu o Prêmio InovaCidade 2026.

Antes, atuei no service desk, onde aprendi a investigar causa raiz e a falar com usuários não técnicos, e automatizei em Excel um relatório mensal que levava cerca de 42 horas para montar.

Curso Análise e Desenvolvimento de Sistemas (IFSP, conclusão em 07/2027) e Análise de Dados (EBAC). Também desenvolvo em Python, TypeScript e NestJS em projetos, e uso IA no dia a dia com validação por testes e documentação.

Portfólio: kleitonfr.github.io/portfolio · GitHub: github.com/kleitonfr
```

## 7. Diferenças com o LinkedIn

- **Inglês:** a Gupy diz intermediário e o LinkedIn diz "Professional working proficiency". Use o mesmo nível nos dois;
  para o intermediário (B1), a opção do LinkedIn é "Limited working proficiency".
- **Título:** o LinkedIn já começa com "Analista de Dados | Desenvolvedor Full Stack". Ao se apresentar na Gupy, siga a
  mesma ordem nas vagas de dados.

Melhorar o perfil aumenta a visibilidade, mas não garante aprovação.
[Manual de Empregabilidade Gupy](https://conteudos.gupy.io/hubfs/Ebook_Manual_completo_para_conquistar_a_vaga_dos_sonhos_2.pdf) ·
[Central de Empregabilidade](https://centraldeempregabilidade.com.br/)
