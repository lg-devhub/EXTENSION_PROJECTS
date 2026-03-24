from database import database
from datetime import datetime
from flask_login import UserMixin

class Usuario(database.Model, UserMixin):
    __tablename__ = 'usuarios' 
    id = database.Column(database.Integer, primary_key=True)
    codigo = database.Column(database.String(200), unique=True, nullable=False)
    nome = database.Column(database.String(100), nullable=False)
    senha = database.Column(database.String(255), nullable=False)
    email = database.Column(database.String(150), unique=True, nullable=False)

class Catequisando(database.Model):
    __tablename__ = 'catequisandos'
    id = database.Column(database.Integer, primary_key=True)
    id_usuario = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False)
    nome = database.Column(database.String(100), nullable=False)
    data_cadastro = database.Column(database.Date, nullable=False, default=datetime.utcnow)
    idade = database.Column(database.String(150), nullable=False)
    curso = database.Column(database.String(150), nullable=False)
    
    usuario_criador = database.relationship('Usuario', backref=database.backref('catequisandos', lazy=True))

class Documento(database.Model):
    __tablename__ = 'documentos'
    id = database.Column(database.Integer, primary_key=True)
    id_catequisando = database.Column(database.Integer, database.ForeignKey('catequisandos.id'), nullable=False)
    
    nome_documento = database.Column(database.String(200), nullable=False) 
    tipo_documento = database.Column(database.String(200), nullable=False)
    caminho_arquivo = database.Column(database.String(200), nullable=False)
    data_entrega = database.Column(database.Date, nullable=False, default=datetime.utcnow)

    catequisando = database.relationship('Catequisando', backref=database.backref('documentos', lazy=True))