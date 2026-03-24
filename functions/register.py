from flask import render_template, request, redirect, url_for
from database import database
from werkzeug.security import generate_password_hash
from datetime import datetime,date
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

        hoje = date.today()

        idade_num = hoje.year - data_objeto.year - ((hoje.month, hoje.day) < (data_objeto.month, data_objeto.day))
        
        if idade_num >= 18:
            curso = "Crisma_Maiores_de_idade"
        elif 12 <= idade_num < 18:
            curso = "Crisma"
        elif 7 <= idade_num < 12:
            curso = "Eucaristia"
        else:
            curso = "Batismo ou Pré-Catequese"

        novo_usuario = Usuario(
            nome=nome, 
            email=email, 
            senha=senha_criptografada, 
            codigo=codigo,
            data_cadastro=data_objeto,
            idade = idade_num,
            curso = curso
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