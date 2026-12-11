from flask import Blueprint, render_template, request, redirect, url_for, session, current_app, abort
from flask_login import login_required, logout_user, login_user
from database import database
from models import Usuario
from werkzeug.security import check_password_hash, generate_password_hash
from sqlalchemy import or_
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import secrets
import os
from google_auth_oauthlib.flow import Flow
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

# Configuração do Google OAuth2
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
# Permite HTTP apenas em modo de desenvolvimento local
if os.getenv('FLASK_DEBUG', 'false').lower() in ('1', 'true', 'yes'):
    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

auth_bp = Blueprint('auth', __name__)


def gerar_token_convite_professor():
    """Gera token assinado para convite de cadastro de professor via Google."""
    s = URLSafeTimedSerializer(current_app.secret_key, salt='professor-invite')
    return s.dumps({'role': 'professor'})


def validar_token_convite_professor(token, max_age=604800):
    """Valida o token de convite de professor (padrão: 7 dias)."""
    if not token:
        return False
    s = URLSafeTimedSerializer(current_app.secret_key, salt='professor-invite')
    try:
        data = s.loads(token, max_age=max_age)
        return data.get('role') == 'professor'
    except (BadSignature, SignatureExpired):
        return False

@auth_bp.route('/', methods=['GET', 'POST'])
def home():
    """Página inicial que também funciona como tela de login."""
    erro = request.args.get('erro') # Captura erro via redirecionamento (ex: Google)

    if request.method == 'POST':
        identificador = request.form.get('email', '').strip()
        senha_plana = request.form.get('senha', '')

        if not identificador or not senha_plana:
            erro = 'Preencha todos os campos.'
            return render_template('home.html', erro=erro)

        # Busca por e-mail OU por nome de usuario em uma unica query
        user = database.session.query(Usuario).filter(
            or_(Usuario.email == identificador, Usuario.nome == identificador)
        ).first()

        # Validacao de senha com hash seguro
        if user and check_password_hash(user.senha, senha_plana):
            # Se for usuario comum (nivel 1), verifica se o acesso esta liberado
            if user.nivel == 1:
                from models import Configuracao
                config = Configuracao.query.filter_by(chave='acesso_liberado').first()
                if config and config.valor == 'false':
                    return render_template('home.html', acesso_bloqueado=True)

            session.clear()
            login_user(user, remember=bool(request.form.get("lembrar")))

            # Redirecionamento baseado no nivel de permissao
            if user.nivel == 2:
                return redirect(url_for('admin.dashboard'))
            elif user.nivel == 3:
                return redirect(url_for('user.dashboard_professor'))

            return redirect(url_for('user.principalPage'))
        else:
            erro = 'E-mail/usuario ou senha incorretos.'

    return render_template('home.html', erro=erro)

