# PrimeiroEmprego IA

Plataforma Flask para organizar perfil e currículo, consultar oportunidades em Curitiba e explorar cursos. O perfil começa vazio. Vagas e cursos exibem um link para a oferta e a data da consulta. Nas vagas automáticas, o link abre o anúncio no Jooble.

## Executar localmente

No PowerShell, nesta pasta:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Abra <http://127.0.0.1:5000>. A aplicação usa SQLite e cria o banco localmente. Para testes separados, defina `FIRST_JOB_DATABASE` e `FIRST_JOB_UPLOAD_DIR` antes de iniciar. O site não exige chave de API paga.

## Vagas e cursos

- Seleção conferida em **08/10/2026**: 16 anúncios individuais de Curitiba/PR (3 de aprendizagem, 11 de estágio e 2 CLT de entrada) e 11 cursos online gratuitos com certificado, cobrindo as dez áreas do perfil. Consulte a [pesquisa, fontes e matriz de cobertura](docs/pesquisa-oportunidades.md).
- **Área profissional desejada** oferece 24 escolhas focadas em início de carreira. `scripts/gerar_areas_profissionais.py` gera `static/areas_profissionais.json`. As vagas consideram área e tipo de contrato; cursos consideram a área, independentemente do contrato. Perfis antigos em texto livre continuam reconhecidos pelos termos conhecidos, sem sobrescrever o que o usuário informou.
- As páginas exibem correspondência direta, áreas correlatas e a opção de explorar todas as áreas e contratos. A busca usa título, instituição/empresa e resumo. Selecionar uma área não garante que haja vaga ativa para cada contrato nem que o candidato preencha os requisitos.
- Cada cartão abre detalhes internos e oferece um link para a vaga ou curso. Vagas automáticas exibem “Via Jooble” e mostram o nome da fonte original quando informado pela API. A partir do Jooble, é possível seguir para o site de origem quando houver link. Cursos mostram as condições e o custo do certificado. Candidaturas na Gupy e na Central de Estágios exigem cadastro na fonte; os resumos não exigem login nessas plataformas. As instituições de ensino também pedem cadastro para matrícula.
- Vagas ficam ocultas após `expires_on` ou `review_by`, o que ocorrer primeiro. A revisão geral desta seleção vence em **22/10/2026**, mas há anúncios com prazo anterior (por exemplo, CELEPAR em **09/10/2026**). Cursos têm datas de revisão por oferta. A seleção incluída em 03/12/2026 tem revisão prevista para 10/12/2026. Antes de renovar datas, abra a fonte e confira disponibilidade, requisitos e condições. O catálogo reúne vagas verificadas manualmente e vagas importadas do Jooble.
- Para ver anúncios vencidos ou próximos de revisão: `.\.venv\Scripts\python.exe scripts\review_catalogo_oportunidades.py`. Registros de vagas exigem `entry_level: true` e `contract_type` (`aprendiz`, `estagio` ou `clt`), além de URL HTTPS individual, Curitiba/PR, fonte, resumo, requisitos, áreas e datas. Cursos exigem informação de `certificate`, com `certificate_source` e `certificate_cost` documentando a certificação. Não publique bancos de talentos como vagas abertas.

## Cadastro do perfil por blocos

Meu perfil tem editores independentes para contato, pretensões, experiências, formação, cursos, habilidades, idiomas, projetos e disponibilidade. Cada seção salva somente seus próprios dados e mantém a pessoa no bloco editado. Experiências, formações, cursos, idiomas e projetos aceitam vários registros; habilidades usam etiquetas. Cancelar descarta alterações não salvas, com aviso quando houver mudanças.

O perfil básico considera telefone, idade, cidade, estado, área principal, escolaridade, habilidades e idiomas. Experiência profissional, cursos extras e projetos não são necessários para alcançar 100%. É possível declarar que ainda não há experiência profissional. Remover o último idioma ou habilidade torna o perfil básico incompleto novamente.

Ao iniciar o Flask, `init_db()` cria a tabela adicional `profile_sections`, sem alterar ou apagar as colunas e os textos antigos de `profiles`. Esses textos continuam disponíveis como “Informações anteriores”, editáveis no respectivo bloco. Nenhum texto é interpretado como empresa, cargo ou data automaticamente. As novas seções são armazenadas por usuário; currículos já gerados permanecem como estavam, e novos currículos usam os dados que a pessoa revisou. Mantenha uma cópia do banco antes de atualizar uma instalação publicada.

