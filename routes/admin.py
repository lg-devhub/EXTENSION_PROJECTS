import os
import time
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, jsonify, abort
from flask_login import current_user
from werkzeug.security import generate_password_hash
from database import database
from models import Usuario, Catequisando, Responsavel, Endereco, Documento, Configuracao, Turma, Comunicado, Cronograma, Mensagem
from routes.utils import login_required_nivel, calcular_status_inscricao, mapear_status
from functions.google_drive import buscar_ou_criar_pasta, upload_arquivo
from functions.eucaristia_Cadastro import formatar_nome_arquivo

admin_bp = Blueprint('admin', __name__)

# Configurações de Pastas do Google Drive
PASTA_EUCARISTIA_ID = "1jr5m6ZiM7TClaVaJe-E5rXBYen1bKKRO"
PASTA_CRISMA_ID = "1Bwxf2w-Ohb8o8kB6cklSj1wMTILLehGm"

@admin_bp.route('/admin/dashboard')
@login_required_nivel(2)
def dashboard():
    """Painel principal do administrador com resumo de estatísticas."""
    try:
        recentes = Catequisando.query.order_by(Catequisando.id.desc()).limit(5).all()
        qtd_e = Catequisando.query.filter_by(curso="Eucaristia").count()
        qtd_c = Catequisando.query.filter_by(curso="Crisma").count()

        todos_alunos = Catequisando.query.all()
        qtd_aprovados = 0
        qtd_analise = 0
        qtd_pendencias = 0
        
        for a in todos_alunos:
            status_texto, _ = calcular_status_inscricao(a)
            if status_texto == 'Aprovado':
                qtd_aprovados += 1
            elif status_texto == 'Em Análise':
                qtd_analise += 1
            else:
                qtd_pendencias += 1

        return render_template('pages/test_admin.html', recentes=recentes, qtd_eucaristia=qtd_e, 
                               qtd_crismandos=qtd_c, qtd_aprovados=qtd_aprovados, 
                               qtd_analise=qtd_analise, qtd_pendencias=qtd_pendencias)
    except Exception as e:
        import traceback
        return f"""
        <div style="font-family: sans-serif; padding: 40px; background: #fff1f2; color: #9f1239; border: 1px solid #fda4af; border-radius: 12px; margin: 20px;">
            <h1 style="margin-top: 0;">❌ Erro Interno no Servidor (Depuração)</h1>
            <p>Ocorreu um erro ao carregar o dashboard administrativo no Render.</p>
            <div style="background: #ffffff; padding: 15px; border-radius: 8px; border: 1px solid #fecdd3; overflow-x: auto;">
                <code style="font-weight: bold; color: #e11d48;">{str(e)}</code>
            </div>
            <h3 style="margin-bottom: 10px; margin-top: 25px;">Rastro do Erro (Traceback):</h3>
            <pre style="background: #1e293b; color: #f8fafc; padding: 15px; border-radius: 8px; overflow-x: auto; font-size: 13px;">{traceback.format_exc()}</pre>
            <br>
            <a href="/admin/reset-banco-secreto" style="display: inline-block; background: #e11d48; color: white; padding: 10px 20px; border-radius: 6px; text-decoration: none; font-weight: 600;">Resetar Banco (Tentar Corrigir Schema)</a>
        </div>
        """

@admin_bp.route('/admin/comunicados', methods=['GET', 'POST'])
@login_required_nivel(2)
def comunicados():
    """Gerenciamento de avisos e notícias para o mural."""
    if request.method == 'POST':
        tipo = request.form.get('tipo')
        titulo = request.form.get('titulo')
        conteudo = request.form.get('conteudo')
        
        if titulo and conteudo and tipo:
            novo_com = Comunicado(tipo=tipo, titulo=titulo, conteudo=conteudo)
            database.session.add(novo_com)
            database.session.commit()
            return redirect(url_for('admin.comunicados', tab=tipo))
            
    avisos = Comunicado.query.filter_by(tipo='aviso').order_by(Comunicado.data_publicacao.desc()).all()
    noticias = Comunicado.query.filter_by(tipo='noticia').order_by(Comunicado.data_publicacao.desc()).all()
    tab = request.args.get('tab', 'aviso')
    
    return render_template('pages/admin_comunicados.html', avisos=avisos, noticias=noticias, tab=tab)

@admin_bp.route('/admin/comunicados/deletar/<int:id>', methods=['POST'])
@login_required_nivel(2)
def deletar_comunicado(id):
    com = Comunicado.query.get_or_404(id)
    tipo = com.tipo
    database.session.delete(com)
    database.session.commit()
    return redirect(url_for('admin.comunicados', tab=tipo))

