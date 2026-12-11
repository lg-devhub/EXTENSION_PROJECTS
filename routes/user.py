import os
from datetime import datetime
from flask import Blueprint, render_template, abort, request, redirect, url_for, jsonify, current_app, flash
from flask_login import login_required, current_user
from sqlalchemy.orm import selectinload
import requests
from database import database
from models import Usuario, Catequisando, Responsavel, Endereco, Documento, Configuracao, Turma, Cronograma, Comunicado
from routes.utils import login_required_nivel, calcular_status_inscricao, calcular_idade
from functions.eucaristia_Cadastro import eucaristia_Cadastro, arquivo_valido, formatar_nome_arquivo
from functions.crisma_Cadastro import crisma_Cadastro

user_bp = Blueprint('user', __name__)

@user_bp.route('/api/check_cep/<cep>')
@login_required
def check_cep(cep):
    """Endpoint para buscar CEP, auto-preencher e validar prioridade."""
    cep = cep.replace('-', '').replace('.', '').strip()
    if len(cep) != 8 or not cep.isdigit():
        return jsonify({"error": "CEP inválido"}), 400
        
    try:
        # Busca dados no ViaCEP (Auto-preenchimento)
        response = requests.get(f"https://viacep.com.br/ws/{cep}/json/", timeout=5)
        data = response.json()
        if "erro" in data:
            return jsonify({"error": "CEP não encontrado"}), 404
            
        cidade = data.get('localidade', '').upper()
        bairro = data.get('bairro', '').upper()
        
        # 1. Validação de Cidade (Taubaté) - Filtrar CEPs entre 12000-000 e 12119-969
        try:
            cep_num = int(cep)
            is_taubate = (12000000 <= cep_num <= 12119969)
        except ValueError:
            is_taubate = False
        
        # 2. Validação de Prioridade (Lista de Bairros Autorizados)
        priority_neighborhoods = [
            'JARDIM DAS NAÇÕES', 'JARDIM DAS NACOES',
            'VILA JABOTICABEIRA',
            'CENTRO',
            'INDEPENDÊNCIA', 'INDEPENDENCIA',
            'JARDIM PAULISTA',
            'VILA SÃO GERALDO', 'VILA SAO GERALDO',
            'JARDIM SANTA CLARA',
            'JARDIM MOURISCO',
            'VILA NOSSA SENHORA DAS GRAÇAS', 'VILA NOSSA SENHORA DAS GRACAS',
            'VILA IAPI',
            'RESIDENCIAL INDEPENDÊNCIA', 'RESIDENCIAL INDEPENDENCIA'
        ]
        
        is_priority = False
        if is_taubate:
            # Verifica se o bairro é prioritário
            if any(p in bairro for p in priority_neighborhoods):
                is_priority = True
        
        return jsonify({
            "cep": data.get('cep'),
            "logradouro": data.get('logradouro'),
            "bairro": data.get('bairro'),
            "cidade": data.get('localidade'),
            "uf": data.get('uf'),
            "is_priority": is_priority,
            "is_taubate": is_taubate
        })
    except Exception:
        current_app.logger.exception("Erro ao consultar CEP")
        return jsonify({"error": "Erro ao consultar o serviço de CEP."}), 500

@user_bp.route('/dashboard.html')
@login_required_nivel([1, 3]) # Usuários e Professores
def principalPage():
    """Dashboard principal. Redireciona professores para seu painel específico."""
    if current_user.nivel == 3:
        return redirect(url_for('user.dashboard_professor'))
        
    alunos = Catequisando.query.options(
        selectinload(Catequisando.documentos)
    ).filter_by(id_usuario=current_user.id).all()
    tem_aprovado = any(a.status == 'Aprovado' or calcular_status_inscricao(a)[0] == 'Aprovado' for a in alunos)
    
    total_inscricoes = len(alunos)
    total_aprovadas = sum(1 for a in alunos if a.status == 'Aprovado' or calcular_status_inscricao(a)[0] == 'Aprovado')
    
    avisos = Comunicado.query.filter(Comunicado.destinatario.in_(['usuarios', 'todos'])).order_by(Comunicado.data_publicacao.desc()).limit(3).all()
    compromissos = Cronograma.query.filter(Cronograma.destinatario.in_(['usuarios', 'todos'])).order_by(Cronograma.data_publicacao.desc()).limit(3).all()
    
    return render_template('pages/dashboard.html', 
                           tem_chat_liberado=tem_aprovado,
                           total_inscricoes=total_inscricoes,
                           total_aprovadas=total_aprovadas,
                           avisos=avisos,
                           compromissos=compromissos)

