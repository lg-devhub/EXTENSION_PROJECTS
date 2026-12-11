from database import database
from datetime import datetime, timezone
from flask_login import UserMixin


def _utcnow_naive():
    """Retorna datetime UTC naive compatível com colunas DateTime existentes."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

# ==========================================
# MODELO DE USUÁRIO (Autenticação)
# ==========================================
class Usuario(database.Model, UserMixin):
    """
    Representa qualquer pessoa com acesso ao sistema.
    Níveis: 1 (Responsável), 2 (Administrador), 3 (Professor).
    """
    __tablename__ = 'usuarios' 
    id = database.Column(database.Integer, primary_key=True)
    nivel = database.Column(database.Integer, nullable=False) 
    codigo = database.Column(database.String(200), unique=True, nullable=False) 
    nome = database.Column(database.String(100), nullable=False)
    senha = database.Column(database.String(255), nullable=False)
    email = database.Column(database.String(150), unique=True, nullable=False)
    google_id = database.Column(database.String(200), unique=True, nullable=True)
    foto_perfil = database.Column(database.Text, nullable=True)

# ==========================================
# MODELO DE RESPONSÁVEL
# ==========================================
class Responsavel(database.Model):
    """Dados detalhados do pai/mãe/tutor legal do aluno."""
    __tablename__ = 'responsavel'
    id = database.Column(database.Integer, primary_key=True)
    id_usuario = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False, index=True)
    nome_responsavel = database.Column(database.String(100), nullable=False)
    cpf_responsavel = database.Column(database.String(20), nullable=False)
    telefone_responsavel = database.Column(database.String(150), nullable=False)
    email_responsavel = database.Column(database.String(150), nullable=False)
    
    usuario_responsavel = database.relationship(
        'Usuario',
        backref=database.backref('responsavel', lazy=True, cascade='all, delete-orphan')
    )

# ==========================================
# MODELO DE ENDEREÇO
# ==========================================
class Endereco(database.Model):
    """Endereço vinculado a um responsável."""
    __tablename__ = 'endereco'
    id = database.Column(database.Integer, primary_key=True)
    id_responsavel = database.Column(database.Integer, database.ForeignKey('responsavel.id'), nullable=False, index=True)
    endereco = database.Column(database.String(150), nullable=False)
    bairro = database.Column(database.String(150), nullable=False)
    cidade = database.Column(database.String(150), nullable=False)
    estado = database.Column(database.String(150), nullable=False)
    cep = database.Column(database.String(150), nullable=False)
    
    endereco_responsavel = database.relationship(
        'Responsavel',
        backref=database.backref('endereco', lazy=True, cascade='all, delete-orphan')
    )

# ==========================================
# MODELO DE CATEQUISANDO (Inscrito)
# ==========================================
class Catequisando(database.Model):
    """
    Representa a criança ou jovem inscrito na catequese.
    Um usuário pode ter vários inscritos vinculados.
    """
    __tablename__ = 'catequisandos'
    id = database.Column(database.Integer, primary_key=True)
    id_usuario = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False, index=True)
    id_responsavel = database.Column(database.Integer, database.ForeignKey("responsavel.id"), nullable=True, index=True)
    responsavel_inscricao = database.relationship("Responsavel")
    nome = database.Column(database.String(100), nullable=False)
    data_cadastro = database.Column(database.Date, nullable=False, default=_utcnow_naive)
    idade = database.Column(database.String(150), nullable=False) # Data de nascimento formatada
    curso = database.Column(database.String(150), nullable=False, index=True) # 'Eucaristia' ou 'Crisma'
    cpf = database.Column(database.String(20))
    rg = database.Column(database.String(20))
    batizado = database.Column(database.String(10)) 
    status = database.Column(database.String(50), default="analise", index=True) 
    instituicao_ensino = database.Column(database.String(150))
    serie_ano_grau = database.Column(database.String(50))
    telefone_aluno = database.Column(database.String(20)) # Para Crisma
    observacoes = database.Column(database.Text) # Informações adicionais
    id_turma = database.Column(database.Integer, database.ForeignKey('turmas.id'), nullable=True, index=True)
    texto_retorno = database.Column(database.Text, nullable=True) # Observações do Admin
    
    usuario_criador = database.relationship(
        'Usuario',
        backref=database.backref('catequisandos', lazy=True, cascade='all, delete-orphan')
    )
    turma = database.relationship('Turma', backref=database.backref('alunos', lazy=True))

    def get_responsavel(self):
        return self.responsavel_inscricao or Responsavel.query.filter_by(id_usuario=self.id_usuario).order_by(Responsavel.id).first()

    def get_foto_url(self):
        """Retorna o caminho ou link da foto de perfil se existir."""
        import os
        for doc in self.documentos:
            if doc.tipo_documento == 'foto':
                # Prioridade 1: Arquivo local (se existir fisicamente)
                path_local = doc.caminho_arquivo
                if path_local and not path_local.startswith('http'):
                    # Remove prefixo se houver
                    clean_path = path_local.replace('uploads/', '', 1) if path_local.startswith('uploads/') else path_local
                    
                    # Verifica se o arquivo existe na pasta static/uploads
                    # (Ajuste o caminho conforme a estrutura real do projeto)
                    from flask import current_app
                    try:
                        full_path = os.path.join(current_app.root_path, 'static', 'uploads', clean_path)
                        if os.path.exists(full_path):
                            return clean_path
                    except:
                        # Se falhar o current_app (ex: fora de contexto), tenta caminho relativo básico
                        if os.path.exists(os.path.join('static', 'uploads', clean_path)):
                            return clean_path

                if path_local and not path_local.startswith('http'):
                    return path_local

                # Prioridade 2: Link do Google Drive
                link_drive = getattr(doc, 'link_drive', None) or (doc.caminho_arquivo if doc.caminho_arquivo.startswith('http') else None)
                if link_drive:
                    if 'drive.google.com' in link_drive:
                        import re
                        match = re.search(r'/d/([a-zA-Z0-9_-]+)', link_drive)
                        if match:
                            return f"https://drive.google.com/uc?id={match.group(1)}"
                    return link_drive
                
                # Prioridade 3: Caminho original (fallback)
                return path_local
        return None

# ==========================================
# MODELO DE DOCUMENTO
# ==========================================
class Documento(database.Model):
    """Documentos enviados via upload. Podem ser links locais ou do Google Drive."""
    __tablename__ = 'documentos'
    id = database.Column(database.Integer, primary_key=True)
    id_catequisando = database.Column(database.Integer, database.ForeignKey('catequisandos.id'), nullable=False, index=True)
    nome_documento = database.Column(database.String(200)) 
    tipo_documento = database.Column(database.String(200)) 
    caminho_arquivo = database.Column(database.String(200)) 
    link_drive = database.Column(database.String(500)) 
    status = database.Column(database.String(50), default="analise") 
    data_entrega = database.Column(database.Date, default=_utcnow_naive)

    catequisando = database.relationship(
        'Catequisando',
        backref=database.backref('documentos', lazy=True, cascade='all, delete-orphan')
    )

# ==========================================
# MODELO DE TURMA
# ==========================================
class Turma(database.Model):
    """Divisão de alunos por curso e professor."""
    __tablename__ = 'turmas'
    id = database.Column(database.Integer, primary_key=True)
    nome = database.Column(database.String(100), nullable=False)
    tipo = database.Column(database.String(50), nullable=False, index=True) # 'Eucaristia', 'Crisma Jovem', etc
    capacidade = database.Column(database.Integer, default=15)
    id_professor = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=True, index=True)
    
    professor = database.relationship('Usuario', foreign_keys=[id_professor], backref='turmas_como_professor')

# ==========================================
# MODELO DE COMUNICADO (Mural)
# ==========================================
class Comunicado(database.Model):
    """Mural de avisos e notícias visível no dashboard."""
    __tablename__ = 'comunicados'
    id = database.Column(database.Integer, primary_key=True)
    tipo = database.Column(database.String(50), nullable=False) # 'aviso' ou 'noticia'
    destinatario = database.Column(database.String(50), nullable=False, default='todos', index=True) # 'usuarios', 'professores', 'todos'
    titulo = database.Column(database.String(200), nullable=False)
    conteudo = database.Column(database.Text, nullable=False)
    data_publicacao = database.Column(database.DateTime, default=_utcnow_naive)

# ==========================================
# MODELO DE CRONOGRAMA
# ==========================================
class Cronograma(database.Model):
    """Agenda de atividades para cada curso."""
    __tablename__ = 'cronogramas'
    id = database.Column(database.Integer, primary_key=True)
    curso = database.Column(database.String(50), nullable=False) 
    destinatario = database.Column(database.String(50), nullable=False, default='todos', index=True) # 'usuarios', 'professores', 'todos'
    titulo = database.Column(database.String(200), nullable=False)
    tipo = database.Column(database.String(20), nullable=False) # 'texto' ou 'arquivo'
    conteudo = database.Column(database.Text, nullable=True)     
    caminho_arquivo = database.Column(database.String(300), nullable=True) 
    data_publicacao = database.Column(database.DateTime, default=_utcnow_naive)

# ==========================================
# MODELO DE CONFIGURAÇÃO
# ==========================================
class Configuracao(database.Model):
    """Variáveis dinâmicas como limites de vagas e prazos."""
    __tablename__ = 'configuracoes'
    id = database.Column(database.Integer, primary_key=True)
    chave = database.Column(database.String(50), unique=True, nullable=False) 
    valor = database.Column(database.String(255), nullable=False)

# ==========================================
# MODELO DE MENSAGEM (Chat)
# ==========================================
class Mensagem(database.Model):
    """Troca de mensagens diretas entre Responsáveis e Professores."""
    __tablename__ = 'mensagens'
    id = database.Column(database.Integer, primary_key=True)
    id_catequisando = database.Column(database.Integer, database.ForeignKey('catequisandos.id'), nullable=False, index=True)
    id_remetente = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False, index=True)
    id_destinatario = database.Column(database.Integer, database.ForeignKey('usuarios.id'), nullable=False, index=True)
    texto = database.Column(database.Text, nullable=False)
    data_envio = database.Column(database.DateTime, default=_utcnow_naive)
    lida = database.Column(database.Boolean, default=False)

    catequisando = database.relationship(
        'Catequisando',
        backref=database.backref('mensagens', lazy=True, cascade='all, delete-orphan')
    )
    remetente = database.relationship('Usuario', foreign_keys=[id_remetente])
    destinatario = database.relationship('Usuario', foreign_keys=[id_destinatario])
