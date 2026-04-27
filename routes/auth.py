from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, logout_user
import functions.login as login_conta
import functions.register as register

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/', methods=['GET', 'POST'])
def home():
    """Página inicial que também funciona como tela de login."""
    return login_conta.logar()

@auth_bp.route('/logout')
@login_required
def logout():
    """Encerra a sessão do usuário e retorna para a home."""
    logout_user()
    return redirect(url_for('auth.home'))

@auth_bp.route('/registrar', methods=['GET', 'POST'])
def rota_registrar():
    """Rota para o cadastro inicial de novos usuários (pais/responsáveis)."""
    return register.registrar()
