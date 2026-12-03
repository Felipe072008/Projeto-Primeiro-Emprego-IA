# Fontes do catálogo

## Atualização em 13/11/2026

**Jooble Brasil habilitada para vagas.** A [página oficial da API](https://br.jooble.org/api/about) descreve o uso das respostas em portais próprios. A chave fornecida pelo responsável foi testada na API brasileira. O adaptador consulta três termos para Curitiba e publica somente registros com ID/link individual, requisitos e área reconhecida. A consulta cobre até quatro páginas por termo (no máximo 12 chamadas por rodada): não representa todas as vagas da fonte e não encerra itens por ausência. A disponibilidade é a observada na API, sem garantia de candidatura ainda aberta na empresa.

O campo `link` da API Jooble aponta para o anúncio no Jooble. O campo opcional `source` informa o nome do site de origem e é gravado como `publisher`. Para vagas antigas ou respostas sem esse nome, o cartão mostra apenas “Via Jooble”. O site abre o endereço recebido, e o candidato pode seguir pelo Jooble quando houver link para a origem.

O recebimento real no PythonAnywhere foi confirmado. Os cursos não usam a Jooble e continuam sem adaptador automático. A EV.G foi excluída das fontes ativas e seus três cursos foram removidos, por solicitação do responsável; a avaliação abaixo permanece apenas como histórico.

## Avaliação histórica de 09/11/2026 (Brasília)

Esta é a avaliação técnica desta integração, não uma autorização jurídica geral. Acesso público, `robots.txt` e preço zero de um curso não equivalem a licença para republicar um catálogo. Nenhum contrato, conta ou serviço pago foi criado. Não houve coleta em massa de páginas de anúncios, contorno de login/CAPTCHA/bloqueio nem cópia de descrições completas.

O registro usado pelas rotas está em `data/fontes_catalogo.json`, com domínio/link, custo conhecido, documentação, permissão, dados disponíveis e motivo por fonte.

| Fonte | Classificação | Evidência e limite encontrado |
|---|---|---|
| EV.G / Enap | **Pendente** | [Catálogo oficial](https://www.escolavirtual.gov.br/catalogo) oferece [CSV](https://www.escolavirtual.gov.br/catalogo/exportar/csv). Primeiro download retornou HTML de manutenção. [Enap](https://enap.gov.br/acesso-a-informacao/dados-abertos/) declara reúso de bases publicadas no Portal Brasileiro de Dados Abertos; falta confirmar o vínculo da licença com este CSV, seu esquema, completude e estados por oferta. Não usar base de alunos como catálogo. |
| Emprega Curitiba | **Somente link oficial** | [Prefeitura identifica o portal gratuito](https://www.curitiba.pr.gov.br/noticias/confira-as-vagas-de-trabalho-disponiveis-no-site-emprega-curitiba/85486). Consulta automatizada do portal recebeu 403. Não foi confirmado API/feed autorizado de redistribuição; não insistir em contornar o bloqueio. |
| CIEE, prioridade PR | **Somente link oficial** | [CIEE/PR](https://www.cieepr.org.br/) aponta para [busca oficial](https://autoweb.cieepr.org.br/Estudante/vagas-externo). Não foi confirmada API/feed e autorização de republicação. Acesso público e candidatura cadastrada são coisas distintas. CIEE nacional não foi usado como substituto de vagas do Paraná. |
| InfoJobs Brasil | **Somente link oficial** | [Aviso legal](https://www.infojobs.com.br/legal/aviso-legal-para-candidatos__15727.aspx), seção de propriedade intelectual, restringe republicação em outros sites sem autorização. Não houve obtenção de licença/API para essa finalidade. |
| Catho | **Somente link oficial** | [Termos de API](https://assets.catho.com.br/consents-prod/terms/termos-de-uso-api-publica-v1.pdf) descrevem integração de recrutadores/anúncio de vagas; não comprovam leitura livre de todo o catálogo ou licença de agregação. Não confundir anúncio gratuito com API gratuita de redistribuição. |
| Indeed | **Somente link oficial** | [Termos](https://br.indeed.com/legal) impõem condições a APIs, armazenamento e redistribuição. Não foi confirmado acesso permitido para este uso. |
| Meu Emprego | **Removido da configuração em 09/11/2026** | Domínio não confirmado; registro histórico da avaliação anterior. Não é retornado pelas rotas nem pelo comando. |
| Prefeitura / IMAP — estágios | **Pendente, piloto separado** | [Conjunto oficial](https://dadosabertos.curitiba.pr.gov.br/conjuntodado/detalhe?chave=26200d9a-eff9-434c-8858-36b8eb6ebea6) e [regras de reúso](https://dadosabertos.curitiba.pr.gov.br/informacoes/regrasutilizacao/5). [Espelho oficial vinculado](https://dadosabertos.c3sl.ufpr.br/curitiba/IMAPEstagios/) entregou documentação e metadados, não vagas. O PDF, apesar de publicado sob data de 2024, descreve serviço de 2015, com órgão/área/turno/escolaridade/endereço, sem ID ou link individual. Teste HTTPS falhou por certificado incompatível. Não foram enviadas credenciais nem desativada validação TLS. |
| Aprenda Mais / MEC | **Somente link oficial** | [Portal](https://aprendamais.mec.gov.br/) e [ajuda](https://aprendamais.mec.gov.br/mod/page/view.php?id=134111). Cursos e turmas públicos não comprovam API/feed autorizado; matrícula, prazo e certificação precisam de conferência por oferta. Sem API paga. |
| Sebrae | **Somente link oficial** | [Catálogo oficial](https://loja.sebrae.com.br/cursos/cursos-online) contém ofertas e preços; [exemplo de página](https://loja.sebrae.com.br/gest-o-financeira-1-372000026927). Não foi confirmada permissão/API de redistribuição. Não extrapolar gratuidade ou certificado de um curso para todos. |
| Prime Cursos | **Somente link oficial** | [Portal](https://www.primecursos.com.br/) distingue conteúdo gratuito de certificado pago; [contrato](https://www.primecursos.com.br/contrato-de-prestacao-de-servicos/) não comprova feed autorizado de agregação. A futura integração pode listar conteúdo integral gratuito com certificado pago, devidamente marcado. |
| Coursera | **Somente link oficial** | [Termos](https://www.coursera.org/about/terms) limitam a licença de uso; não foi confirmada autorização de redistribuição. Cadastro, prévia, teste temporário e auxílio financeiro não serão interpretados como conteúdo integral gratuito. |

## Antes de ativar uma fonte

Confirmar acesso e licença para a finalidade, obter uma resposta real oficial, documentar esquema/paginação e evidência de completude, ID/link individual, abertura e requisitos/condições. Só então adicionar o adaptador e mudar `classification` para `verified_sync`. Alterar apenas o JSON não habilita uma importação: o registro `ADAPTERS` também exige um adaptador implementado e revisado.

Para a Prefeitura, o reúso exige citar órgão/fonte, Portal de Dados Abertos, instante de acesso e o aviso de que o portal/órgão não garantem autenticidade, qualidade, integridade e atualidade após disponibilização para uso secundário. Isso deve integrar o contrato de atribuição do adaptador antes de ativação. A licença de dados abertos não se estende automaticamente ao portal Emprega Curitiba.

## O que efetivamente retornou dados

- EV.G: HTML de manutenção; **zero cursos importados**.
- Espelho de estágios: PDF de documentação e XML de metadados; **zero vagas importadas**.
- Serviço de estágios: falha de certificado HTTPS; sem consulta autenticada.
- Demais fontes: consulta documental/páginas oficiais somente; **zero registros importados**.
- Motor de importação: sucessos comprovados exclusivamente em fixtures sintéticas de teste, não em fontes reais.

## Cursos incluídos em 03/12/2026

Foram cadastradas manualmente 27 ofertas livres das dez áreas e preservados os nove cursos anteriores. Os registros levam à página individual da instituição e usam resumos próprios. A data de revisão da seleção é 10/12/2026. Essa data define quando o site volta a exigir conferência e não representa o encerramento de inscrições.

| Instituição | Ofertas | Condições |
| --- | ---: | --- |
| Cursa | 16 | Aulas e certificado gratuitos. O aplicativo é necessário para emitir o certificado. Menores seguem as condições de participação ou autorização do responsável quando exigidas. [Certificação](https://cursa.app/pt/certificado), [termos](https://cursa.app/pt/termos-de-uso) |
| Kultivi | 4 | Matrícula e certificado gratuitos nas ofertas selecionadas. As horas indicam duração do conteúdo. [Exemplo de oferta e condições](https://kultivi.com/curso/introducao-a-seguranca-do-trabalho) |
| Prime Cursos | 7 | Conteúdo e avaliação gratuitos. Certificado digital opcional de R$ 49,90 por curso, valor conferido em 03/12/2026. As horas são a carga indicada para o certificado. [Preço oficial](https://www.primecursos.com.br/quanto-custa-o-certificado/), [FAQ](https://www.primecursos.com.br/faq-perguntas-frequentes/) |

Três indicações da pesquisa ficaram pendentes:

- [Departamento pessoal completo](https://cursa.app/pt/curso-gratuito/departamento-pessoal-pessoal-completo-bgfc). A grade inclui rotinas com SEFIP e GFIP. Falta confirmar se as aulas distinguem quando esses procedimentos são históricos e quando se aplicam, conforme a [documentação do eSocial](https://www.gov.br/esocial/pt-br/documentacao-tecnica/manuais).
- [Legislação do SUS](https://cursa.app/pt/curso-gratuito/legislacao-do-sus-bbf). A página identifica a legislação estudada, mas não confirma se as aulas acompanham as alterações do texto legal.
- [Biossegurança e Segurança do Trabalho para área de Saúde](https://cursa.app/pt/curso-gratuito/etica-na-saude-dhcd). A grade inclui PPRA. Falta confirmar como as aulas apresentam a transição para o PGR, estabelecida pelo [Ministério do Trabalho e Emprego](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/inspecao-do-trabalho/pgr/faq-perguntas-e-respostas-gro-e-pgr-da-nr-01.pdf).

### Segunda seleção da pesquisa

Foram adicionados mais nove cursos livres, todos com acesso e certificado gratuitos. A revisão também ficou para 10/12/2026.

- **Fundação Bradesco (5).** FluêncIA exige 16 anos e nota mínima de 70% após concluir os módulos. Os quatro módulos Office 365 aceitam estudantes a partir de 14 anos e emitem certificado de participação após o quiz. O prazo de conclusão informado é de 60 dias após a matrícula. [FluêncIA](https://www.ev.org.br/cursos/fluencia), [exemplo de módulo Office 365](https://www.ev.org.br/cursos/microsoft-office-365-conhecendo-o-teams)
- **SENAI-SP (2).** Segurança Cibernética e Desvendando Biocombustíveis aparecem com inscrição na opção SENAI Online. Os requisitos de idade e escolaridade foram registrados conforme divulgados pelo SENAI-SP. [Segurança Cibernética](https://www.sp.senai.br/curso/por-dentro-da-seguranca-cibernetica/102411), [Biocombustíveis](https://www.sp.senai.br/curso/desvendando-biocombustiveis/104461)
- **Sebrae (2).** Os links levam às mesmas ofertas da pesquisa na loja nacional. Os cursos estão identificados como online e a inscrição permanece com status de consulta à instituição. As páginas públicas não confirmam videoaulas gravadas, idade mínima ou elegibilidade de moradores do Paraná. [Fluxo de caixa](https://loja.sebrae.com.br/como-controlar-o-fluxo-de-caixa-1-2151), [Gestão de pessoas](https://loja.sebrae.com.br/gest-o-de-pessoas-1-371440100237)
