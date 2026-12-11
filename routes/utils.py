import functools
from datetime import datetime
from flask import abort
from flask_login import current_user

# Mapeamento de documentos obrigatórios por curso
DOCS_OBRIGATORIOS = {
    'Eucaristia': ['batismo', 'doc_id', 'foto', 'comprovante'],
    'Crisma': ['foto', 'certidao_nascimento', 'comprovante', 'eucaristia', 'batismo_cert']
}

def calcular_idade(data_nasc_str):
    """Calcula a idade em anos completos a partir de uma string YYYY-MM-DD de forma segura."""
    if not data_nasc_str:
        return None
    try:
        nasc = datetime.strptime(data_nasc_str.strip(), '%Y-%m-%d')
        hoje = datetime.now()
        return hoje.year - nasc.year - ((hoje.month, hoje.day) < (nasc.month, nasc.day))
    except (ValueError, TypeError):
        return None

def login_required_nivel(niveis_permitidos, lm=None):
    """
    Restringe acesso baseado no nível ou lista de níveis.
    Níveis: 1 (Usuário), 2 (Admin), 3 (Professor).
    Cada rota declara os níveis autorizados.
    """
    if isinstance(niveis_permitidos, int):
        permitidos = [niveis_permitidos]
    else:
        permitidos = list(niveis_permitidos)
    

    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return abort(401) # Ou redirecionar para login
            if current_user.nivel not in permitidos:
                abort(403) 
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def calcular_status_inscricao(aluno):
    """
    Calcula o status da inscrição baseado nos documentos e nas ações do admin.
    
    IMPORTANTE: Se o admin já aprovou/reprovou explicitamente a ficha,
    essa decisão é respeitada e não é sobrescrita pelo cálculo de documentos.
    """
    # Se o admin já tomou uma decisão explícita, respeitar
    if aluno.status in ('Aprovado', 'aprovado'):
        return "Aprovado", []
    if aluno.status == 'pendencia':
        return "Pendente", [aluno.texto_retorno or "Coordenador solicitou correção"]
    if aluno.status == 'desaprovado':
        return "Divergência na documentação", [aluno.texto_retorno or "Cadastro recusado"]
    
    # Caso contrário, calcular baseado nos documentos enviados (usa relacionamento para permitir eager loading)
    docs = list(aluno.documentos)
    docs_status = {d.tipo_documento: d.status for d in docs}
    
    # Clona a lista de obrigatórios para não afetar o dicionário global
    obrigatorios = list(DOCS_OBRIGATORIOS.get(aluno.curso, []))
    
    # Se não for batizado, documentos de sacramentos anteriores NÃO são obrigatórios
    if aluno.batizado == 'Não':
        if 'batismo' in obrigatorios: obrigatorios.remove('batismo')
        if 'batismo_cert' in obrigatorios: obrigatorios.remove('batismo_cert')
        if 'eucaristia' in obrigatorios: obrigatorios.remove('eucaristia')
    
    faltando = []
    em_analise = []
    pendencias = []
    divergencias = []
    
    for doc_tipo in obrigatorios:
        status = docs_status.get(doc_tipo)
        label = next((d.nome_documento for d in docs if d.tipo_documento == doc_tipo), doc_tipo)
        
        # Mapeamento amigável para slugs técnicos caso o documento não exista
        label_map = {
            'batismo': 'Certidão de Batismo',
            'doc_id': 'Documento de Identidade',
            'foto': 'Foto 3x4',
            'comprovante': 'Comprovante de Endereço',
            'certidao_nascimento': 'Certidão de Nascimento',
            'eucaristia': 'Lembrança da Eucaristia',
            'batismo_cert': 'Certidão de Batismo'
        }
        if not status:
            faltando.append(label_map.get(doc_tipo, label))
        elif status == 'analise':
            em_analise.append(label_map.get(doc_tipo, label))
        elif status == 'pendencia':
            pendencias.append(label_map.get(doc_tipo, label))
        elif status == 'desaprovado':
            divergencias.append(label_map.get(doc_tipo, label))
        elif status.lower() != 'aprovado':
            em_analise.append(label_map.get(doc_tipo, label))
    
    if divergencias:
        return "Divergência na documentação", divergencias
    if pendencias or faltando:
        return "Pendente", pendencias + faltando
    if em_analise:
        return "Em Análise", em_analise
    
    return "Em Análise", []  # aguarda parecer final da secretaria

def mapear_status(status_str):
    """Converte slugs de status técnicos para labels amigáveis ao usuário."""
    mapa = {
        'aprovado': 'Aprovado',
        'desaprovado': 'Recusado',
        'pendencia': 'Pendente'
    }
    return mapa.get(status_str, 'Em Análise')