@user_bp.route('/selecionar_Catequese')
@login_required_nivel(1)
def selecionar_Catequese():
    """Tela de seleção de curso (Eucaristia ou Crisma) com validação de vagas."""
    def check_lotado(chave, curso):
        conf = Configuracao.query.filter_by(chave=chave).first()
        if conf and conf.valor.isdigit() and int(conf.valor) > 0:
            qtd = Catequisando.query.filter_by(curso=curso).count()
            return qtd >= int(conf.valor)
        return False

    e_lotado = check_lotado('vagas_eucaristia', 'Eucaristia')
    
    # Lógica de lotação da Crisma dividida por idade
    crismandos = Catequisando.query.filter_by(curso="Crisma").all()
    conf_j = Configuracao.query.filter_by(chave='vagas_crisma_jovens').first()
    limite_j = int(conf_j.valor) if conf_j and conf_j.valor.isdigit() else 0
    conf_a = Configuracao.query.filter_by(chave='vagas_crisma_adultos').first()
    limite_a = int(conf_a.valor) if conf_a and conf_a.valor.isdigit() else 0
    
    qtd_j = sum(1 for c in crismandos if (idade := calcular_idade(c.idade)) is not None and idade <= 17)
    qtd_a = sum(1 for c in crismandos if (idade := calcular_idade(c.idade)) is not None and idade >= 18)
    
    c_lotado = (qtd_j >= limite_j and limite_j > 0) and (qtd_a >= limite_a and limite_a > 0)

    return render_template('pages/selecionar_Catequese.html', eucaristia_lotado=e_lotado, crisma_lotado=c_lotado)

# --- Rotas de Cadastro de Inscritos ---

@user_bp.route('/cadastro_Eucaristia')
@login_required_nivel(1)
def cadastroEucaristia():
    return render_template('pages/cadastro_Eucaristia.html')

@user_bp.route('/cadastrar_Eucaristia', methods=['GET', 'POST'])
@login_required_nivel(1)
def rota_Eucaristia():
    return eucaristia_Cadastro()

@user_bp.route('/cadastro_Crisma')
@login_required_nivel(1)
def cadastroCrisma():
    return render_template('pages/cadastro_Crisma.html')

@user_bp.route('/cadastrar_Crisma', methods=['GET', 'POST']) 
@login_required_nivel(1)
def rota_Crisma():
    return crisma_Cadastro()

@user_bp.route('/verificar_situacao')
@login_required_nivel(1)
def verificar_situacao():
    """Lista todos os cadastros feitos pelo usuário e sua situação atual."""
    alunos = Catequisando.query.options(
        selectinload(Catequisando.documentos)
    ).filter_by(id_usuario=current_user.id).all()
    for a in alunos:
        status_texto, _ = calcular_status_inscricao(a)
        a.status_label = status_texto
    return render_template('pages/verificar_situacao.html', alunos=alunos)

@user_bp.route('/minha_ficha/<int:id>')
@login_required_nivel(1)
def minha_ficha(id):
    """Exibe a ficha completa de um inscrito para o usuário dono."""
    aluno = Catequisando.query.get_or_404(id)
    if aluno.id_usuario != current_user.id:
        abort(403)
    
    status_inscricao, pendencias = calcular_status_inscricao(aluno)
    resp = aluno.get_responsavel()
    end = Endereco.query.filter_by(id_responsavel=resp.id).first() if resp else None
    docs = Documento.query.filter_by(id_catequisando=aluno.id).all()
    
    return render_template('pages/ver_Ficha_Usuario.html', 
                         aluno=aluno, responsavel=resp, endereco=end, 
                         documentos=docs, status_inscricao=status_inscricao, 
                         pendencias=pendencias)

