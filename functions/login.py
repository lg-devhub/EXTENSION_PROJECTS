from flask import render_template, request, redirect, url_for
from database import database
from models import Usuario
from werkzeug.security import check_password_hash
from flask_login import login_user

def logar():
    """
    Gerencia o login unificado de usuários e administradores.
    Níveis de acesso: 1 (Comum), 2 (Admin).
    """
    if request.method == 'POST':
        identificador = request.form.get('email')
        senha_plana = request.form.get('senha')

        # Busca por email ou por nome de usuário (identificador flexível)
        user = database.session.query(Usuario).filter_by(email=identificador).first()
        if not user:
            user = database.session.query(Usuario).filter_by(nome=identificador).first()

        # Validação de senha com hash seguro
        if user and check_password_hash(user.senha, senha_plana):
            login_user(user)
            
            # Redirecionamento baseado no nível de permissão
            if user.nivel == 2:
                return redirect(url_for('test_admin'))
            elif user.nivel == 3:
                return redirect(url_for('dashboard_professor'))
            elif user.nivel == 4:
                return redirect(url_for('dashboard_auxiliador'))
            
            return redirect(url_for('principalPage'))
        else:
            return "E-mail ou senha incorretos"
            
    return render_template('home.html')