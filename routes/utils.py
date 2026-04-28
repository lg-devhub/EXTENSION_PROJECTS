import functools
from flask import abort
from flask_login import current_user
from models import Documento

# Mapeamento de documentos obrigatórios por curso
DOCS_OBRIGATORIOS = {
    'Eucaristia': ['batismo', 'doc_id', 'foto', 'comprovante'],
    'Crisma': ['foto', 'certidao_nascimento', 'comprovante', 'eucaristia', 'batismo_cert']
}

def login_required_nivel(niveis_permitidos, lm=None):
    """
    Restringe acesso baseado no nível ou lista de níveis.
    Níveis: 1 (Usuário), 2 (Admin), 3 (Professor).
    O Admin (2) sempre tem acesso a tudo.
    """
    if isinstance(niveis_permitidos, int):
        niveis_permitidos = [niveis_permitidos]
    
    # Admin sempre incluído
    if 2 not in niveis_permitidos:
        niveis_permitidos.append(2)

    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return abort(401) # Ou redirecionar para login
            if current_user.nivel not in niveis_permitidos:
                abort(403) 
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def calcular_status_inscricao(aluno):
    """Calcula o status da inscrição baseado nos documentos enviados e aprovados."""
    docs = Documento.query.filter_by(id_catequisando=aluno.id).all()
    docs_status = {d.tipo_documento: d.status for d in docs}
    obrigatorios = DOCS_OBRIGATORIOS.get(aluno.curso, [])
    
    pendentes = []
    divergencias = []
    
    for doc_tipo in obrigatorios:
        status = docs_status.get(doc_tipo)
        if not status or status == 'analise' or status == 'pendencia':
            label = next((d.nome_documento for d in docs if d.tipo_documento == doc_tipo), doc_tipo)
            pendentes.append(label)
        elif status == 'desaprovado':
            label = next((d.nome_documento for d in docs if d.tipo_documento == doc_tipo), doc_tipo)
            divergencias.append(label)
            
    if divergencias:
        return "Divergência na documentação", divergencias
    if pendentes:
        return "Pendente", pendentes
    
    return "Aprovado", []

def mapear_status(status_str):
    """Converte slugs de status técnicos para labels amigáveis ao usuário."""
    mapa = {
        'aprovado': 'Aprovado',
        'desaprovado': 'Recusado',
        'pendencia': 'Pendente'
    }
    return mapa.get(status_str, 'Em Análise')