@user_bp.route('/editar_aluno/<int:id>', methods=['GET', 'POST'])
@login_required_nivel(1)
def editar_aluno(id):
    """Permite ao usuário editar dados e enviar documentos pendentes de um inscrito."""
    aluno = Catequisando.query.get_or_404(id)
    if current_user.nivel == 1 and aluno.id_usuario != current_user.id:
        abort(403)
        
    resp = aluno.get_responsavel()
    end = Endereco.query.filter_by(id_responsavel=resp.id).first() if resp else None
    docs = Documento.query.filter_by(id_catequisando=aluno.id).all()
    
    if request.method == 'POST':
        from routes.validation import validar_inscricao
        erro = validar_inscricao(aluno.curso, edicao=True)
        if erro:
            return render_template('pages/editar_aluno.html', aluno=aluno, responsavel=resp, endereco=end, documentos=docs, error_message=erro), 400
        try:
            # Atualização de dados cadastrais
            aluno.nome = request.form.get('nome')
            aluno.idade = request.form.get('data_nascimento')
            aluno.cpf = request.form.get('cpf')
            aluno.rg = request.form.get('rg')
            aluno.batizado = request.form.get('batizado')
            aluno.instituicao_ensino = request.form.get('instituicao_ensino')
            aluno.serie_ano_grau = request.form.get('serie_ano_grau')
            aluno.telefone_aluno = request.form.get('telefone_aluno')
            aluno.observacoes = request.form.get('observacoes')
            
            if resp:
                resp.nome_responsavel = request.form.get('nome_responsavel')
                resp.cpf_responsavel = request.form.get('cpf_responsavel')
                resp.telefone_responsavel = request.form.get('telefone_responsavel')
                resp.email_responsavel = request.form.get('email_responsavel') or current_user.email
                
            if end:
                end.endereco = request.form.get('endereco')
                end.bairro = request.form.get('bairro')
                end.cidade = request.form.get('cidade')
                end.estado = request.form.get('estado')
                end.cep = request.form.get('cep')
                
            # Processamento de Novos Documentos (Caminho Absoluto)
            base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
            upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], str(aluno.id))
            os.makedirs(upload_folder, exist_ok=True)
                
            documentos_campos = {
                'Eucaristia': {
                    'batismo': 'Cópia da Certidão de Batismo',
                    'doc_id': 'Cópia da Certidão de Nascimento ou RG',
                    'foto': '1 Foto 3x4 Recente',
                    'comprovante': 'Cópia do Comprovante de Endereço'
                },
                'Crisma': {
                    'foto': 'Foto do Aluno',
                    'certidao_nascimento': 'Certidão de Nascimento/RG',
                    'comprovante': 'Comprovante de Endereço',
                    'eucaristia': 'Lembrança da 1ª Eucaristia',
                    'batismo_cert': 'Certidão de Batismo'
                }
            }.get(aluno.curso, {})
                
            for campo, label in documentos_campos.items():
                file = request.files.get(campo)
                if file and file.filename != '' and arquivo_valido(file.filename):
                    ext = file.filename.split('.')[-1].lower()
                    nome_final = f"{campo}_{os.urandom(6).hex()}.{ext}"
                    caminho_local = os.path.join(upload_folder, nome_final)
                    file.save(caminho_local)
                    caminho_db = f"uploads/{aluno.id}/{nome_final}"
                    
                    link_drive = None
                    # --- Upload Imediato para Google Drive (Evita perda de arquivos no Render) ---
                    try:
                        from functions.google_drive import buscar_ou_criar_pasta, upload_arquivo, PASTA_EUCARISTIA_ID, PASTA_CRISMA_ID
                        raiz = PASTA_EUCARISTIA_ID if aluno.curso == 'Eucaristia' else PASTA_CRISMA_ID
                        nome_limpo = formatar_nome_arquivo(aluno.nome)
                        
                        p_ano = buscar_ou_criar_pasta(str(datetime.now().year), raiz)
                        p_aluno = buscar_ou_criar_pasta(f"{aluno.id}_{nome_limpo}", p_ano)
                        
                        res = upload_arquivo(caminho_local, nome_final, p_aluno)
                        if res:
                            link_drive = res.get('webViewLink')
                    except Exception as drive_err:
                        print(f"Erro no upload Drive (Edição): {drive_err}")

                    doc_existente = next((d for d in docs if d.tipo_documento == campo), None)
                    if doc_existente:
                        doc_existente.caminho_arquivo = caminho_db
                        doc_existente.link_drive = link_drive
                        doc_existente.status = 'analise'
                    else:
                        novo_doc = Documento(id_catequisando=aluno.id, nome_documento=label, 
                                           tipo_documento=campo, caminho_arquivo=caminho_db, link_drive=link_drive, status='analise')
                        database.session.add(novo_doc)
                        
            aluno.status = 'analise'
            aluno.id_turma = None
            aluno.texto_retorno = None
            database.session.commit()
            flash('Alterações salvas. A ficha voltou para análise.', 'success')
            
            return redirect(url_for('user.minha_ficha', id=aluno.id))
            
        except Exception:
            database.session.rollback()
            current_app.logger.exception("Erro ao editar aluno")
            return render_template('pages/editar_aluno.html', aluno=aluno, responsavel=resp, endereco=end, 
                                 documentos=docs, error_message="Erro ao salvar as alterações. Tente novamente.")

    return render_template('pages/editar_aluno.html', aluno=aluno, responsavel=resp, endereco=end, documentos=docs)

