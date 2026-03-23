from flask import Flask, render_template, request, redirect, url_for
from database import database
from models import Usuario
from werkzeug.security import check_password_hash
from flask_login import login_user,current_user

def logar():
    if request.method == 'POST':
        email = request.form.get('email')
        senha_plana = request.form.get('senha')

        user = database.session.query(Usuario).filter_by(email=email).first()

        if user and check_password_hash(user.senha, senha_plana):
            login_user(user)
            print(current_user.nome)
            print(current_user.email)
            print(current_user.data_cadastro)
            return redirect(url_for('teste'))
        else:
            return "E-mail ou senha incorretos"
            
    return render_template('home.html')