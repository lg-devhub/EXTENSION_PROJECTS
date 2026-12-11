# Portal da Catequese | Paróquia Sagrada Família

Sistema web de inscrições e gestão paroquial. Stack mantida: Python, Flask, Flask-Login, Flask-SQLAlchemy, Jinja2, HTML/CSS/JavaScript, MySQL (local original), PostgreSQL (produção) e SQLite (desenvolvimento/testes).

## Perfis e fluxos

- **Responsável (1):** cria conta, inscreve um aluno em Eucaristia ou Crisma, anexa documentos, acompanha parecer, corrige ficha e conversa com catequista após aprovação e alocação.
- **Secretaria/administrador (2):** analisa inscrições e documentos, aprova/solicita pendências, exclui inscrição, cria/edita/exclui turmas, distribui aprovados, cadastra catequistas, define limites e acesso, publica mural e agenda, encerra o ano.
- **Catequista (3):** consulta suas turmas e fichas, mural e chat com responsáveis. Não vê turmas de outros catequistas.
- Não existe módulo de frequência ou registro separado de sacramentos; o sistema mantém dados e documentos de batismo/Primeira Eucaristia na ficha.

## Executar localmente (Windows / PowerShell)

Recomendado Python 3.11 ou 3.12. O ambiente atual executou os testes com Python 3.10, que gera aviso de suporte do Google API Core.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///catequese.db"
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
$env:ADMIN_EMAIL = "admin@example.test"
$env:ADMIN_USERNAME = "Secretaria"
$env:ADMIN_PASSWORD = "substitua-por-uma-senha-local-forte"
python app.py
```

Abra http://127.0.0.1:5000. Crie uma conta de responsável pela tela inicial e entre como administrador com as credenciais acima. **Não use as credenciais de exemplo em produção.** SQLite cria o banco em `instance/`. Sem DATABASE_URL o projeto mantém o fallback MySQL original (database_igreja). Não execute scripts de reset para atualizar uma instalação existente.

### Configuração (.env, não versionar)

| Variável | Uso |
|---|---|
| DATABASE_URL | URL SQLAlchemy; MySQL: mysql+pymysql://... ; PostgreSQL: postgresql://... |
| SECRET_KEY | Chave longa, aleatória e estável; obrigatória em produção |
| ADMIN_EMAIL, ADMIN_USERNAME, ADMIN_PASSWORD | Bootstrap de administrador, caso não exista |
| ADMIN_FORCE_RESET | Somente true para sincronizar credenciais do admin deliberadamente |
| UPLOAD_FOLDER | Caminho absoluto persistente para anexos; padrão uploads/ |
| GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET | OAuth Google (opcional); callback /login/google/callback |
| GOOGLE_REFRESH_TOKEN, PASTA_EUCARISTIA_ID, PASTA_CRISMA_ID | Drive, opcional; configurar IDs privados corretos |
| FLASK_ENV | production exige DATABASE_URL e SECRET_KEY; cookies seguros |
| FLASK_DEBUG | true somente em ambiente local |
| ENABLE_WEB_RESET | Não habilitar em produção; reset destrutivo desativado por padrão |

Em Linux/produção, utilize um servidor WSGI, por exemplo `gunicorn app:app`, atrás de proxy HTTPS configurado corretamente. Garanta armazenamento persistente, backup do banco e anexos, permissões privadas no Drive e controle de acesso ao ambiente.

## Testes

```powershell
python -m unittest discover -s tests -v
```

Foram executados 18 testes de integração com sucesso. A suíte força SQLite em memória e desativa credenciais Google/admin; usa diretório temporário próprio. Não executa contra a base configurada do ambiente. Os testes abrangem login/CSRF/roles, registro, inscrição Eucaristia/Crisma, vínculo do responsável, edição/exclusão, validação, acesso a documentos, parecer, alocação e capacidade, CRUD de turmas, catequistas, mural, limites e fechamento incompleto. Não habilite a suíte dentro do processo da aplicação de produção.

## Atualização de banco

A migração automática não destrutiva em app.py acrescenta `catequisandos.id_responsavel` (nullable) quando ausente. Novas fichas registram o responsável específico; dados antigos sem vínculo usam o primeiro responsável da conta como fallback. **Antes de implantar, faça backup e confira manualmente registros legados com vários responsáveis.** Não há como inferir com segurança qual pertence a cada aluno antigo. Execute a atualização uma única vez com a aplicação parada, verifique o esquema e só então inicie os workers.

## Arquivos e segurança

- Anexos novos são armazenados fora de static e servidos por rota autenticada; arquivos legados em static/uploads continuam compatíveis. Upload total limitado a 16 MB e restrito a PDF/JPG/PNG com verificação de cabeçalho.
- O upload novo no Drive não concede acesso público. A rota autenticada pode recuperar anexos novos do Drive se o arquivo local não existir. Links antigos que já eram públicos precisam de auditoria e revogação manual de compartilhamento; não foram alterados remotamente.
- Sempre valide os fluxos Google e MySQL/PostgreSQL no ambiente de homologação. ViaCEP e Overpass são serviços externos; o CEP pode ser preenchido manualmente.
- A exclusão de inscrição remove os registros associados e os anexos locais registrados (quando não compartilhados); a política de retenção de arquivos e cópias de backup/Drive deve ser definida pela paróquia. Não há exclusão automática no Drive.
- Fechamento anual: exige confirmação, todas as inscrições aprovadas e todas as planilhas consolidadas arquivadas com sucesso. Exclui dados letivos e contas de responsáveis; faça backup integral antes de confirmar. Não há módulo independente de relatórios (a ficha tem impressão, o fechamento exporta CSV).

## Estrutura

`app.py` inicialização, segurança e erros; `database.py` extensão ORM; `models.py` entidades; `routes/` blueprints e validações; `functions/` cadastros, Drive e fechamento; `templates/` telas; `static/` identidade visual, scripts, imagens e termos; `tests/` testes de integração; `scripts/` manutenção legada. Não execute scripts destrutivos sem backup e aprovação.

Revisão técnica: veja [REVISAO_TECNICA.md](REVISAO_TECNICA.md).