# --- Painel do Professor ---

@user_bp.route('/professor/dashboard')
@login_required_nivel(3)
def dashboard_professor():
    """Dashboard para professores."""
    qtd_e = Catequisando.query.join(Turma).filter(Turma.id_professor == current_user.id, Catequisando.curso == "Eucaristia").count()
    qtd_c = Catequisando.query.join(Turma).filter(Turma.id_professor == current_user.id, Catequisando.curso == "Crisma").count()
    comunicados = Comunicado.query.filter(Comunicado.destinatario.in_(['professores', 'todos'])).order_by(Comunicado.data_publicacao.desc()).limit(5).all()
    compromissos = Cronograma.query.filter(Cronograma.destinatario.in_(['professores', 'todos'])).order_by(Cronograma.data_publicacao.desc()).limit(5).all()
    return render_template('pages/dashboard_professor.html', 
                           qtd_eucaristia=qtd_e, 
                           qtd_crismandos=qtd_c, 
                           comunicados=comunicados,
                           compromissos=compromissos)

@user_bp.route('/mural')
@login_required_nivel(1)
def mural_usuario():
    """Página unificada de mural e agenda para usuários com sistema de abas."""
    tab = request.args.get('tab', 'comunicados')
    avisos = Comunicado.query.filter(Comunicado.destinatario.in_(['usuarios', 'todos'])).order_by(Comunicado.data_publicacao.desc()).all()
    compromissos = Cronograma.query.filter(Cronograma.destinatario.in_(['usuarios', 'todos'])).order_by(Cronograma.data_publicacao.desc()).all()
    return render_template('pages/mural_usuario.html', comunicados=avisos, cronogramas=compromissos, tab=tab)

@user_bp.route('/professor/mural')
@login_required_nivel(3)
def mural_professor():
    """Página unificada de mural e agenda para professores com sistema de abas."""
    tab = request.args.get('tab', 'comunicados')
    avisos = Comunicado.query.filter(Comunicado.destinatario.in_(['professores', 'todos'])).order_by(Comunicado.data_publicacao.desc()).all()
    compromissos = Cronograma.query.filter(Cronograma.destinatario.in_(['professores', 'todos'])).order_by(Cronograma.data_publicacao.desc()).all()
    return render_template('pages/mural_professor.html', comunicados=avisos, cronogramas=compromissos, tab=tab)

@user_bp.route('/professor/cronograma')
@login_required_nivel(3)
def cronograma_professor():
    """Redireciona para o novo mural unificado do professor."""
    return redirect(url_for('user.mural_professor'))

@user_bp.route('/professor/turmas')
@login_required_nivel(3)
def minhas_turmas():
    """Lista as turmas atribuídas ao professor logado."""
    turmas = Turma.query.options(
        selectinload(Turma.alunos)
    ).filter_by(id_professor=current_user.id).all()
    return render_template('pages/professor_turmas.html', turmas=turmas)

@user_bp.route('/professor/turma/<int:id_turma>')
@login_required_nivel(3)
def detalhes_turma_professor(id_turma):
    """Exibe detalhes de uma turma específica para o professor."""
    turma = Turma.query.options(
        selectinload(Turma.alunos).selectinload(Catequisando.documentos)
    ).filter_by(id=id_turma).first_or_404()
    if turma.id_professor != current_user.id:
        abort(403)
    return render_template('pages/professor_detalhes_turma.html', turma=turma)

@user_bp.route('/professor/aluno/<int:id_aluno>')
@login_required_nivel(3)
def ficha_aluno_professor(id_aluno):
    """Exibe a ficha de um aluno para o professor responsável."""
    aluno = Catequisando.query.get_or_404(id_aluno)
    if not aluno.turma or aluno.turma.id_professor != current_user.id:
        abort(403)
    
    responsavel = aluno.get_responsavel()
    return render_template('pages/professor_ficha_aluno.html', aluno=aluno, responsavel=responsavel)
