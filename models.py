from database import database
from datetime import datetime
from flask_login import UserMixin

# ==========================================
# MODELO DE USUÁRIO (Autenticação)
# ==========================================
class Usuario(database.Model, UserMixin):
    __tablename__ = 'usuarios' 
    id = database.Column(database.Integer, primary_key=True)
    nivel = database.Column(database.Integer, nullable=False) # 1: Usuário Comum, 2: Admin
    codigo = database.Column(database.String(200), unique=True, nullable=False) # Código de Acesso
    nome = database.Column(database.String(100), nullable=False)
    senha = database.Column(database.String(255), nullable=False)
    email = database.Column(database.String(150), unique=True, nullable=False)

# ==========================================
# MODELO DE RESPONSÁVEL
# ==========================================
class Responsavel(database.Model):
    __tablename__ = 'responsavel'
    id = database.Column(database.Integer, primary_key=True)
    id_usuario = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False)
    nome_responsavel = database.Column(database.String(100), nullable=False)
    cpf_responsavel = database.Column(database.String(20), nullable=False)
    telefone_responsavel = database.Column(database.String(150), nullable=False)
    email_responsavel = database.Column(database.String(150), nullable=False)
    
    usuario_responsavel = database.relationship('Usuario', backref=database.backref('responsavel', lazy=True))

# ==========================================
# MODELO DE ENDEREÇO
# ==========================================
class Endereco(database.Model):
    __tablename__ = 'endereco'
    id = database.Column(database.Integer, primary_key=True)
    id_responsavel = database.Column(database.Integer, database.ForeignKey('responsavel.id'), nullable=False)
    endereco = database.Column(database.String(150), nullable=False)
    bairro = database.Column(database.String(150), nullable=False)
    cidade = database.Column(database.String(150), nullable=False)
    estado = database.Column(database.String(150), nullable=False)
    cep = database.Column(database.String(150), nullable=False)
    
    endereco_responsavel = database.relationship('Responsavel', backref=database.backref('endereco', lazy=True))

# ==========================================
# MODELO DE CATEQUISANDO (Inscrito)
# ==========================================
class Catequisando(database.Model):
    __tablename__ = 'catequisandos'
    id = database.Column(database.Integer, primary_key=True)
    id_usuario = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False)
    nome = database.Column(database.String(100), nullable=False)
    data_cadastro = database.Column(database.Date, nullable=False, default=datetime.utcnow)
    idade = database.Column(database.String(150), nullable=False) # Armazena Data de Nascimento como String
    curso = database.Column(database.String(150), nullable=False) # Eucaristia ou Crisma
    cpf = database.Column(database.String(20))
    rg = database.Column(database.String(20))
    batizado = database.Column(database.String(10)) # Sim / Não
    status = database.Column(database.String(50), default="analise") # Geral do cadastro
    
    usuario_criador = database.relationship('Usuario', backref=database.backref('catequisandos', lazy=True))

# ==========================================
# MODELO DE DOCUMENTO
# ==========================================
class Documento(database.Model):
    __tablename__ = 'documentos'
    id = database.Column(database.Integer, primary_key=True)
    id_catequisando = database.Column(database.Integer, database.ForeignKey('catequisandos.id'), nullable=False)
    nome_documento = database.Column(database.String(200)) # Ex: Certidão de Batismo
    tipo_documento = database.Column(database.String(200)) # Slug: batismo, doc_id, etc.
    caminho_arquivo = database.Column(database.String(200)) # URL do Drive ou path local temporário
    status = database.Column(database.String(50), default="analise") # analise, aprovado, desaprovado, pendencia
    data_entrega = database.Column(database.Date, default=datetime.utcnow)

    catequisando = database.relationship('Catequisando', backref=database.backref('documentos', lazy=True))

# ==========================================
# MODELO DE CONFIGURAÇÃO (Variáveis do Sistema)
# ==========================================
class Configuracao(database.Model):
    __tablename__ = 'configuracoes'
    id = database.Column(database.Integer, primary_key=True)
    chave = database.Column(database.String(50), unique=True, nullable=False) # Ex: vagas_eucaristia
    valor = database.Column(database.String(255), nullable=False)
