from database import database
from datetime import date, datetime
from flask_login import UserMixin

class Usuario(database.Model, UserMixin):
    __tablename = 'usuarios'

    id = database.Column(database.Integer, primary_key=True)
    codigo = database.Column(database.String(200), unique = True, nullable = False)
    nome = database.Column(database.String(100), nullable=False)
    senha = database.Column(database.String(255), nullable=False)
    email = database.Column(database.String(150), unique = True, nullable=False)
    data_cadastro = database.Column(database.Date, nullable=False)
    idade = database.Column(database.String(150), nullable=False)
    curso = database.Column(database.String(150), nullable=False)