@admin_bp.route('/admin/cronograma', methods=['GET', 'POST'])
@login_required_nivel(2)
def cronograma():
    """Gerenciamento do cronograma de atividades (texto ou arquivos)."""
    curso = request.args.get('curso', 'eucaristia')
    
    if request.method == 'POST':
        tipo = request.form.get('tipo')
        titulo = request.form.get('titulo', '').strip()
        curso_post = request.form.get('curso', 'Eucaristia')
        
        if titulo:
            if tipo == 'texto':
                conteudo = request.form.get('conteudo', '').strip()
                novo = Cronograma(curso=curso_post, titulo=titulo, tipo='texto', conteudo=conteudo)
                database.session.add(novo)
                database.session.commit()
            elif tipo == 'arquivo':
                arquivo = request.files.get('arquivo')
                if arquivo and arquivo.filename:
                    ext = os.path.splitext(arquivo.filename)[1].lower()
                    if ext in ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.webp']:
                        upload_dir = os.path.join('static', 'uploads', 'cronogramas')
                        os.makedirs(upload_dir, exist_ok=True)
                        nome_arquivo = f"crono_{int(time.time())}{ext}"
                        arquivo.save(os.path.join(upload_dir, nome_arquivo))
                        
                        novo = Cronograma(curso=curso_post, titulo=titulo, tipo='arquivo', 
                                        caminho_arquivo=f"uploads/cronogramas/{nome_arquivo}")
                        database.session.add(novo)
                        database.session.commit()
        
        return redirect(url_for('admin.cronograma', curso='eucaristia' if curso_post == 'Eucaristia' else 'crisma'))
    
    itens_eucaristia = Cronograma.query.filter_by(curso='Eucaristia').order_by(Cronograma.data_publicacao.desc()).all()
    itens_crisma = Cronograma.query.filter_by(curso='Crisma').order_by(Cronograma.data_publicacao.desc()).all()
    return render_template('pages/admin_cronograma.html', itens_eucaristia=itens_eucaristia, 
                         itens_crisma=itens_crisma, curso=curso)

@admin_bp.route('/admin/cronograma/deletar/<int:id>', methods=['POST'])
@login_required_nivel(2)
def deletar_cronograma(id):
    item = Cronograma.query.get_or_404(id)
    if item.caminho_arquivo:
        caminho_fisico = os.path.join('static', item.caminho_arquivo)
        if os.path.exists(caminho_fisico): os.remove(caminho_fisico)
    
    database.session.delete(item)
    database.session.commit()
    return redirect(url_for('admin.cronograma', curso='eucaristia' if item.curso == 'Eucaristia' else 'crisma'))

@admin_bp.route('/admin/turmas', methods=['GET'])
@login_required_nivel(2)
def turmas():
    """Interface para criação de turmas e alocação de alunos."""
    curso_aba = request.args.get('curso', 'eucaristia')
    tipo_map = {'eucaristia': 'Eucaristia', 'crisma_jovem': 'Crisma Jovem', 'crisma_adulto': 'Crisma Adulto'}
    
    turmas_list = Turma.query.filter_by(tipo=tipo_map.get(curso_aba, 'Eucaristia')).all()
    professores = Usuario.query.filter_by(nivel=3).all()
    
    # Filtra catequisandos aprovados e ainda sem turma atribuída
    alunos_aprovados = Catequisando.query.filter_by(status='Aprovado', id_turma=None).all()
    alunos_sem_turma = []
    
    for aluno in alunos_aprovados:
        if curso_aba == 'eucaristia' and aluno.curso == 'Eucaristia':
            alunos_sem_turma.append(aluno)
        elif aluno.curso == 'Crisma':
            idade = (datetime.now() - datetime.strptime(aluno.idade, '%Y-%m-%d')).days // 365 if aluno.idade else 0
            if (curso_aba == 'crisma_jovem' and idade <= 17) or (curso_aba == 'crisma_adulto' and idade >= 18):
                alunos_sem_turma.append(aluno)
                
    return render_template('pages/admin_turmas.html', turmas=turmas_list, alunos_sem_turma=alunos_sem_turma, 
                         professores=professores, curso=curso_aba)

# --- APIs de Gerenciamento de Turmas ---

