import hmac
import logging
import os
import secrets
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, redirect, request, send_from_directory, session, url_for, render_template
from flask_login import LoginManager, current_user, login_required
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

# Banco de dados e Modelos
from database import database
from models import Catequisando, Documento, Usuario

# Blueprints
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.user import user_bp
from routes.chat import chat_bp

# ==========================================
# CONFIGURAÇÃO DO APLICATIVO FLASK
# ==========================================

app = Flask(__name__)

_is_production = os.getenv('FLASK_ENV') == 'production' or bool(os.getenv('RENDER'))
_secret_key = os.getenv('SECRET_KEY')
if not _secret_key:
    if _is_production:
        raise RuntimeError("SECRET_KEY não configurada no ambiente de produção.")
    _secret_key = secrets.token_hex(32)
    logging.warning("SECRET_KEY não definida no .env; usando chave temporária de desenvolvimento.")

app.secret_key = _secret_key

if _is_production:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
    app.config['PREFERRED_URL_SCHEME'] = 'https'

app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = _is_production
app.config['REMEMBER_COOKIE_HTTPONLY'] = True
app.config['REMEMBER_COOKIE_SAMESITE'] = 'Lax'
app.config['REMEMBER_COOKIE_SECURE'] = _is_production
app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', os.path.join(app.root_path, 'uploads'))
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

uri = os.getenv("DATABASE_URL")
if uri:
    if uri.startswith("postgres://"):
        uri = uri.replace("postgres://", "postgresql://", 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = uri
else:
    if _is_production:
        raise RuntimeError("DATABASE_URL não configurada no ambiente de produção.")
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/database_igreja'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    'pool_recycle': 280,
}

# Inicialização de Extensões
database.init_app(app)

lm = LoginManager(app)
lm.login_view = 'auth.home' # Aponta para a rota de login no blueprint 'auth'

@lm.user_loader
def user_loader(id):
    """Carrega o usuário atual para o Flask-Login a partir do ID na sessão."""
    try:
        return database.session.get(Usuario, int(id))
    except (ValueError, TypeError):
        return None


# ==========================================
# PROTEÇÃO CSRF
# ==========================================

def generate_csrf_token():
    """Gera ou recupera o token CSRF vinculado à sessão do usuário."""
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(32)
    return session['csrf_token']


@app.context_processor
def inject_csrf_token():
    return dict(csrf_token=generate_csrf_token)


@app.before_request
def validate_csrf():
    """Valida token CSRF em requisições que alteram estado."""
    if request.endpoint == 'static' and request.view_args:
        path = request.view_args.get('filename', '').replace('\\', '/')
        if 'uploads' in path.split('/'):
            abort(403)
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        if request.is_json and not isinstance(request.get_json(silent=True), dict):
            return jsonify(success=False, message='Informe um objeto JSON válido.'), 400
        token = session.get('csrf_token')
        submitted = request.form.get('csrf_token') or request.headers.get('X-CSRFToken')
        if not token or not submitted or not hmac.compare_digest(str(token), str(submitted)):
            if request.is_json or '/api/' in request.path or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'error': 'Token CSRF inválido ou ausente.'}), 400
            abort(400)


@app.route('/uploads/<path:filename>')
@app.route('/static/uploads/<path:filename>')
@login_required
def serve_uploads(filename):
    """Serve arquivos da pasta de uploads apenas para usuários autorizados."""
    clean_name = filename.replace('\\', '/').lstrip('/')
    if clean_name.startswith('uploads/'):
        clean_name = clean_name.replace('uploads/', '', 1)

    if not clean_name or '..' in clean_name.split('/'):
        abort(403)

    # Controle de acesso por nível e propriedade do arquivo
    if current_user.nivel != 2:
        if clean_name.startswith('cronogramas/'):
            from models import Cronograma
            item = Cronograma.query.filter_by(caminho_arquivo=f'uploads/{clean_name}').first()
            if not item or item.destinatario not in ('todos', 'usuarios' if current_user.nivel == 1 else 'professores'):
                abort(403)
        else:
            first_seg = clean_name.split('/', 1)[0]
            aluno = None
            if first_seg.isdigit():
                aluno = database.session.get(Catequisando, int(first_seg))
            else:
                doc = Documento.query.filter(
                    Documento.caminho_arquivo.in_([clean_name, f"uploads/{clean_name}"])
                ).first()
                if doc:
                    aluno = database.session.get(Catequisando, doc.id_catequisando)
            if not aluno:
                abort(404)
            if not Documento.query.filter_by(id_catequisando=aluno.id, caminho_arquivo=f'uploads/{clean_name}').first() and not Documento.query.filter_by(id_catequisando=aluno.id, caminho_arquivo=clean_name).first():
                abort(404)
            if current_user.nivel == 1 and aluno.id_usuario != current_user.id:
                abort(403)
            if current_user.nivel == 3 and (not aluno.turma or aluno.turma.id_professor != current_user.id):
                abort(403)

    if current_user.nivel == 2:
        from models import Cronograma
        is_doc = Documento.query.filter(Documento.caminho_arquivo.in_([clean_name, f'uploads/{clean_name}'])).first()
        is_agenda = Cronograma.query.filter_by(caminho_arquivo=f'uploads/{clean_name}').first()
        if not is_doc and not is_agenda:
            abort(404)

    # Lista de locais para procurar o arquivo (Raiz ou dentro de Static)
    locais = [
        app.config['UPLOAD_FOLDER'],
        os.path.join(app.root_path, 'static', 'uploads')
    ]

    for diretorio in locais:
        real_dir = os.path.realpath(diretorio)
        real_target = os.path.realpath(os.path.join(real_dir, clean_name))
        if real_target.startswith(real_dir + os.sep) and os.path.isfile(real_target):
            return send_from_directory(real_dir, clean_name)

    doc = Documento.query.filter(Documento.caminho_arquivo.in_([clean_name, f'uploads/{clean_name}'])).first()
    if doc and doc.link_drive:
        import re
        from io import BytesIO
        from flask import send_file
        from functions.google_drive import get_drive_service
        match = re.search(r'/d/([a-zA-Z0-9_-]+)', doc.link_drive)
        if match:
            try:
                service = get_drive_service()
                if service:
                    data = service.files().get_media(fileId=match.group(1)).execute()
                    return send_file(BytesIO(data), download_name=os.path.basename(clean_name))
            except Exception:
                app.logger.exception('Falha na recuperação do documento remoto')
    abort(404)

