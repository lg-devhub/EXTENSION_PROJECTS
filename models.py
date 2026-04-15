from database import database
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash

class Usuario(database.Model, UserMixin):
    __tablename__ = 'usuarios' 
    id = database.Column(database.Integer, primary_key=True)
    nivel = database.Column(database.Integer, unique=False, nullable=False)
    codigo = database.Column(database.String(200), unique=True, nullable=False)
    nome = database.Column(database.String(100), nullable=False)
    senha = database.Column(database.String(255), nullable=False)
    email = database.Column(database.String(150), unique=True, nullable=False)

class Responsavel(database.Model):
    __tablename__ = 'responsavel'
    id = database.Column(database.Integer, primary_key=True)
    id_usuario = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False)
    nome_responsavel = database.Column(database.String(100), nullable=False)
    cpf_responsavel = database.Column(database.String(20), nullable=False)
    telefone_responsavel = database.Column(database.String(150), nullable=False)
    email_responsavel = database.Column(database.String(150), nullable=False)
    
    usuario_responsavel = database.relationship('Usuario', backref=database.backref('responsavel', lazy=True))

class Endereco(database.Model):
    __tablename__ = 'endereco'
    id = database.Column(database.Integer, primary_key=True)
    id_responsavel = database.Column(database.Integer, database.ForeignKey('responsavel.id'), nullable=False)
    endereco = database.Column(database.String(150), nullable=False)
    bairro = database.Column(database.String(150), nullable=False) # MUDADO DE Date PARA String
    cidade = database.Column(database.String(150), nullable=False)
    estado = database.Column(database.String(150), nullable=False)
    cep = database.Column(database.String(150), nullable=False)
    
    endereco_responsavel = database.relationship('Responsavel', backref=database.backref('endereco', lazy=True))

class Catequisando(database.Model):
    __tablename__ = 'catequisandos'
    id = database.Column(database.Integer, primary_key=True)
    id_usuario = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False)
    nome = database.Column(database.String(100), nullable=False)
    data_cadastro = database.Column(database.Date, nullable=False, default=datetime.utcnow)
    idade = database.Column(database.String(150), nullable=False)
    curso = database.Column(database.String(150), nullable=False)
    cpf = database.Column(database.String(20))
    rg = database.Column(database.String(20))
    batizado = database.Column(database.String(10))
    
    usuario_criador = database.relationship('Usuario', backref=database.backref('catequisandos', lazy=True))

class Documento(database.Model):
    __tablename__ = 'documentos'
    id = database.Column(database.Integer, primary_key=True)
    id_catequisando = database.Column(database.Integer, database.ForeignKey('catequisandos.id'), nullable=False)
    nome_documento = database.Column(database.String(200),) 
    tipo_documento = database.Column(database.String(200),)
    caminho_arquivo = database.Column(database.String(200),)
    data_entrega = database.Column(database.Date, default=datetime.utcnow)

    catequisando = database.relationship('Catequisando', backref=database.backref('documentos', lazy=True))