@admin_bp.route('/admin/turmas/api/create', methods=['POST'])
@login_required_nivel(2)
def api_create_turma():
    data = request.json
    nova = Turma(nome=data.get('nome'), tipo=data.get('tipo'), 
                capacidade=int(data.get('capacidade', 15)), id_professor=data.get('id_professor') or None)
    database.session.add(nova)
    database.session.commit()
    return jsonify({'success': True, 'id': nova.id})

@admin_bp.route('/admin/turmas/api/update/<int:id>', methods=['POST'])
@login_required_nivel(2)
def api_update_turma(id):
    turma = Turma.query.get_or_404(id)
    data = request.json
    if 'nome' in data: turma.nome = data['nome']
    if 'capacidade' in data: turma.capacidade = int(data['capacidade'])
    if 'id_professor' in data: turma.id_professor = data['id_professor'] or None
    database.session.commit()
    return jsonify({'success': True})

@admin_bp.route('/admin/turmas/api/delete/<int:id>', methods=['POST'])
@login_required_nivel(2)
def api_delete_turma(id):
    turma = Turma.query.get_or_404(id)
    for aluno in turma.alunos: aluno.id_turma = None
    database.session.delete(turma)
    database.session.commit()
    return jsonify({'success': True})

@admin_bp.route('/admin/turmas/api/move_student', methods=['POST'])
@login_required_nivel(2)
def api_move_student():
    data = request.json
    aluno_id = data.get('aluno_id')
    turma_id = data.get('turma_id')
    
    aluno = Catequisando.query.get_or_404(aluno_id)
    
    if turma_id:
        turma = Turma.query.get_or_404(turma_id)
        if len(turma.alunos) >= turma.capacidade:
            return jsonify({'success': False, 'message': 'Turma lotada!'})
        aluno.id_turma = turma.id
    else:
        aluno.id_turma = None
        
    database.session.commit()
    return jsonify({'success': True})

@admin_bp.route('/admin/turmas/api/auto_distribute', methods=['POST'])
@login_required_nivel(2)
def api_auto_distribute():
    """Lógica complexa para distribuição automática de alunos respeitando diversidade de escolas."""
    data = request.json
    curso_aba = data.get('curso')
    tipo_turma = {'eucaristia': 'Eucaristia', 'crisma_jovem': 'Crisma Jovem', 'crisma_adulto': 'Crisma Adulto'}.get(curso_aba)
    
    turmas = Turma.query.filter_by(tipo=tipo_turma).all()
    if not turmas: return jsonify({'success': False, 'message': 'Crie turmas primeiro.'})
    
    # Coleta alunos alvo da distribuição
    alunos_alvo = []
    for a in Catequisando.query.filter_by(status='Aprovado', id_turma=None).all():
        if curso_aba == 'eucaristia' and a.curso == 'Eucaristia': alunos_alvo.append(a)
        elif a.curso == 'Crisma':
            idade = (datetime.now() - datetime.strptime(a.idade, '%Y-%m-%d')).days // 365 if a.idade else 0
            if (curso_aba == 'crisma_jovem' and idade <= 17) or (curso_aba == 'crisma_adulto' and idade >= 18):
                alunos_alvo.append(a)

    if not alunos_alvo: return jsonify({'success': False, 'message': 'Sem alunos para distribuir.'})

    distribuidos = 0
    for aluno in alunos_alvo:
        # Tenta encontrar turma com vaga e sem ninguém da mesma escola
        escola = (aluno.instituicao_ensino or '').strip().lower()
        possiveis = [t for t in turmas if len(t.alunos) < t.capacidade and not any((a.instituicao_ensino or '').strip().lower() == escola for a in t.alunos)]
        
        if not possiveis: # Fallback: qualquer uma com vaga
            possiveis = [t for t in turmas if len(t.alunos) < t.capacidade]
            
        if possiveis:
            escolhida = max(possiveis, key=lambda t: t.capacidade - len(t.alunos))
            aluno.id_turma = escolhida.id
            distribuidos += 1
            
    database.session.commit()
    return jsonify({'success': True, 'message': f'{distribuidos} alunos alocados!'})

# --- Listagem de Inscritos por Curso ---

@admin_bp.route('/admin/alunos_catequese')
@login_required_nivel(2)
def alunos_catequese():
    alunos = Catequisando.query.filter_by(curso="Eucaristia").all()
    for a in alunos:
        # Calcula status real baseado nos documentos
        status_texto, _ = calcular_status_inscricao(a)
        a.status_label = status_texto
        status_map = {'Aprovado': 'aprovado', 'Em Análise': 'analise', 'Pendente': 'pendencia', 'Divergência na documentação': 'pendencia'}
        a.status = status_map.get(status_texto, 'analise')
        # Busca nome do responsável
        resp = Responsavel.query.filter_by(id_usuario=a.id_usuario).first()
        a.responsavel = resp.nome_responsavel if resp else '—'
    return render_template('pages/admin_alunos_catequese.html', alunos=alunos)

