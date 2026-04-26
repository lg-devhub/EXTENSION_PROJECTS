import functools
import os
from datetime import datetime
from flask import Flask, render_template, abort, request, jsonify, redirect, url_for
from flask_login import LoginManager, login_required, current_user, logout_user
from werkzeug.security import generate_password_hash

# Banco de dados e Modelos
from database import database
from models import Usuario, Catequisando, Responsavel, Endereco, Documento, Configuracao

# Configurações sensíveis (Email/Senha Admin)
from functions.config_secrets import ADMIN_EMAIL, ADMIN_PASSWORD

# Integração Google Drive
from functions.google_drive import buscar_ou_criar_pasta, upload_arquivo

# Módulos de Lógica de Negócio
import functions.register as register
import functions.login as login_conta
from functions.eucaristia_Cadastro import eucaristia_Cadastro, formatar_nome_arquivo
from functions.crisma_Cadastro import crisma_Cadastro

# ==========================================
# CONFIGURAÇÕES TÉCNICAS E PASTAS RAIZ
# ==========================================
PASTA_EUCARISTIA_ID = "1jr5m6ZiM7TClaVaJe-E5rXBYen1bKKRO"
PASTA_CRISMA_ID = "1Bwxf2w-Ohb8o8kB6cklSj1wMTILLehGm"

app = Flask(__name__)
app.secret_key = 'igreja_code'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/database_igreja'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicialização de Extensões
database.init_app(app)
lm = LoginManager(app)
lm.login_view = 'home'

# ==========================================
# DECORADORES E HELPERS
# ==========================================

def login_required_nivel(niveis_permitidos):
    """Restringe acesso baseado no nível ou lista de níveis (1: Usuário, 2: Admin, 3: Prof, 4: Aux)."""
    if isinstance(niveis_permitidos, int):
        niveis_permitidos = [niveis_permitidos]
    # Admin (2) sempre tem acesso a tudo
    if 2 not in niveis_permitidos:
        niveis_permitidos.append(2)

    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return lm.unauthorized()
            if current_user.nivel not in niveis_permitidos:
                abort(403) 
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Mapeamento de documentos obrigatórios por curso
DOCS_OBRIGATORIOS = {
    'Eucaristia': ['batismo', 'doc_id', 'foto', 'comprovante'],
    'Crisma': ['foto', 'certidao_nascimento', 'comprovante', 'eucaristia', 'batismo_cert']
}

def calcular_status_inscricao(aluno):
    """Calcula o status da inscrição baseado nos documentos."""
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

@lm.user_loader
def user_loader(id):
    """Carrega o usuário atual para o Flask-Login."""
    try:
        return database.session.get(Usuario, int(id))
    except:
        return None

def mapear_status(status_str):
    """Converte slugs de status para labels legíveis."""
    mapa = {
        'aprovado': 'Aprovado',
        'desaprovado': 'Recusado',
        'pendencia': 'Pendente'
    }
    return mapa.get(status_str, 'Em Análise')

# ==========================================
# ROTAS DE AUTENTICAÇÃO
# ==========================================

@app.route('/', methods=['GET', 'POST'])
def home():
    return login_conta.logar()

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return render_template('home.html')

@app.route('/registrar', methods=['GET', 'POST'])
def rota_registrar():
    return register.registrar()

# ==========================================
# ROTAS DO USUÁRIO (CATEQUISANDO)
# ==========================================

@app.route('/dashboard.html')
@login_required_nivel(1)
def principalPage():
    return render_template('pages/dashboard.html')

