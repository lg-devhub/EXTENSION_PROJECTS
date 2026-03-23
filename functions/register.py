from flask import Flask, render_template, request, redirect
from database import database
from werkzeug.security import generate_password_hash
from datetime import datetime
from models import Usuario
from flask_login import login_user


def registrar():
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        data_nascimento_str = request.form.get('date')
        
        senha_criptografada = generate_password_hash(senha)
        data_objeto = datetime.strptime(data_nascimento_str, '%Y-%m-%d').date()

        novo_usuario = Usuario(
            nome=nome, 
            email=email, 
            senha=senha_criptografada, 
            data_cadastro=data_objeto
        )
        
        login_user(novo_usuario)

        try:
            database.session.add(novo_usuario)
            database.session.commit()
            return redirect('/')
        except Exception as e:
            print(f"Erro ao salvar: {e}")
            return "Erro interno no servidor."

    return render_template('paginas/register.html')