@admin_bp.route('/admin/crismandos')
@login_required_nivel(2)
def crismandos():
    alunos = Catequisando.query.filter_by(curso="Crisma").all()
    for a in alunos:
        status_texto, _ = calcular_status_inscricao(a)
        a.status_label = status_texto
        status_map = {'Aprovado': 'aprovado', 'Em Análise': 'analise', 'Pendente': 'pendencia', 'Divergência na documentação': 'pendencia'}
        a.status = status_map.get(status_texto, 'analise')
        resp = Responsavel.query.filter_by(id_usuario=a.id_usuario).first()
        a.responsavel = resp.nome_responsavel if resp else '—'
    return render_template('pages/admin_crismandos.html', alunos=alunos)

@admin_bp.route('/visualizar_ficha/<int:id>')
@login_required_nivel(2)
def visualizar_ficha(id):
    aluno = Catequisando.query.get_or_404(id)
    resp = Responsavel.query.filter_by(id_usuario=aluno.id_usuario).first()
    end = Endereco.query.filter_by(id_responsavel=resp.id).first() if resp else None
    docs = Documento.query.filter_by(id_catequisando=aluno.id).all()
    return render_template('pages/ver_Ficha.html', aluno=aluno, responsavel=resp, endereco=end, documentos=docs)

@admin_bp.route('/admin/finalizar_ficha/<int:id>', methods=['POST'])
@login_required_nivel(2)
def finalizar_ficha(id):
    """Finaliza a avaliação do cadastro pelo coordenador (Aprovar/Recusar/Pendência)."""
    aluno = Catequisando.query.get_or_404(id)
    acao = request.form.get('acao')
    aluno.texto_retorno = request.form.get('texto_retorno')
    
    if acao == 'aprovar':
        aluno.status = 'Aprovado'
        # Tenta alocar automaticamente em uma turma ao aprovar
        from routes.user import user_bp # Import circular mitigado por escopo local ou helper
        # Aqui podemos chamar uma função utilitária de alocação
    else:
        aluno.status = acao # 'pendencia' ou 'desaprovado'
        
    database.session.commit()
    return redirect(url_for('admin.alunos_catequese' if aluno.curso == 'Eucaristia' else 'admin.crismandos'))

@admin_bp.route('/admin/atualizar_documento_status/<int:id>', methods=['POST'])
@login_required_nivel(2)
def atualizar_documento_status(id):
    """Aprova/Recusa um documento individual e, se aprovado, move para o Drive."""
    doc = Documento.query.get_or_404(id)
    aluno = Catequisando.query.get(doc.id_catequisando)
    novo_status = request.get_json().get('status')
    
    doc.status = novo_status
    database.session.commit()
    
    status_texto, _ = calcular_status_inscricao(aluno)
    aluno.status = status_texto
    database.session.commit()
    
    if novo_status == 'Aprovado':
        # Fluxo de upload para Google Drive
        try:
            raiz = PASTA_EUCARISTIA_ID if aluno.curso == 'Eucaristia' else PASTA_CRISMA_ID
            p_final = buscar_ou_criar_pasta(f"{aluno.id}_{formatar_nome_arquivo(aluno.nome)}", 
                                           buscar_ou_criar_pasta(str(datetime.now().year), raiz))
            
            caminho_local = os.path.abspath(os.path.join('static', doc.caminho_arquivo))
            if os.path.exists(caminho_local):
                nome_drive = f"{doc.tipo_documento}_{formatar_nome_arquivo(aluno.nome)}.{doc.caminho_arquivo.split('.')[-1]}"
                res = upload_arquivo(caminho_local, nome_drive, p_final)
                if res: doc.caminho_arquivo = res.get('webViewLink')
                database.session.commit()
        except Exception as e: print(f"Erro Drive: {e}")

    return jsonify({'success': True})

# --- Configurações do Sistema ---