@app.route('/selecionar_Catequese')
@login_required_nivel(1)
def selecionar_Catequese():
    # Lógica de verificação de lotação para exibição de botões no frontend
    def check_lotado(chave, curso):
        conf = Configuracao.query.filter_by(chave=chave).first()
        if conf and conf.valor.isdigit() and int(conf.valor) > 0:
            qtd = Catequisando.query.filter_by(curso=curso).count()
            return qtd >= int(conf.valor)
        return False

    e_lotado = check_lotado('vagas_eucaristia', 'Eucaristia')
    
    # Crisma tem lógica dividida por idade
    crismandos = Catequisando.query.filter_by(curso="Crisma").all()
    
    conf_j = Configuracao.query.filter_by(chave='vagas_crisma_jovens').first()
    limite_j = int(conf_j.valor) if conf_j and conf_j.valor.isdigit() else 0
    
    conf_a = Configuracao.query.filter_by(chave='vagas_crisma_adultos').first()
    limite_a = int(conf_a.valor) if conf_a and conf_a.valor.isdigit() else 0
    
    qtd_j = sum(1 for c in crismandos if c.idade and (datetime.now() - datetime.strptime(c.idade, '%Y-%m-%d')).days // 365 <= 17)
    qtd_a = sum(1 for c in crismandos if c.idade and (datetime.now() - datetime.strptime(c.idade, '%Y-%m-%d')).days // 365 >= 18)
    
    c_lotado = (qtd_j >= limite_j and limite_j > 0) and (qtd_a >= limite_a and limite_a > 0)

    return render_template('pages/selecionar_Catequese.html', eucaristia_lotado=e_lotado, crisma_lotado=c_lotado)

@app.route('/cadastro_Eucaristia')
@login_required_nivel(1)
def cadastroEucaristia():
    return render_template('pages/cadastro_Eucaristia.html')

@app.route('/cadastrar_Eucaristia', methods=['GET', 'POST'])
@login_required_nivel(1)
def rota_Eucaristia():
    return eucaristia_Cadastro()

@app.route('/cadastro_Crisma')
@login_required_nivel(1)
def cadastroCrisma():
    return render_template('pages/cadastro_Crisma.html')

@app.route('/cadastrar_Crisma', methods=['GET', 'POST']) 
@login_required_nivel(1)
def rota_Crisma():
    return crisma_Cadastro()

@app.route('/verificar_situacao')
@login_required_nivel(1)
def verificar_situacao():
    alunos = Catequisando.query.filter_by(id_usuario=current_user.id).all()
    # Atualiza status dinâmico antes de renderizar
    for a in alunos:
        status_texto, _ = calcular_status_inscricao(a)
        a.status = status_texto
    database.session.commit()
    return render_template('pages/verificar_situacao.html', alunos=alunos)

@app.route('/minha_ficha/<int:id>')
@login_required_nivel(1)
def minha_ficha(id):
    aluno = Catequisando.query.get_or_404(id)
    if aluno.id_usuario != current_user.id:
        abort(403)
    
    status_inscricao, pendencias = calcular_status_inscricao(aluno)
    resp = Responsavel.query.filter_by(id_usuario=aluno.id_usuario).first()
    end = Endereco.query.filter_by(id_responsavel=resp.id).first() if resp else None
    docs = Documento.query.filter_by(id_catequisando=aluno.id).all()
    
    return render_template('pages/ver_Ficha_Usuario.html', 
                         aluno=aluno, responsavel=resp, endereco=end, 
                         documentos=docs, status_inscricao=status_inscricao, 
                         pendencias=pendencias)

@app.route('/editar_aluno/<int:id>', methods=['GET', 'POST'])
@login_required_nivel([1, 2])
def editar_aluno(id):
    aluno = Catequisando.query.get_or_404(id)
    
    # Valida permissão: só o dono ou admin pode editar
    if current_user.nivel == 1 and aluno.id_usuario != current_user.id:
        abort(403)
        
    resp = Responsavel.query.filter_by(id_usuario=aluno.id_usuario).first()
    end = Endereco.query.filter_by(id_responsavel=resp.id).first() if resp else None
    docs = Documento.query.filter_by(id_catequisando=aluno.id).all()
    
    if request.method == 'POST':
        try:
            # 1. Atualizar dados de texto
            aluno.nome = request.form.get('nome')
            aluno.idade = request.form.get('data_nascimento')
            aluno.cpf = request.form.get('cpf')
            aluno.rg = request.form.get('rg')
            aluno.batizado = request.form.get('batizado')
            aluno.instituicao_ensino = request.form.get('instituicao_ensino')
            aluno.serie_ano_grau = request.form.get('serie_ano_grau')
            
            if resp:
                resp.nome_responsavel = request.form.get('nome_responsavel')
                resp.cpf_responsavel = request.form.get('cpf_responsavel')
                resp.telefone_responsavel = request.form.get('telefone_responsavel')
                resp.email_responsavel = request.form.get('email_responsavel')
                
            if end:
                end.endereco = request.form.get('endereco')
                end.bairro = request.form.get('bairro')
                end.cidade = request.form.get('cidade')
                end.estado = request.form.get('estado')
                end.cep = request.form.get('cep')
                
            # 2. Processamento de Novos Documentos
            from functions.eucaristia_Cadastro import arquivo_valido, formatar_nome_arquivo
            
            upload_folder = os.path.join('static', 'uploads', str(aluno.id))
            if not os.path.exists(upload_folder):
                os.makedirs(upload_folder)
                
            if aluno.curso == 'Eucaristia':
                documentos_campos = {
                    'batismo': 'Cópia da Certidão de Batismo',
                    'doc_id': 'Cópia da Certidão de Nascimento ou RG',
                    'foto': '1 Foto 3x4 Recente',
                    'comprovante': 'Cópia do Comprovante de Endereço'
                }
            else:
                documentos_campos = {
                    'foto': 'Foto do Aluno',
                    'certidao_nascimento': 'Certidão de Nascimento/RG',
                    'comprovante': 'Comprovante de Endereço',
                    'eucaristia': 'Lembrança da 1ª Eucaristia',
                    'batismo_cert': 'Certidão de Batismo'
                }
                
            for campo, label in documentos_campos.items():
                file = request.files.get(campo)
                if file and file.filename != '' and arquivo_valido(file.filename):
                    # Salva o novo arquivo
                    ext = file.filename.split('.')[-1].lower()
                    nome_limpo = formatar_nome_arquivo(aluno.nome)
                    nome_final = f"{campo}_{nome_limpo}.{ext}"
                    
                    caminho_local = os.path.join(upload_folder, nome_final)
                    file.save(caminho_local)
                    caminho_db = f"uploads/{aluno.id}/{nome_final}"
                    
                    # Atualiza ou cria o registro do documento
                    doc_existente = next((d for d in docs if d.tipo_documento == campo), None)
                    if doc_existente:
                        doc_existente.caminho_arquivo = caminho_db
                        doc_existente.status = 'analise'
                    else:
                        novo_doc = Documento(
                            id_catequisando=aluno.id,
                            nome_documento=label,
                            tipo_documento=campo,
                            caminho_arquivo=caminho_db,
                            status='analise'
                        )
                        database.session.add(novo_doc)
                        
            database.session.commit()
            
            # Recalcula o status geral após os novos arquivos
            status_texto, _ = calcular_status_inscricao(aluno)
            aluno.status = status_texto
            database.session.commit()
            
            return redirect(url_for('minha_ficha', id=aluno.id))
            
        except Exception as e:
            database.session.rollback()
            return render_template('pages/editar_aluno.html', aluno=aluno, responsavel=resp, endereco=end, documentos=docs, error_message=f"Erro ao salvar: {e}")

    return render_template('pages/editar_aluno.html', aluno=aluno, responsavel=resp, endereco=end, documentos=docs)

# ==========================================
# ROTAS DE ADMINISTRAÇÃO - PAINEL
# ==========================================

@app.route('/admin/comunicados', methods=['GET', 'POST'])
@login_required_nivel(2)
def admin_comunicados():
    from models import Comunicado
    if request.method == 'POST':
        tipo = request.form.get('tipo')
        titulo = request.form.get('titulo')
        conteudo = request.form.get('conteudo')
        
        if titulo and conteudo and tipo:
            novo_com = Comunicado(tipo=tipo, titulo=titulo, conteudo=conteudo)
            database.session.add(novo_com)
            database.session.commit()
            return redirect(url_for('admin_comunicados', tab=tipo))
            
    avisos = Comunicado.query.filter_by(tipo='aviso').order_by(Comunicado.data_publicacao.desc()).all()
    noticias = Comunicado.query.filter_by(tipo='noticia').order_by(Comunicado.data_publicacao.desc()).all()
    
    tab = request.args.get('tab', 'aviso')
    
    return render_template('pages/admin_comunicados.html', avisos=avisos, noticias=noticias, tab=tab)

@app.route('/admin/comunicados/deletar/<int:id>', methods=['POST'])
@login_required_nivel(2)
def deletar_comunicado(id):
    from models import Comunicado
    com = Comunicado.query.get_or_404(id)
    tipo = com.tipo
    database.session.delete(com)
    database.session.commit()
    return redirect(url_for('admin_comunicados', tab=tipo))

@app.route('/admin/cronograma', methods=['GET', 'POST'])
@login_required_nivel(2)
def admin_cronograma():
    from models import Cronograma
    import os
    
    curso = request.args.get('curso', 'eucaristia')
    curso_label = 'Eucaristia' if curso == 'eucaristia' else 'Crisma'
    
    if request.method == 'POST':
        tipo = request.form.get('tipo')  # 'texto' ou 'arquivo'
        titulo = request.form.get('titulo', '').strip()
        curso_post = request.form.get('curso', 'Eucaristia')
        
        if not titulo:
            pass  # Ignora envios sem título
        elif tipo == 'texto':
            conteudo = request.form.get('conteudo', '').strip()
            novo = Cronograma(curso=curso_post, titulo=titulo, tipo='texto', conteudo=conteudo)
            database.session.add(novo)
            database.session.commit()
        elif tipo == 'arquivo':
            arquivo = request.files.get('arquivo')
            if arquivo and arquivo.filename:
                ext = os.path.splitext(arquivo.filename)[1].lower()
                permitidos = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.webp']
                if ext in permitidos:
                    upload_dir = os.path.join('static', 'uploads', 'cronogramas')
                    os.makedirs(upload_dir, exist_ok=True)
                    # Nome seguro e único
                    import time
                    nome_arquivo = f"crono_{int(time.time())}{ext}"
                    caminho_completo = os.path.join(upload_dir, nome_arquivo)
                    arquivo.save(caminho_completo)
                    caminho_db = f"uploads/cronogramas/{nome_arquivo}"
                    novo = Cronograma(curso=curso_post, titulo=titulo, tipo='arquivo', caminho_arquivo=caminho_db)
                    database.session.add(novo)
                    database.session.commit()
        
        curso_redirect = 'eucaristia' if curso_post == 'Eucaristia' else 'crisma'
        return redirect(url_for('admin_cronograma', curso=curso_redirect))
    
    itens_eucaristia = Cronograma.query.filter_by(curso='Eucaristia').order_by(Cronograma.data_publicacao.desc()).all()
    itens_crisma = Cronograma.query.filter_by(curso='Crisma').order_by(Cronograma.data_publicacao.desc()).all()
    
    return render_template('pages/admin_cronograma.html',
                           itens_eucaristia=itens_eucaristia,
                           itens_crisma=itens_crisma,
                           curso=curso)

@app.route('/admin/cronograma/deletar/<int:id>', methods=['POST'])
@login_required_nivel(2)
def deletar_cronograma(id):
    from models import Cronograma
    import os
    item = Cronograma.query.get_or_404(id)
    curso_redirect = 'eucaristia' if item.curso == 'Eucaristia' else 'crisma'
    
    # Remove o arquivo físico se existir
    if item.caminho_arquivo:
        caminho_fisico = os.path.join('static', item.caminho_arquivo)
        if os.path.exists(caminho_fisico):
            os.remove(caminho_fisico)
    
    database.session.delete(item)
    database.session.commit()
    return redirect(url_for('admin_cronograma', curso=curso_redirect))

@app.route('/admin/turmas', methods=['GET'])
@login_required_nivel(2)
def admin_turmas():
    from models import Turma, Usuario
    curso_aba = request.args.get('curso', 'eucaristia') # eucaristia, crisma_jovem, crisma_adulto
    
    # Mapeia para o tipo de turma no DB
    tipo_map = {
        'eucaristia': 'Eucaristia',
        'crisma_jovem': 'Crisma Jovem',
        'crisma_adulto': 'Crisma Adulto'
    }
    
    turmas = Turma.query.filter_by(tipo=tipo_map.get(curso_aba, 'Eucaristia')).all()
    professores = Usuario.query.filter_by(nivel=3).all()
    auxiliadores = Usuario.query.filter_by(nivel=4).all()
    
    # Filtra os alunos aprovados e sem turma
    alunos_aprovados = Catequisando.query.filter_by(status='aprovado', id_turma=None).all()
    
    alunos_sem_turma = []
    from datetime import datetime
    for aluno in alunos_aprovados:
        if curso_aba == 'eucaristia' and aluno.curso == 'Eucaristia':
            alunos_sem_turma.append(aluno)
        elif aluno.curso == 'Crisma':
            idade = 0
            if aluno.idade:
                idade = (datetime.now() - datetime.strptime(aluno.idade, '%Y-%m-%d')).days // 365
            if curso_aba == 'crisma_jovem' and idade <= 17:
                alunos_sem_turma.append(aluno)
            elif curso_aba == 'crisma_adulto' and idade >= 18:
                alunos_sem_turma.append(aluno)
                
    return render_template('pages/admin_turmas.html', turmas=turmas, alunos_sem_turma=alunos_sem_turma, 
                           professores=professores, auxiliadores=auxiliadores, curso=curso_aba)

@app.route('/admin/turmas/api/create', methods=['POST'])
@login_required_nivel(2)
def api_create_turma():
    from models import Turma
    data = request.json
    nova = Turma(
        nome=data.get('nome', 'Nova Turma'),
        tipo=data.get('tipo'),
        capacidade=int(data.get('capacidade', 15)),
        id_professor=data.get('id_professor') or None,
        id_auxiliador=data.get('id_auxiliador') or None
    )
    database.session.add(nova)
    database.session.commit()
    return {'success': True, 'id': nova.id}

@app.route('/admin/turmas/api/update/<int:id>', methods=['POST'])
@login_required_nivel(2)
def api_update_turma(id):
    from models import Turma
    turma = Turma.query.get_or_404(id)
    data = request.json
    if 'nome' in data: turma.nome = data['nome']
    if 'capacidade' in data: turma.capacidade = int(data['capacidade'])
    if 'id_professor' in data: turma.id_professor = data['id_professor'] or None
    if 'id_auxiliador' in data: turma.id_auxiliador = data['id_auxiliador'] or None
    database.session.commit()
    return {'success': True}

@app.route('/admin/turmas/api/delete/<int:id>', methods=['POST'])
@login_required_nivel(2)
def api_delete_turma(id):
    from models import Turma, Catequisando
    turma = Turma.query.get_or_404(id)
    # Remove alunos da turma
    for aluno in turma.alunos:
        aluno.id_turma = None
    database.session.delete(turma)
    database.session.commit()
    return {'success': True}

@app.route('/admin/turmas/api/move_student', methods=['POST'])
@login_required_nivel(2)
def api_move_student():
    from models import Catequisando, Turma
    data = request.json
    aluno_id = data.get('aluno_id')
    turma_id = data.get('turma_id') # Se nulo, remove da turma
    
    aluno = Catequisando.query.get(aluno_id)
    if not aluno: return {'success': False, 'message': 'Aluno não encontrado'}
    
    if turma_id:
        turma = Turma.query.get(turma_id)
        if len(turma.alunos) >= turma.capacidade:
            return {'success': False, 'message': 'Turma lotada!'}
        aluno.id_turma = turma.id
    else:
        aluno.id_turma = None
        
    database.session.commit()
    return {'success': True}

@app.route('/admin/turmas/api/auto_distribute', methods=['POST'])
@login_required_nivel(2)
def api_auto_distribute():
    from models import Turma
    from datetime import datetime
    data = request.json
    curso_aba = data.get('curso')
    
    tipo_map = {
        'eucaristia': 'Eucaristia',
        'crisma_jovem': 'Crisma Jovem',
        'crisma_adulto': 'Crisma Adulto'
    }
    tipo_turma = tipo_map.get(curso_aba)
    if not tipo_turma: return {'success': False, 'message': 'Curso inválido'}
    
    turmas = Turma.query.filter_by(tipo=tipo_turma).all()
    if not turmas:
        return {'success': False, 'message': 'Crie pelo menos uma turma antes de distribuir.'}
        
    alunos_aprovados = Catequisando.query.filter_by(status='aprovado', id_turma=None).all()
    
    alunos_alvo = []
    for aluno in alunos_aprovados:
        if curso_aba == 'eucaristia' and aluno.curso == 'Eucaristia':
            alunos_alvo.append(aluno)
        elif aluno.curso == 'Crisma':
            idade = 0
            if aluno.idade:
                idade = (datetime.now() - datetime.strptime(aluno.idade, '%Y-%m-%d')).days // 365
            if curso_aba == 'crisma_jovem' and idade <= 17:
                alunos_alvo.append(aluno)
            elif curso_aba == 'crisma_adulto' and idade >= 18:
                alunos_alvo.append(aluno)
                
    if not alunos_alvo:
        return {'success': False, 'message': 'Nenhum aluno sem turma para distribuir.'}

    # Agrupa por escola
    from collections import defaultdict
    escolas = defaultdict(list)
    sem_escola = []
    
    for aluno in alunos_alvo:
        escola = aluno.instituicao_ensino.strip().lower() if aluno.instituicao_ensino else ""
        if escola and escola != "não informado":
            escolas[escola].append(aluno)
        else:
            sem_escola.append(aluno)
            
    # Ordena os grupos do maior para o menor para distribuir os mais difíceis primeiro
    grupos = sorted(list(escolas.values()), key=len, reverse=True)
    
    alunos_distribuidos = 0
    
    for grupo in grupos:
        # Para cada aluno no grupo, tentamos colocar em uma turma diferente
        for aluno in grupo:
            # Encontra turmas que NÃO tenham alguém desta escola
            turmas_possiveis = []
            for t in turmas:
                if len(t.alunos) >= t.capacidade: continue
                # Checa se já tem alguém desta escola na turma t
                tem_escola = any(
                    (a.instituicao_ensino.strip().lower() if a.instituicao_ensino else "") == (aluno.instituicao_ensino.strip().lower() if aluno.instituicao_ensino else "")
                    for a in t.alunos
                )
                if not tem_escola:
                    turmas_possiveis.append(t)
            
            if turmas_possiveis:
                # Pega a turma com mais vagas disponíveis (para equilibrar)
                turma_escolhida = max(turmas_possiveis, key=lambda t: t.capacidade - len(t.alunos))
                aluno.id_turma = turma_escolhida.id
                database.session.commit()
                alunos_distribuidos += 1
            else:
                # Se não tem turma sem gente da escola, tenta qualquer turma com vaga (como fallback, para não travar o sistema inteiro)
                turmas_vazias = [t for t in turmas if len(t.alunos) < t.capacidade]
                if turmas_vazias:
                    turma_escolhida = max(turmas_vazias, key=lambda t: t.capacidade - len(t.alunos))
                    aluno.id_turma = turma_escolhida.id
                    database.session.commit()
                    alunos_distribuidos += 1

    # Distribuir os sem escola
    for aluno in sem_escola:
        turmas_vazias = [t for t in turmas if len(t.alunos) < t.capacidade]
        if turmas_vazias:
            turma_escolhida = max(turmas_vazias, key=lambda t: t.capacidade - len(t.alunos))
            aluno.id_turma = turma_escolhida.id
            database.session.commit()
            alunos_distribuidos += 1
            
    return {'success': True, 'message': f'{alunos_distribuidos} alunos distribuídos com sucesso!'}

@app.route('/admin/atualizar_status/<int:id>', methods=['POST'])
@login_required_nivel(2)
def atualizar_status(id):
    """Atualiza o status geral do cadastro do aluno (Ex: matriculado, reprovado)."""
    aluno = Catequisando.query.get_or_404(id)
    data = request.get_json()
    if not data or 'status' not in data:
        return jsonify({'success': False, 'message': 'Status não informado.'}), 400
    aluno.status = data['status']
    database.session.commit()
    return jsonify({'success': True})

@app.route('/test_admin.html')
@login_required_nivel(2)
def test_admin():
    recentes = Catequisando.query.order_by(Catequisando.id.desc()).limit(5).all()
    qtd_e = Catequisando.query.filter_by(curso="Eucaristia").count()
    qtd_c = Catequisando.query.filter_by(curso="Crisma").count()
    return render_template('pages/test_admin.html', recentes=recentes, qtd_eucaristia=qtd_e, qtd_crismandos=qtd_c)

@app.route('/admin/alunos_catequese')
@login_required_nivel(2)
def admin_alunos_catequese():
    alunos = Catequisando.query.filter_by(curso="Eucaristia").all()
    return render_template('pages/admin_alunos_catequese.html', alunos=alunos, mapear=mapear_status)

@app.route('/admin/crismandos')
@login_required_nivel(2)
def admin_crismandos():
    alunos = Catequisando.query.filter_by(curso="Crisma").all()
    return render_template('pages/admin_crismandos.html', alunos=alunos, mapear=mapear_status)

def distribuir_aluno_em_turma(aluno):
    """
    Distribui um aluno automaticamente em uma turma compatível.
    Regra: alunos da mesma instituição de ensino NÃO podem ficar na mesma turma.
    Retorna a turma escolhida ou None se não houver vagas.
    """
    from models import Turma
    
    # Determina o tipo de turma pelo curso e idade
    if aluno.curso == 'Eucaristia':
        tipo_turma = 'Eucaristia'
    else:
        # Crisma: diferencia jovem (<=17) de adulto (>=18)
        try:
            idade = (datetime.now() - datetime.strptime(aluno.idade, '%Y-%m-%d')).days // 365
        except Exception:
            idade = 99
        tipo_turma = 'Crisma Jovem' if idade <= 17 else 'Crisma Adulto'
    
    turmas = Turma.query.filter_by(tipo=tipo_turma).all()
    if not turmas:
        return None  # Não há turmas criadas para este tipo
    
    escola_aluno = (aluno.instituicao_ensino or '').strip().lower()
    
    # Primeiro: turmas com vaga e SEM ninguém da mesma escola
    turmas_compativeis = []
    for t in turmas:
        if len(t.alunos) >= t.capacidade:
            continue
        if escola_aluno:
            tem_mesma_escola = any(
                (a.instituicao_ensino or '').strip().lower() == escola_aluno
                for a in t.alunos
            )
            if tem_mesma_escola:
                continue
        turmas_compativeis.append(t)
    
    if turmas_compativeis:
        # Escolhe a turma com mais vagas disponíveis para equilibrar
        escolhida = max(turmas_compativeis, key=lambda t: t.capacidade - len(t.alunos))
    else:
        # Fallback: qualquer turma com vaga (para não deixar aluno sem turma)
        turmas_com_vaga = [t for t in turmas if len(t.alunos) < t.capacidade]
        if not turmas_com_vaga:
            return None
        escolhida = max(turmas_com_vaga, key=lambda t: t.capacidade - len(t.alunos))
    
    aluno.id_turma = escolhida.id
    return escolhida

@app.route('/admin/finalizar_ficha/<int:id>', methods=['POST'])
@login_required_nivel(2)
def finalizar_ficha(id):
    aluno = Catequisando.query.get_or_404(id)
    
    acao = request.form.get('acao')
    texto_retorno = request.form.get('texto_retorno')
    
    aluno.texto_retorno = texto_retorno
    
    if acao == 'aprovar':
        aluno.status = 'aprovado'
        # Distribui automaticamente em uma turma ao aprovar
        distribuir_aluno_em_turma(aluno)
    elif acao == 'pendencia':
        aluno.status = 'pendencia'
    elif acao == 'desaprovado':
        aluno.status = 'desaprovado'
        
    database.session.commit()
    
    if aluno.curso == 'Eucaristia':
        return redirect(url_for('admin_alunos_catequese'))
    else:
        return redirect(url_for('admin_crismandos'))

@app.route('/visualizar_ficha/<int:id>')
@login_required_nivel(2)
def visualizar_ficha(id):
    aluno = Catequisando.query.get_or_404(id)
    resp = Responsavel.query.filter_by(id_usuario=aluno.id_usuario).first()
    end = Endereco.query.filter_by(id_responsavel=resp.id).first() if resp else None
    docs = Documento.query.filter_by(id_catequisando=aluno.id).all()
    return render_template('pages/ver_Ficha.html', aluno=aluno, responsavel=resp, endereco=end, documentos=docs)

# ==========================================
# LÓGICA DE APROVAÇÃO E GOOGLE DRIVE
# ==========================================

@app.route('/admin/atualizar_documento_status/<int:id>', methods=['POST'])
@login_required_nivel(2)
def atualizar_documento_status(id):
    doc = Documento.query.get_or_404(id)
    aluno = Catequisando.query.get(doc.id_catequisando)
    data = request.get_json()
    novo_status = data.get('status')
    
    if not novo_status:
        return jsonify({'success': False, 'message': 'Status inválido'}), 400

    doc.status = novo_status
    database.session.commit()
    
    # Atualiza o status geral do aluno
    status_texto, _ = calcular_status_inscricao(aluno)
    aluno.status = status_texto
    database.session.commit()
    
    # Gatilho: Se aprovado, move do servidor local para o Google Drive
    if novo_status == 'aprovado':
        try:
            raiz = PASTA_EUCARISTIA_ID if aluno.curso == 'Eucaristia' else PASTA_CRISMA_ID
            ano = str(datetime.now().year)
            nome_pasta = f"{aluno.id}_{formatar_nome_arquivo(aluno.nome)}"
            
            # Cria estrutura: Raiz -> Ano -> Aluno
            p_ano = buscar_ou_criar_pasta(ano, raiz)
            p_final = buscar_ou_criar_pasta(nome_pasta, p_ano)
            
            caminho_local = os.path.abspath(os.path.join('static', doc.caminho_arquivo))
            nome_drive = f"{doc.tipo_documento}_{formatar_nome_arquivo(aluno.nome)}.{doc.caminho_arquivo.split('.')[-1]}"
            
            if os.path.exists(caminho_local):
                drive_file = upload_arquivo(caminho_local, nome_drive, p_final)
                if drive_file:
                    # Atualiza o caminho no banco para o link oficial do Drive
                    doc.caminho_arquivo = drive_file.get('webViewLink')
        except Exception as e:
            print(f"ERRO NO FLUXO DRIVE: {e}")

    database.session.commit()
    return jsonify({'success': True})

# ==========================================
# CONFIGURAÇÕES GERAIS ADMIN
# ==========================================

@app.route('/admin/configuracoes')
@login_required_nivel(2)
def admin_config():
    confs = Configuracao.query.all()
    limites = {c.chave: c.valor for c in confs}
    return render_template('pages/admin_config.html', limites=limites)

@app.route('/admin/salvar_limites', methods=['POST'])
@login_required_nivel(2)
def salvar_limites():
    data = request.get_json()
    for chave, valor in data.items():
        conf = Configuracao.query.filter_by(chave=chave).first()
        if conf: conf.valor = str(valor)
        else: database.session.add(Configuracao(chave=chave, valor=str(valor)))
    database.session.commit()
    return jsonify({"success": True})

@app.route('/admin/adicionar_membro', methods=['POST'])
@login_required_nivel(2)
def adicionar_membro():
    data = request.get_json()
    nome = data.get('nome')
    email = data.get('email')
    senha = data.get('senha')
    nivel = int(data.get('nivel')) # 3: Prof, 4: Aux

    if Usuario.query.filter_by(email=email).first():
        return jsonify({"success": False, "message": "Email já cadastrado"}), 400

    novo_usuario = Usuario(
        nome=nome,
        email=email,
        senha=generate_password_hash(senha),
        codigo=f"{nivel}{os.urandom(2).hex()}", # Gera um código único baseado no nível
        nivel=nivel
    )
    database.session.add(novo_usuario)
    database.session.commit()
    return jsonify({"success": True})

# ==========================================
# DASHBOARDS DE EQUIPE (PROF/AUX)
# ==========================================

@app.route('/professor/dashboard')
@login_required_nivel(3)
def dashboard_professor():
    # Para o dashboard de professores, mostramos turmas e alunos
    qtd_e = Catequisando.query.filter_by(curso="Eucaristia").count()
    qtd_c = Catequisando.query.filter_by(curso="Crisma").count()
    return render_template('pages/dashboard_professor.html', qtd_eucaristia=qtd_e, qtd_crismandos=qtd_c)

@app.route('/auxiliador/dashboard')
@login_required_nivel(4)
def dashboard_auxiliador():
    return render_template('pages/dashboard_auxiliador.html')

# ==========================================
# INICIALIZAÇÃO DO SISTEMA
# ==========================================

def setup_admin():  
    """Garante que a conta admin exista no primeiro boot."""
    admin_por_email = Usuario.query.filter_by(email=ADMIN_EMAIL).first()
    admin_por_codigo = Usuario.query.filter_by(codigo="1111").first()
    
    if not admin_por_email and not admin_por_codigo:
        admin = Usuario(
            nome="admin", 
            email=ADMIN_EMAIL, 
            senha=generate_password_hash(ADMIN_PASSWORD), 
            codigo="1111", # Código padrão
            nivel=2
        )
        database.session.add(admin)
        try:
            database.session.commit()
        except Exception as e:
            database.session.rollback()
            print(f"Erro ao criar admin padrão: {e}")

if __name__ == '__main__':
    with app.app_context():
        database.create_all()
        setup_admin()
    app.run(debug=True)
