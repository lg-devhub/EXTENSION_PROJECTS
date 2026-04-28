# Catequese: Automatização em prática

Um sistema web completo para gestão de catequese paroquial, desenvolvido para digitalizar e centralizar o processo de inscrição, acompanhamento e administração de catequisandos — da Primeira Eucaristia ao Crisma.

---

## Visão Geral

O sistema oferece diferentes níveis de acesso (Usuário Comum, professor e  Administrador), permitindo que responsáveis realizem inscrições e acompanhem a situação dos catequisandos, enquanto administradores gerenciam turmas, documentos, comunicados e configurações do sistema — tudo em um único ambiente.

---

## Tecnologias Utilizadas

| Tecnologia | Função |
|------------|--------|
| Python | Linguagem principal do backend |
| Flask | Framework web e gerenciamento de rotas |
| SQLAlchemy | ORM para mapeamento e manipulação do banco de dados |
| MySQL | Banco de dados relacional |
| Flask-Login | Gerenciamento de autenticação e sessões |
| HTML5 / CSS3 | Estrutura e estilização das interfaces |
| JavaScript | Transições de página e interações no frontend |

---

## Estrutura de Páginas

### Acesso Geral
| Página | Descrição |
|--------|-----------|
| `home.html` | Tela de login do sistema |
| `register.html` | Criação de nova conta de usuário |
| `selecionar_Catequese.html` | Seleção entre Eucaristia e Crisma na inscrição |

### Área do Usuário / Responsável
| Página | Descrição |
|--------|-----------|
| `dashboard.html` | Painel principal do usuário |
| `cadastro_Eucaristia.html` | Inscrição para a Primeira Eucaristia |
| `cadastro_Crisma.html` | Inscrição para o Crisma |
| `register_cate.html` | Registro do catequisando |
| `registro.html` | Acompanhamento de registro |
| `verificar_situacao.html` | Consulta da situação do cadastro |
| `verFicha_Usuario.html` | Visualização da ficha do catequisando |

### Área do Professor / Auxiliador
| Página | Descrição |
|--------|-----------|
| `dashboard_professor.html` | Painel do professor com sua turma |
| `dashboard_auxiliador.html` | Painel do auxiliador de turma |

### Área Administrativa
| Página | Descrição |
|--------|-----------|
| `test_admin.html` | Painel principal do administrador |
| `admin_aluno_catequese.html` | Gestão de alunos de catequese |
| `admin_crismandos.html` | Gestão de crismandos |
| `admin_turmas.html` | Criação e gestão de turmas |
| `admin_comunicados.html` | Publicação de avisos e notícias |
| `admin_cronograma.html` | Gestão do cronograma de atividades |
| `admin_config.html` | Configurações gerais do sistema |
| `editar_aluno.html` | Edição de ficha do catequisando |
| `ver_Ficha.html` | Visualização completa da ficha |

---

## Modelos de Dados

| Modelo | Descrição |
|--------|-----------|
| `Usuario` | Autenticação com níveis de acesso (Comum / Admin) |
| `Responsavel` | Dados do responsável pelo catequisando |
| `Endereco` | Endereço vinculado ao responsável |
| `Catequisando` | Inscrito com curso, status e turma associada |
| `Documento` | Arquivos entregues com status de análise |
| `Turma` | Turmas com professor, auxiliador e capacidade |
| `Comunicado` | Avisos e notícias publicados pelo admin |
| `Cronograma` | Conteúdo programático por curso |
| `Configuracao` | Variáveis do sistema gerenciadas pelo admin |

---

## Níveis de Acesso

| Nível | Perfil | Permissões |
|-------|--------|-----------|
| `1` | Usuário Comum | Inscrição, acompanhamento e visualização de ficha |
| `2` | Administrador | Gestão completa do sistema |
| — | Professor | Visualização da própria turma |
| — | Auxiliador | Suporte à turma vinculada |

Obrigado!