@admin_bp.route('/admin/configuracoes')
@login_required_nivel(2)
def configuracoes():
    limites = {c.chave: c.valor for c in Configuracao.query.all()}
    professores = Usuario.query.filter_by(nivel=3).all()
    
    # Contagens atuais para exibição de vagas
    qtd_eucaristia = Catequisando.query.filter_by(curso="Eucaristia").count()
    crismandos = Catequisando.query.filter_by(curso="Crisma").all()
    
    qtd_j = 0
    qtd_a = 0
    for c in crismandos:
        if c.idade:
            idade = (datetime.now() - datetime.strptime(c.idade, '%Y-%m-%d')).days // 365
            if idade <= 17: qtd_j += 1
            else: qtd_a += 1
            
    stats = {
        'eucaristia': qtd_eucaristia,
        'crisma_jovens': qtd_j,
        'crisma_adultos': qtd_a
    }
    
    return render_template('pages/admin_config.html', limites=limites, professores=professores, stats=stats)

@admin_bp.route('/admin/salvar_limites', methods=['POST'])
@login_required_nivel(2)
def salvar_limites():
    data = request.get_json()
    for k, v in data.items():
        c = Configuracao.query.filter_by(chave=k).first()
        if c: c.valor = str(v)
        else: database.session.add(Configuracao(chave=k, valor=str(v)))
    database.session.commit()
    return jsonify({"success": True})

@admin_bp.route('/admin/adicionar_membro', methods=['POST'])
@login_required_nivel(2)
def adicionar_membro():
    data = request.get_json()
    if Usuario.query.filter_by(email=data.get('email')).first():
        return jsonify({"success": False, "message": "Email já cadastrado"}), 400

    novo = Usuario(nome=data.get('nome'), email=data.get('email'), 
                  senha=generate_password_hash(data.get('senha')),
                  codigo=f"{data.get('nivel')}{os.urandom(2).hex()}", nivel=int(data.get('nivel')))
    database.session.add(novo)
    database.session.commit()
    return jsonify({"success": True})

@admin_bp.route('/admin/deletar_membro/<int:id>', methods=['POST'])
@login_required_nivel(2)
def deletar_membro(id):
    user = Usuario.query.get_or_404(id)
    if user.nivel == 2: # Segurança: Não deixa deletar admin por aqui
        return jsonify({"success": False, "message": "Não é possível deletar um administrador."}), 403
    
    database.session.delete(user)
    database.session.commit()
    return jsonify({"success": True})

@admin_bp.route('/admin/reset-banco-secreto')
@login_required_nivel(2)
def reset_banco_secreto():
    """Rota de emergência para resetar o banco de dados no Render Gratuito."""
    admin_email = os.getenv('ADMIN_EMAIL', 'admin@gmail.com')
    admin_username = os.getenv('ADMIN_USERNAME', 'admin')
    admin_password = os.getenv('ADMIN_PASSWORD', 'admin')
    
    try:
        # Fecha todas as sessões ativas para evitar travamentos
        database.session.remove()
        
        # Desabilita verificação de chaves estrangeiras temporariamente para o drop (específico para MySQL/Postgres)
        engine = database.engine
        if engine.name == 'mysql':
            database.session.execute(database.text('SET FOREIGN_KEY_CHECKS = 0;'))
        elif engine.name == 'postgresql':
            database.session.execute(database.text('SET CONSTRAINTS ALL DEFERRED;'))

        # Apaga tudo e recria
        database.drop_all()
        database.create_all()
        
        # Recria o Admin
        admin = Usuario(
            nome=admin_username, 
            email=admin_email, 
            senha=generate_password_hash(admin_password), 
            codigo="1111",
            nivel=2
        )
        database.session.add(admin)
        database.session.commit()
        
        # Reabilita chaves estrangeiras
        if engine.name == 'mysql':
            database.session.execute(database.text('SET FOREIGN_KEY_CHECKS = 1;'))

        # Verifica quantos usuários existem agora (deve ser apenas 1)
        total_usuarios = Usuario.query.count()
        
        return f"""
        <div style="font-family: sans-serif; padding: 40px; text-align: center;">
            <h1 style="color: #22c55e;">✅ Banco Resetado com Sucesso!</h1>
            <p style="color: #64748b; font-size: 18px;">Todas as tabelas foram limpas e recriadas.</p>
            <div style="background: #f8fafc; padding: 20px; border-radius: 12px; display: inline-block; margin: 20px 0; border: 1px solid #e2e8f0;">
                <strong>Usuários no banco agora:</strong> {total_usuarios} (Apenas o Administrador)
            </div>
            <br>
            <a href='/admin/dashboard' style="display: inline-block; padding: 12px 24px; background: #2563eb; color: white; text-decoration: none; border-radius: 8px; font-weight: 600;">Voltar ao Painel</a>
        </div>
        """
    except Exception as e:
        database.session.rollback()
        return f"<h1>❌ Erro ao resetar:</h1><p>{str(e)}</p>"
