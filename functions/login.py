from flask import render_template, request, redirect, url_for
from database import database
from models import Usuario
from werkzeug.security import check_password_hash
from flask_login import login_user
from sqlalchemy import or_

def logar():
    """
    Gerencia o login unificado de usuários e administradores.
    Aceita e-mail ou nome de usuário como identificador.
    Niveis de acesso: 1 (Comum), 2 (Admin), 3 (Professor).
    """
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