# ==========================================
# SEGURANÇA E CACHE CONTROL (PREVINE BOTÃO VOLTAR PÓS LOGOUT)
# ==========================================

@app.after_request
def add_security_headers(response):
    """Adiciona cabeçalhos de segurança HTTP e previne cache de páginas autenticadas."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.endpoint != 'static' or '/uploads/' in request.path:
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


def error_response(code, message):
    if request.is_json or '/api/' in request.path or request.method != 'GET' and request.headers.get('X-CSRFToken'):
        return jsonify(success=False, message=message, error=message), code
    return render_template('pages/error.html', code=code, message=message), code

@app.errorhandler(400)
def bad_request(e):
    database.session.rollback()
    return error_response(400, 'Dados inválidos. Verifique os campos ou atualize a página.')

@app.errorhandler(403)
def forbidden(e):
    return error_response(403, 'Você não tem permissão para acessar esta página.')

@app.errorhandler(404)
def not_found(e):
    return error_response(404, 'Página ou registro não encontrado.')

@app.errorhandler(413)
def too_large(e):
    return error_response(413, 'O envio excede o limite de 16 MB.')

@app.errorhandler(500)
def internal_error(e):
    database.session.rollback()
    return error_response(500, 'Não foi possível concluir a operação. Tente novamente.')


# ==========================================
# INICIALIZAÇÃO E SETUP DO ADMIN
# ==========================================

def setup_admin():
    """Cria a conta administrativa inicial se ADMIN_EMAIL e ADMIN_PASSWORD estiverem no ambiente."""
    admin_email = os.getenv('ADMIN_EMAIL')
    admin_username = os.getenv('ADMIN_USERNAME', 'Administrador')
    admin_password = os.getenv('ADMIN_PASSWORD')
    force_reset = os.getenv('ADMIN_FORCE_RESET', 'false').lower() in ('1', 'true', 'yes')

    if not admin_email or not admin_password:
        logging.info("ADMIN_EMAIL ou ADMIN_PASSWORD não configurados; setup automático do admin ignorado.")
        return

    # Busca por e-mail OU pelo código fixo "1111" para evitar duplicidade
    admin = Usuario.query.filter((Usuario.email == admin_email) | (Usuario.codigo == "1111")).first()

    if not admin:
        admin = Usuario(
            nome=admin_username,
            email=admin_email,
            senha=generate_password_hash(admin_password),
            codigo="1111",
            nivel=2
        )
        database.session.add(admin)
        print(f">>> SETUP: Criando nova conta admin mestre: {admin_email}")
    elif force_reset:
        admin.nome = admin_username
        admin.email = admin_email
        admin.codigo = "1111"
        admin.nivel = 2
        admin.senha = generate_password_hash(admin_password)
        print(f">>> SETUP: Credenciais do admin {admin_email} sincronizadas via ADMIN_FORCE_RESET.")
    else:
        return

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
        
        if 'id_responsavel' not in [c['name'] for c in inspector.get_columns('catequisandos')]:
            database.session.execute(text('ALTER TABLE catequisandos ADD COLUMN id_responsavel INTEGER REFERENCES responsavel(id)'))
        database.session.commit()
    except Exception as e:
        database.session.rollback()
        raise RuntimeError('Falha na atualização do esquema') from e

# Inicialização do Banco de Dados (Garante criação de tabelas no Render/Produção)
with app.app_context():
    try:
        database.create_all()
        check_db_updates()
        setup_admin()
    except Exception as e:
        logging.exception("Erro na inicialização do banco")
        raise

if __name__ == '__main__':
    debug_mode = os.getenv('FLASK_DEBUG', 'false').lower() in ('1', 'true', 'yes')
    app.run(debug=debug_mode)
