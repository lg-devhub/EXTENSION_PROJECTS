from flask import render_template, request, redirect, url_for
from database import database
from werkzeug.security import generate_password_hash
from datetime import datetime
from models import Usuario
from flask_login import login_user
import random

def registrar():
    if request.method == 'POST':
        codigo = random.randint(100000, 999999)
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        data_nascimento_str = request.form.get('date')

        senha_criptografada = generate_password_hash(senha)
        
        try:
            data_objeto = datetime.strptime(data_nascimento_str, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            data_objeto = datetime.now().date()

        novo_usuario = Usuario(
            nome=nome, 
            email=email, 
            senha=senha_criptografada, 
            codigo=codigo,
            data_cadastro=data_objeto
        )

        try:
            database.session.add(novo_usuario)
            database.session.commit()
            
            login_user(novo_usuario)
            
            return redirect(url_for('home')) 
            
        except Exception as e:
            database.session.rollback()
            print(f"Erro ao salvar: {e}")
            return "Erro ao processar o cadastro. O e-mail já pode estar em uso."

    return render_template('pages/register.html')