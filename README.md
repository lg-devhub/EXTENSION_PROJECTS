# Sistema de Catequese - Paróquia Sagrada Família 🙏

Bem-vindo ao Sistema de Administração e Inscrição de Catequese da Paróquia Sagrada Família! Este sistema foi projetado para facilitar a vida da secretaria paroquial, dos professores (catequistas) e dos pais/responsáveis.

## 🚀 Como Executar o Projeto Localmente

1. **Pré-requisitos:**
   - Python 3.9 ou superior instalado.
   - Gerenciador de pacotes `pip`.

2. **Instalação:**
   - Abra o terminal na pasta do projeto e instale as dependências executando:
     ```bash
     pip install -r requirements.txt
     ```

3. **Configuração (.env):**
   - Na raiz do projeto, crie um arquivo chamado `.env` (se não existir) baseado nas variáveis definidas no código para manter suas credenciais seguras. As configurações principais já estão carregadas via variáveis de ambiente.

4. **Iniciando o Servidor:**
   - Execute o aplicativo principal:
     ```bash
     python app.py
     ```
   - O site estará disponível no seu navegador em: `http://127.0.0.1:5000`

---

## 👥 Como Usar o Sistema (Perfis de Acesso)

O sistema é dividido em três perfis principais:

### 1. Administrador (Secretaria Paroquial)
**O coração do sistema.** Tem acesso total a todas as funcionalidades.
* **Acesso Padrão:** Login via `sistemacatequese@gmail.com` / Usuário: `Carla` (configurável no `.env`).
* **Gerenciar Inscrições:** Pode visualizar todos os inscritos (Eucaristia e Crisma). Pode **Analisar Fichas**, aprovar documentos enviados (RG, Batismo, Foto) e definir se a inscrição está `Aprovada`, `Em Análise` ou `Pendente`.
* **Gerenciar Turmas:** Cria novas turmas, define capacidade máxima e aloca alunos aprovados.
* **Mural e Cronograma:** Publica avisos importantes e atualiza o calendário da catequese (suporta upload de imagens e PDFs).
* **Configurações:** Pode abrir ou fechar o período de matrículas.

### 2. Professor (Catequista)
**Gestão de sala de aula e comunicação.**
* **Acesso:** Criado pelo Administrador, acessa com email/senha gerados e vinculados à sua turma.
* **Minhas Turmas:** Visualiza a lista de todos os seus alunos alocados.
* **Cronograma:** Acompanha os eventos criados pelo administrador diretamente no seu painel.
* **Comunicação Direta:** Tem acesso a um chat/mensageria para trocar mensagens diretamente com os pais dos inscritos da sua turma.

### 3. Responsável / Usuário (Pais)
**Acompanhamento e matrícula.**
* **Acesso:** O usuário cria sua própria conta na tela de registro inicial (recebe um código de acesso de 6 dígitos).
* **Nova Inscrição:** Pode inscrever seus filhos preenchendo os dados e enviando os documentos obrigatórios em anexo.
* **Verificar Situação:** Acompanha em tempo real o status da matrícula (se foi aprovada, se está em análise ou se tem pendência de documentos).
* **Comunicação:** Usa o chat para falar com o catequista responsável pela turma do seu filho.

---

## 📁 Estrutura do Projeto

- `app.py`: Arquivo principal de execução do servidor Flask.
- `database.py` e `models.py`: Configuração do SQLAlchemy e estrutura do Banco de Dados.
- `routes/`: Contém as rotas e regras de negócio separadas por módulo (`admin`, `user`, `auth`, `chat`).
- `templates/`: Todas as páginas HTML e a interface do usuário.
- `static/`: Arquivos CSS, Javascripts, Imagens e uploads locais.
- `functions/`: Lógicas isoladas (ex: integração com Google Drive).
- `scripts/`: Scripts úteis para manutenção e reset do banco de dados (ex: `reset_db.py`).
- `.env`: Configurações de ambiente e credenciais sensíveis (Protegido).

Desenvolvido para organizar e simplificar a gestão paroquial! 🕊️
