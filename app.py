import os
from dotenv import load_dotenv
from flask import Flask, render_template, redirect, url_for
from flask_login import LoginManager
from werkzeug.security import generate_password_hash

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

# Banco de dados e Modelos
from database import database
from models import Usuario

# Blueprints
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.user import user_bp
from routes.chat import chat_bp

# ==========================================
# CONFIGURAÇÃO DO APLICATIVO FLASK
# ==========================================

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'catequese-secret-key-super-safe-123')

uri = os.getenv("DATABASE_URL")
if uri:
    if uri.startswith("postgres://"):
        uri = uri.replace("postgres://", "postgresql://", 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = uri
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv("DATABASE_URL", 'mysql+pymysql://root:@localhost/database_igreja')

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicialização de Extensões
database.init_app(app)

lm = LoginManager(app)
lm.login_view = 'auth.home' # Aponta para a rota de login no blueprint 'auth'

@lm.user_loader
def user_loader(id):
    """Carrega o usuário atual para o Flask-Login a partir do ID na sessão."""
    try:
        return database.session.get(Usuario, int(id))
    except:
        return None

from flask import Flask, render_template, redirect, url_for, send_from_directory
@app.route('/uploads/<path:filename>')
@app.route('/static/uploads/<path:filename>')
def serve_uploads(filename):
    """Serve arquivos da pasta de uploads, procurando em múltiplos locais possíveis."""
    if filename.startswith('uploads/'):
        filename = filename.replace('uploads/', '', 1)
        
    # Lista de locais para procurar o arquivo (Raiz ou dentro de Static)
    locais = [
        os.path.join(app.root_path, 'uploads'),
        os.path.join(app.root_path, 'static', 'uploads')
    ]
    
    for diretorio in locais:
        if os.path.exists(os.path.join(diretorio, filename)):
            return send_from_directory(diretorio, filename)
            
    return "Arquivo não encontrado.", 404

# ==========================================
# SEGURANÇA E CACHE CONTROL (PREVINE BOTÃO VOLTAR PÓS LOGOUT)
# ==========================================

@app.after_request
def add_security_headers(response):
    """
    Previne que as páginas do dashboard sejam armazenadas em cache no navegador.
    Garante que se o usuário deslogar e clicar em 'Voltar', o navegador seja 
    forçado a requisitar a página do servidor de novo, que por sua vez redirecionará
    para a tela de login devido à ausência de sessão ativa.
    """
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# ==========================================
# REGISTRO DE BLUEPRINTS (MÓDULOS)
# ==========================================

# Cada blueprint contém uma parte lógica do sistema
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(user_bp)
app.register_blueprint(chat_bp)

# ==========================================
# TRATAMENTO DE ERROS GLOBAIS
# ==========================================

@app.errorhandler(401)
def unauthorized(e):
    return redirect(url_for('auth.home'))


# ==========================================
# INICIALIZAÇÃO E SETUP DO ADMIN
# ==========================================

def setup_admin():  
    """Cria ou força a atualização da conta administrativa principal baseada nas variáveis de ambiente."""
    admin_email = os.getenv('ADMIN_EMAIL', 'sistemacatequese@gmail.com')
    admin_username = os.getenv('ADMIN_USERNAME', 'Elen')
    admin_password = os.getenv('ADMIN_PASSWORD', 'Catequese963!')
    
    # Busca por e-mail OU pelo código fixo "1111" para evitar duplicidade ou bloqueios
    admin = Usuario.query.filter((Usuario.email == admin_email) | (Usuario.codigo == "1111")).first()
    
    if not admin:
        # Se não existe em nenhum lugar, cria do zero
        admin = Usuario(
            nome=admin_username, 
            email=admin_email, 
            senha=generate_password_hash(admin_password), 
            codigo="1111",
            nivel=2
        )
        database.session.add(admin)
        print(f">>> SETUP: Criando nova conta admin mestre: {admin_email}")
    else:
        # Se encontrou (pelo e-mail ou código), reseta TUDO para os valores do ambiente
        admin.nome = admin_username
        admin.email = admin_email
        admin.codigo = "1111"
        admin.nivel = 2
        admin.senha = generate_password_hash(admin_password)
        print(f">>> SETUP: Credenciais do admin {admin_email} sincronizadas/resetadas.")
    
    try:
        database.session.commit()
    except Exception as e:
        database.session.rollback()
        print(f">>> SETUP ERRO: Falha ao configurar admin: {e}")

def check_db_updates():
    """Adiciona colunas faltantes ao banco de dados sem precisar resetar tudo."""
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(database.engine)
        cols = [c['name'] for c in inspector.get_columns('usuarios')]
        
        # Google ID para Login
        if 'google_id' not in cols:
            database.session.execute(text("ALTER TABLE usuarios ADD COLUMN google_id VARCHAR(200) UNIQUE"))
            print(">>> MIGRAÇÃO: Coluna google_id adicionada.")
        
        # Foto de Perfil
        if 'foto_perfil' not in cols:
            database.session.execute(text("ALTER TABLE usuarios ADD COLUMN foto_perfil TEXT"))
            print(">>> MIGRAÇÃO: Coluna foto_perfil adicionada.")
        
        database.session.commit()
    except Exception as e:
        print(f">>> ERRO NA MIGRAÇÃO: {e}")

# Inicialização do Banco de Dados (Garante criação de tabelas no Render/Produção)
with app.app_context():
    try:
        database.create_all()
        check_db_updates()
        setup_admin()
    except Exception as e:
        print(f"Erro na inicialização do banco: {e}")

if __name__ == '__main__':
    app.run(debug=True)
