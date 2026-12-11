from flask import render_template, request, redirect, url_for, current_app, flash
from flask_login import current_user
from database import database
from models import Catequisando, Endereco, Responsavel, Configuracao, Documento
import os
import unicodedata
import re

# ==========================================
# UTILITÁRIOS DE ARQUIVOS
# ==========================================

def formatar_nome_arquivo(nome):
    """Remove acentos e caracteres especiais para nomes de arquivos seguros."""
    nome = (nome or 'arquivo').strip().lower()
    nome = unicodedata.normalize('NFKD', nome).encode('ascii', 'ignore').decode('ascii')
    nome = re.sub(r'[^a-z0-9_]', '_', nome)
    return nome or 'arquivo'

EXTENSOES_PERMITIDAS = {'pdf', 'jpg', 'jpeg', 'png'}
def arquivo_valido(filename):
    """Verifica se a extensão do arquivo é permitida."""
    return '.' in filename and filename.split('.')[-1].lower() in EXTENSOES_PERMITIDAS

# ==========================================
# LÓGICA DE CADASTRO - EUCARISTIA
# ==========================================

def eucaristia_Cadastro():
    error_message = None
    
    # Validação de Limite de Vagas
    conf = Configuracao.query.filter_by(chave='vagas_eucaristia').first()
    if conf and conf.valor.isdigit() and int(conf.valor) > 0:
        qtd_atual = Catequisando.query.filter_by(curso="Eucaristia").count()
        if qtd_atual >= int(conf.valor):
            error_message = "O limite de vagas para a turma de Eucaristia foi atingido."

    if request.method == 'POST':
        from routes.validation import validar_inscricao
        erro = validar_inscricao("Eucaristia")
        if erro:
            return render_template("pages/cadastro_Eucaristia.html", error_message=erro), 400
        if error_message:
            return render_template('pages/cadastro_Eucaristia.html', error_message=error_message)

        try:
            # 1. Criação do Responsável
            novo_Responsavel = Responsavel(
                id_usuario=current_user.id,
                nome_responsavel=request.form.get("nome_responsavel") or request.form.get("nome"),
                cpf_responsavel=request.form.get("cpf_responsavel") or request.form.get("cpf") or "",
                telefone_responsavel=request.form.get("telefone_responsavel") or request.form.get("telefone_aluno") or "",
                email_responsavel=request.form.get("email_responsavel") or current_user.email
            )
            database.session.add(novo_Responsavel)
            database.session.flush() # Gera ID do responsável sem commitar parcialmente

            # 2. Criação do Endereço
            novo_Endereco = Endereco(
                id_responsavel=novo_Responsavel.id,
                endereco=request.form.get('endereco'),
                bairro=request.form.get('bairro'),
                cidade=request.form.get('cidade'),
                estado=request.form.get('estado'),
                cep=request.form.get('cep')
            )

            # 3. Criação do Registro do Aluno (Catequisando)
            novo_Catequisando = Catequisando(
                id_usuario=current_user.id,
                id_responsavel=novo_Responsavel.id,
                nome=request.form.get('nome'),
                idade=request.form.get('data_nascimento'),
                curso="Eucaristia",
                cpf=request.form.get('cpf'),
                rg=request.form.get('rg'),
                batizado=request.form.get('batizado'),
                instituicao_ensino=request.form.get('instituicao_ensino'),
                serie_ano_grau=request.form.get('serie_ano_grau'),
                observacoes=request.form.get('observacoes')
            )
            database.session.add(novo_Endereco)
            database.session.add(novo_Catequisando)
            database.session.flush() # Gera ID do catequisando na mesma transação

            # 4. Processamento de Documentos (Salvamento Local Temporário)
            documentos_campos = {
                'batismo': 'Certidão de Batismo',
                'doc_id': 'Identidade do Inscrito',
                'foto': 'Foto do Inscrito',
                'comprovante': 'Comprovante de Endereço'
            }

            # Define o caminho absoluto para a pasta static/uploads
            base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
            upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], str(novo_Catequisando.id))
            
            if not os.path.exists(upload_folder):
                os.makedirs(upload_folder, exist_ok=True)

            p_ano = None
            p_aluno = None

            for campo, label in documentos_campos.items():
                file = request.files.get(campo)
                if file and file.filename != '' and arquivo_valido(file.filename):
                    ext = file.filename.split('.')[-1].lower()
                    nome_limpo = formatar_nome_arquivo(novo_Catequisando.nome)
                    nome_final = f"{campo}_{os.urandom(6).hex()}.{ext}"
                    
                    caminho_local = os.path.join(upload_folder, nome_final)
                    file.save(caminho_local)

                    # --- Upload Imediato para Google Drive ---
                    caminho_local_db = f"uploads/{novo_Catequisando.id}/{nome_final}"
                    link_drive = None
                    try:
                        from functions.google_drive import buscar_ou_criar_pasta, upload_arquivo, PASTA_EUCARISTIA_ID
                        from datetime import datetime
                        
                        # Cria estrutura apenas uma vez (Lazy loading)
                        if p_aluno is None:
                            p_ano = buscar_ou_criar_pasta(str(datetime.now().year), PASTA_EUCARISTIA_ID)
                            p_aluno = buscar_ou_criar_pasta(f"{novo_Catequisando.id}_{nome_limpo}", p_ano)
                        
                        if p_aluno:
                            res = upload_arquivo(caminho_local, nome_final, p_aluno)
                            if res:
                                link_drive = res.get('webViewLink')
                    except Exception as drive_err:
                        error_msg = f"Erro no upload Drive (Cadastro): {drive_err}\n"
                        print(error_msg)
                        with open("drive_error_log.txt", "a", encoding="utf-8") as log_file:
                            log_file.write(error_msg)

                    novo_doc = Documento(
                        id_catequisando=novo_Catequisando.id,
                        nome_documento=label,
                        tipo_documento=campo,
                        caminho_arquivo=caminho_local_db,
                        link_drive=link_drive,
                        status='analise'
                    )
                    database.session.add(novo_doc)

            database.session.commit()
            flash('Inscrição enviada! Acompanhe o parecer da secretaria.', 'success')
            return redirect(url_for('user.verificar_situacao'))

        except Exception:
            database.session.rollback()
            current_app.logger.exception("Erro no cadastro de Eucaristia")
            return render_template('pages/cadastro_Eucaristia.html', error_message="Erro ao processar o cadastro. Verifique os dados e tente novamente."), 500

    return render_template('pages/cadastro_Eucaristia.html', error_message=error_message)