@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Encerra a sessão do usuário e retorna para a home."""
    logout_user()
    session.clear()
    session["_remember"] = "clear"
    return redirect(url_for('auth.home'))

@auth_bp.route('/registrar', methods=['GET', 'POST'])
def rota_registrar():
    """Rota para o cadastro inicial de novos usuários (pais/responsáveis)."""
    from models import Configuracao
    config = Configuracao.query.filter_by(chave='acesso_liberado').first()
    if config and config.valor == 'false':
        return render_template('home.html', acesso_bloqueado=True)

    if request.method == 'POST':
        nome = (request.form.get('nome') or '').strip()
        email = (request.form.get('email') or '').strip().lower()
        senha = request.form.get('senha') or ''
        confirmar_senha = request.form.get('confirmar_senha') or ''

        if not nome or len(nome) > 100 or not email or '@' not in email or len(email) > 150:
            return render_template('pages/registro.html', erro='Preencha nome e um e-mail válido.')

        if len(senha) < 6:
            return render_template('pages/registro.html', erro='A senha deve ter no mínimo 6 caracteres.')

        if senha != confirmar_senha:
            return render_template('pages/registro.html', erro='As senhas não coincidem.')

        novo_usuario = Usuario(
            nome=nome,
            email=email,
            senha=generate_password_hash(senha),
            codigo=str(100000 + secrets.randbelow(900000)),
            nivel=1
        )

        try:
            database.session.add(novo_usuario)
            database.session.commit()
            return redirect(url_for('auth.home'))
            
        except Exception:
            database.session.rollback()
            return render_template('pages/registro.html', erro='Erro ao processar o cadastro. O e-mail já pode estar em uso.')

    return render_template('pages/registro.html')

@auth_bp.route('/login/google/professor')
def google_login_professor():
    """Inicia o fluxo de login com o Google sinalizando que é um novo professor mediante token assinado."""
    token = request.args.get('token', '')
    if not validar_token_convite_professor(token):
        abort(403)
    session['register_as_professor'] = True
    return redirect(url_for('auth.google_login'))

@auth_bp.route('/login/google')
def google_login():
    """Inicia o fluxo de login com o Google."""
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return redirect(url_for("auth.home", erro="Login Google indisponível. Entre com e-mail e senha."))

    flow = Flow.from_client_config(
        client_config={
            "web": {
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=['https://www.googleapis.com/auth/userinfo.profile', 'https://www.googleapis.com/auth/userinfo.email', 'openid'],
        redirect_uri=url_for('auth.google_callback', _external=True)
    )
    authorization_url, state = flow.authorization_url()
    
    # Salva o estado e o verifier na sessão para validar no callback (PKCE)
    session['google_auth_state'] = state
    session['google_auth_verifier'] = flow.code_verifier
    
    return redirect(authorization_url)

@auth_bp.route('/login/google/callback')
def google_callback():
    """Processa o retorno do Google e realiza o login."""
    state = session.pop('google_auth_state', None)
    verifier = session.pop('google_auth_verifier', None)

    if not state or not verifier or request.args.get('state') != state:
        session.pop('register_as_professor', None)
        return redirect(url_for('auth.home', erro="Sessão de autenticação inválida ou expirada."))

    flow = Flow.from_client_config(
        client_config={
            "web": {
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=['https://www.googleapis.com/auth/userinfo.profile', 'https://www.googleapis.com/auth/userinfo.email', 'openid'],
        redirect_uri=url_for('auth.google_callback', _external=True),
        state=state
    )
    flow.code_verifier = verifier
    
    try:
        flow.fetch_token(authorization_response=request.url)
        
        # Verifica assinatura e validade do ID token com tolerância de relógio de 60s
        id_info = id_token.verify_oauth2_token(
            flow.credentials.id_token,
            google_requests.Request(),
            GOOGLE_CLIENT_ID,
            clock_skew_in_seconds=60
        )
        
        google_id = id_info.get('sub')
        email = (id_info.get('email') or '').strip().lower()
        if not google_id or not email or not id_info.get('email_verified'):
            raise ValueError('Identidade Google não verificada')
        nome = id_info.get('name') or 'Usuário Google'
        foto = id_info.get('picture')
        
        # Verifica se veio do convite assinado de professor
        is_prof_invite = session.pop('register_as_professor', False)
        
        # Verifica se o usuário já existe na base de dados (por Google ID ou por E-mail)
        user = Usuario.query.filter((Usuario.google_id == google_id) | (Usuario.email == email)).first()
        
        from models import Configuracao
        config = Configuracao.query.filter_by(chave='acesso_liberado').first()
        if not is_prof_invite and (not user or user.nivel == 1) and config and config.valor == 'false':
            return redirect(url_for('auth.home', erro='Acesso temporariamente fechado.'))
        if user and user.google_id and user.google_id != google_id:
            raise ValueError('Conta Google divergente')
        if not user:
            nivel_final = 3 if is_prof_invite else 1
            user = Usuario(
                nome=nome,
                email=email,
                google_id=google_id,
                foto_perfil=foto,
                senha=generate_password_hash(os.urandom(24).hex()),
                codigo=str(100000 + secrets.randbelow(900000)),
                nivel=nivel_final
            )
            database.session.add(user)
        else:
            # Nunca rebaixa um administrador (nivel 2)
            if is_prof_invite and user.nivel != 2:
                user.nivel = 3
            
            user.google_id = google_id
            user.foto_perfil = foto
            if not user.nome:
                user.nome = nome
        
        database.session.commit()
        login_user(user)
        
        if user.nivel == 2:
            return redirect(url_for('admin.dashboard'))
        elif user.nivel == 3:
            return redirect(url_for('user.dashboard_professor'))
        return redirect(url_for('user.principalPage'))

    except Exception:
        database.session.rollback()
        current_app.logger.exception("Erro no callback OAuth do Google")
        return redirect(url_for('auth.home', erro="Falha na autenticação com o Google. Tente novamente."))
