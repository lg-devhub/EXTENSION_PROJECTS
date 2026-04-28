from flask import render_template, request, redirect, url_for
from database import database
from werkzeug.security import generate_password_hash
from models import Usuario

import random

def registrar():
    """
    Gerencia o registro de novos usuários comuns (nível 1).
    Gera automaticamente um código único de 6 dígitos para o usuário.
    """
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        confirmar_senha = request.form.get('confirmar_senha')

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