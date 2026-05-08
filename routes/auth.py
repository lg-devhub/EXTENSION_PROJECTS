from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required, logout_user, login_user
from database import database
from models import Usuario
from werkzeug.security import check_password_hash, generate_password_hash
from sqlalchemy import or_
import random

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/', methods=['GET', 'POST'])
def home():
    """Página inicial que também funciona como tela de login."""
    erro = None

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

            login_user(user)

            # Redirecionamento baseado no nivel de permissao
            if user.nivel == 2:
                return redirect(url_for('admin.dashboard'))
            elif user.nivel == 3:
                return redirect(url_for('user.dashboard_professor'))

            return redirect(url_for('user.principalPage'))
        else:
            erro = 'E-mail/usuario ou senha incorretos.'

    return render_template('home.html', erro=erro)

@auth_bp.route('/logout')
@login_required
def logout():
    """Encerra a sessão do usuário e retorna para a home."""
    logout_user()
    return redirect(url_for('auth.home'))

@auth_bp.route('/registrar', methods=['GET', 'POST'])
def rota_registrar():
    """Rota para o cadastro inicial de novos usuários (pais/responsáveis)."""
    from models import Configuracao
    config = Configuracao.query.filter_by(chave='acesso_liberado').first()
    if config and config.valor == 'false':
        return render_template('home.html', acesso_bloqueado=True)

    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        confirmar_senha = request.form.get('confirmar_senha')

        if len(senha) < 6:
            return render_template('pages/registro.html', erro='A senha deve ter no mínimo 6 caracteres.')

        if senha != confirmar_senha:
            return render_template('pages/registro.html', erro='As senhas não coincidem.')

        novo_usuario = Usuario(
            nome=nome, 
            email=email, 
            senha=generate_password_hash(senha),
            codigo=str(random.randint(100000, 999999)), # Código único de 6 dígitos
            nivel=1
        )

        try:
            database.session.add(novo_usuario)
            database.session.commit()
            return redirect(url_for('auth.home'))
            
        except Exception as e:
            database.session.rollback()
            return render_template('pages/registro.html', erro='Erro ao processar o cadastro. O e-mail já pode estar em uso.')

    return render_template('pages/registro.html')
