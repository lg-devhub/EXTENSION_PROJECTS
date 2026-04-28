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
app.secret_key = os.getenv('SECRET_KEY', 'fallback-dev-key')

uri = os.getenv("DATABASE_URL")
if uri:
    if uri.startswith("postgres://"):
        uri = uri.replace("postgres://", "postgresql://", 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = uri
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/database_igreja'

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

@app.errorhandler(403)
def forbidden(e):
    return render_template('pages/error_403.html'), 403

@app.errorhandler(401)
def unauthorized(e):
    return redirect(url_for('auth.home'))

@app.errorhandler(404)
def page_not_found(e):
    return render_template('pages/error_404.html'), 404


# ==========================================
# INICIALIZAÇÃO E SETUP DO ADMIN
# ==========================================

def setup_admin():  
    """Cria a conta administrativa principal se ela não existir no banco."""
    admin_email = os.getenv('ADMIN_EMAIL', 'admin@gmail.com')
    admin_username = os.getenv('ADMIN_USERNAME', 'admin')
    admin_password = os.getenv('ADMIN_PASSWORD', 'admin')
    
    admin_exists = Usuario.query.filter(
            (Usuario.email == admin_email) | (Usuario.codigo == "1111") | (Usuario.nome == admin_username)
        ).first()
    
    if not admin_exists:
        admin = Usuario(
            nome=admin_username, 
            email=admin_email, 
            senha=generate_password_hash(admin_password), 
            codigo="1111",
            nivel=2
        )
        database.session.add(admin)
        try:
            database.session.commit()
            print("Conta Admin inicializada com sucesso.")
        except Exception as e:
            database.session.rollback()
            print(f"Erro ao criar admin padrão: {e}")

# Inicialização do Banco de Dados (Garante criação de tabelas no Render/Produção)
with app.app_context():
    try:
        database.create_all()
        setup_admin()
    except Exception as e:
        print(f"Erro na inicialização do banco: {e}")

if __name__ == '__main__':
    app.run(debug=True)