A API de seção é `PATCH /api/profile/<section>`, com um objeto completo daquela seção. As seções são `contact`, `goals`, `experiences`, `education`, `courses`, `skills`, `languages`, `projects` e `availability`. Erros retornam HTTP 400 com `errors` por campo. A rota antiga `PUT /api/profile` permanece para compatibilidade com clientes antigos; a interface nova usa apenas as rotas de seção.

Recomendações priorizam a área principal, depois as áreas secundárias e as correlatas. Tipos de contrato marcados no perfil filtram vagas; se não houver marcação, são usados os tipos das áreas escolhidas. Cursos independem do contrato. Modalidade de trabalho e disponibilidade são informativas: os anúncios precisam ser conferidos na fonte. Cursos recomendados nunca são adicionados automaticamente às certificações da pessoa.

## Currículo e análise gratuita

O envio aceita apenas PDF real, até 8 MB e 20 páginas. PDFs digitalizados podem ser guardados, mas precisam de OCR para análise. O gerador PDF inclui as informações que a pessoa revisou no formulário, com localização e contato editáveis. A revisão automática da estrutura funciona sem serviço externo.

A análise contextual com IA usa [Ollama para Windows](https://docs.ollama.com/windows), instalado **no computador que executa o Flask**. Você escolheu instalá-lo depois. Quando quiser ativar:

1. Instale Ollama pela [página oficial](https://ollama.com/download/windows). A instalação do Windows ocupa pelo menos 4 GB, além do espaço do modelo. Em computador com aproximadamente 8 GB de RAM, o projeto está configurado para o modelo leve `qwen3:1.7b`.
2. No PowerShell, execute `ollama pull qwen3:1.7b`.
3. Confirme com `ollama list` e mantenha o serviço Ollama iniciado. Reinicie o site, se necessário.
4. Acesse **Meu currículo → Analisar currículo**. O relatório indica quando a análise contextual foi feita por IA local. Se o modelo estiver indisponível ou falhar, ele informa isso e mostra apenas a revisão automática.

O texto extraído do PDF é enviado apenas ao serviço Ollama local em `127.0.0.1:11434` para a análise contextual. Não há envio do currículo a uma API paga por este código. O modelo pode errar; sugestões de redação devem ser conferidas antes de uso.

## Verificações

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
node --check static\interface_site.js
node --check static\editor_perfil.js
node tests\verificar_interface.cjs
```

## Antes de publicar

Configure `SECRET_KEY`, HTTPS, servidor de produção e proteção adequada dos dados antes de expor o site publicamente. A navegação por histórico foi implementada; configuração de conta, recuperação de acesso e política de privacidade ainda precisam de revisão conforme o relatório abaixo.
# Auditoria de 28/10/2026

Esta cópia contém correções de validação, acessibilidade, catálogos, navegação e versões de currículo. Consulte [o relatório de implementação](docs/auditoria-2026-10-28/RELATORIO.md) para evidências, migração compatível, execução, implantação e reversão. Nada foi publicado automaticamente.

## Mapa dos arquivos

Os nomes descritivos estão em português, sem acentos para facilitar comandos e imports.

| Nome anterior | Nome atual |
|---|---|
| `catalog.py` | `catalogo_oportunidades.py` |
| `profile_data.py` | `dados_perfil.py` |
| `resume_analysis.py` | `analise_curriculo.py` |
| `resume_documents.py` | `documentos_curriculo.py` |
| `static/app.js` | `static/interface_site.js` |
| `static/profile.js` | `static/editor_perfil.js` |
| `static/styles.css` | `static/estilos_base.css` |
| `static/redesign.css` | `static/estilos_interface.css` |
| `static/locations.json` | `static/cidades_estados.json` |
| `static/occupations.json` | `static/areas_profissionais.json` |
| `templates/index.html` | `templates/pagina_principal.html` |
| `scripts/build_career_options.py` | `scripts/gerar_areas_profissionais.py` |
| `scripts/review_catalog.py` | `scripts/revisar_catalogo.py` |
| `tests/test_app.py` | `tests/test_aplicacao.py` |
| `tests/test_audit.py` | `tests/test_seguranca_regressoes.py` |
| `tests/test_profile_sections.py` | `tests/test_secoes_perfil.py` |
| `tests/test_resume_layout.py` | `tests/test_layout_curriculo.py` |
| `tests/check_frontend.cjs` | `tests/verificar_interface.cjs` |

`app.py` continua sendo o ponto de entrada do servidor. `requirements.txt` lista as dependências; `templates/` guarda o HTML e `static/` os recursos servidos ao navegador. Os nomes dessas pastas seguem a convenção do Flask.

`data/jobs.json` contém vagas e `data/courses.json` contém cursos; seus nomes correspondem aos tipos usados pela API. `uploads/` guarda os PDFs enviados: os identificadores nos nomes evitam colisões e são referenciados pelo banco. Não renomeie esses PDFs manualmente. `.gitkeep` mantém a pasta vazia no Git.

Para entender o fluxo, comece pelas rotas em `app.py`, siga para o módulo responsável pelo assunto e depois para `interface_site.js` e `editor_perfil.js`. A folha `estilos_interface.css` é carregada depois de `estilos_base.css` e complementa seus estilos. Os testes verificam rotas, validações, seções do perfil, layout dos PDFs e funções da interface.

Os relatórios em `docs/` são registros históricos e podem mencionar os nomes antigos. Ao atualizar outra instalação, leve todos os arquivos renomeados e suas referências juntos; o comando de inicialização continua sendo `python app.py`.

## Backend do catálogo: contrato e rotina de atualização

As rotas de vagas e cursos têm metadados de fontes, estados de validade e filtro
`certificate_free=1`. Consulte o [contrato para o Front End](docs/catalogo/CONTRATO_FRONTEND.md),
a [avaliação das fontes](docs/catalogo/FONTES.md) e os [comandos e agendamento](docs/catalogo/OPERACAO.md).

Em 12/11/2026, a Jooble Brasil foi integrada e a entrega real de vagas ao PythonAnywhere foi
confirmada pelo GitHub Actions e pelo banco remoto. O workflow da `main` contém agenda diária
às 06h17 de Brasília e execução manual; consulte as evidências em OPERACAO.md.
Cursos continuam sem importação automática. O catálogo manual mantém suas datas e a EV.G foi removida.

## Revisão atual de vagas e confirmação de cursos

Em 09/11/2026, foram conferidas as 17 vagas antigas nas páginas oficiais: 8 continuavam abertas,
8 foram confirmadas encerradas e 1 estava indisponível. Foram incluídas 5 ofertas verificadas,
totalizando 13 vagas publicadas em Curitiba; o acervo anterior foi preservado no histórico.
Consulte a [revisão por anúncio e o teste de Administração](docs/catalogo/REVISAO_ATUAL.md).
As datas de inscrição foram extraídas das fontes; a revisão diária não é uma prorrogação da oferta.
Meu Emprego foi retirado da configuração. A conta de hospedagem confirmada e usada na instalação
é `PrimeiroEmpregoIA`; a rotina executa no GitHub Actions, sem depender da aba Tasks nem do notebook.

## Termos, privacidade e preferências de cookies

As rotas públicas `/termos-de-uso`, `/politica-de-privacidade` e `/cookies` compartilham a identidade visual do site.
O cadastro exige aceite explícito da versão `2026-11-13` dos Termos; cookies opcionais são independentes.
Ao iniciar o Flask, a tabela `terms_acceptances` é criada sem atribuir aceites a usuários anteriores.
O gerenciador controla o armazenamento dos filtros; rejeitar preserva o uso da plataforma.
As fontes visuais são locais e não há Analytics ou publicidade instalados.

Veja o [inventário, testes e pendências antes de publicação](docs/legal/IMPLEMENTACAO.md).
As configurações e os documentos desta etapa foram preparados localmente; não houve deploy.

## Administração

Painel com autenticação separada, controle de usuários e catálogo: [implementação, arquivos e aplicação no PythonAnywhere](docs/admin/IMPLEMENTACAO.md). A conta é criada somente com `python create_admin.py` no console; não há cadastro administrativo público.
