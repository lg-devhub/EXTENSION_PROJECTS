from flask import render_template, request, redirect, url_for
from flask_login import current_user
from database import database
from models import Catequisando, Endereco, Responsavel, Configuracao, Documento
from datetime import datetime
import os
import unicodedata
import re
import traceback

# ==========================================
# UTILITÁRIOS DE ARQUIVOS
# ==========================================

def formatar_nome_arquivo(nome):
    """Normaliza nomes de arquivos (sem acentos e caracteres especiais)."""
    nome = nome.strip().lower()
    nome = unicodedata.normalize('NFKD', nome).encode('ascii', 'ignore').decode('ascii')
    nome = re.sub(r'[^a-z0-9_]', '_', nome)
    return nome

EXTENSOES_PERMITIDAS = {'pdf', 'jpg', 'jpeg', 'png'}
def arquivo_valido(filename):
    """Verifica se a extensão do arquivo é permitida pelo sistema."""
    return '.' in filename and filename.split('.')[-1].lower() in EXTENSOES_PERMITIDAS

# ==========================================
# LÓGICA DE CADASTRO - CRISMA
# ==========================================

def crisma_Cadastro():
    crismandos = Catequisando.query.filter_by(curso="Crisma").all()
    
    # 1. Validação de Vagas para Jovens (até 17 anos)
    conf_jovens = Configuracao.query.filter_by(chave='vagas_crisma_jovens').first()
    limite_jovens_atingido = False
    if conf_jovens and conf_jovens.valor.isdigit() and int(conf_jovens.valor) > 0:
        qtd = sum(1 for c in crismandos if c.idade and (datetime.now() - datetime.strptime(c.idade, '%Y-%m-%d')).days // 365 <= 17)
        if qtd >= int(conf_jovens.valor):
            limite_jovens_atingido = True

    # 2. Validação de Vagas para Adultos (18 anos ou mais)
    conf_adultos = Configuracao.query.filter_by(chave='vagas_crisma_adultos').first()
    limite_adultos_atingido = False
    if conf_adultos and conf_adultos.valor.isdigit() and int(conf_adultos.valor) > 0:
        qtd = sum(1 for c in crismandos if c.idade and (datetime.now() - datetime.strptime(c.idade, '%Y-%m-%d')).days // 365 >= 18)
        if qtd >= int(conf_adultos.valor):
            limite_adultos_atingido = True

    # Preparação de Mensagens de Erro/Aviso
    error_message = None
    aviso_parcial = None
    if limite_jovens_atingido and limite_adultos_atingido:
        error_message = "As vagas para todas as turmas de Crisma foram preenchidas."
    elif limite_jovens_atingido:
        aviso_parcial = "Atenção: Vagas para Jovens esgotadas! Aceitamos apenas inscrições de Adultos (18+)."
    elif limite_adultos_atingido:
        aviso_parcial = "Atenção: Vagas para Adultos esgotadas! Aceitamos apenas inscrições de Jovens (até 17 anos)."

    if request.method == 'POST':
        if error_message:
            return render_template('pages/cadastro_Crisma.html', error_message=error_message)
            
        try:
            # Validação dinâmica de idade baseada no formulário enviado
            data_nasc_str = request.form.get('data_nascimento')
            if data_nasc_str:
                data_nasc = datetime.strptime(data_nasc_str, '%Y-%m-%d')
                idade = (datetime.now() - data_nasc).days // 365
                
                if idade <= 17 and limite_jovens_atingido:
                    return render_template('pages/cadastro_Crisma.html', error_message="Limite de vagas para Jovens atingido.", aviso_parcial=aviso_parcial)
                elif idade >= 18 and limite_adultos_atingido:
                    return render_template('pages/cadastro_Crisma.html', error_message="Limite de vagas para Adultos atingido.", aviso_parcial=aviso_parcial)

            # 3. Criação do Responsável
            novo_Responsavel = Responsavel(
                id_usuario=current_user.id,
                nome_responsavel=request.form.get('nome_responsavel'),
                cpf_responsavel=request.form.get('cpf_responsavel'),
                telefone_responsavel=request.form.get('telefone_responsavel'),
                email_responsavel=request.form.get('email_responsavel')
            )
            database.session.add(novo_Responsavel)
            database.session.commit()

            # 4. Criação do Endereço
            novo_Endereco = Endereco(
                id_responsavel=novo_Responsavel.id,
                endereco=request.form.get('endereco'),
                bairro=request.form.get('bairro'),
                cidade=request.form.get('cidade'),
                estado=request.form.get('estado'),
                cep=request.form.get('cep')
            )

            # 5. Criação do Aluno (Catequisando)
            novo_Crisma = Catequisando(
                id_usuario=current_user.id,
                nome=request.form.get('nome'),
                idade=request.form.get('data_nascimento'),
                curso="Crisma",
                cpf=request.form.get('cpf'),
                rg=request.form.get('rg'),
                batizado=request.form.get('batizado'),
                instituicao_ensino=request.form.get('instituicao_ensino'),
                serie_ano_grau=request.form.get('serie_ano_grau'),
                telefone_aluno=request.form.get('telefone_aluno'),
                observacoes=request.form.get('observacoes')
            )

            database.session.add(novo_Endereco)
            database.session.add(novo_Crisma)
            database.session.commit()
            
            # 6. Processamento de Documentos (Salvamento Local)
            documentos_campos = {
                'foto': 'Foto do Inscrito',
                'certidao_nascimento': 'Identidade do Inscrito',
                'comprovante': 'Comprovante de Endereço',
                'eucaristia': 'Lembrança da 1ª Eucaristia',
                'batismo_cert': 'Certidão de Batismo'
            }

            # Define o caminho absoluto para a pasta static/uploads
            base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
            upload_folder = os.path.join(base_dir, 'static', 'uploads', str(novo_Crisma.id))
            
            if not os.path.exists(upload_folder):
                os.makedirs(upload_folder, exist_ok=True)

            p_ano = None
            p_aluno = None

            for campo, label in documentos_campos.items():
                file = request.files.get(campo)
                if file and file.filename != '' and arquivo_valido(file.filename):
                    ext = file.filename.split('.')[-1].lower()
                    nome_limpo = formatar_nome_arquivo(novo_Crisma.nome)
                    nome_final = f"{campo}_{nome_limpo}.{ext}"
                    
                    caminho_local = os.path.join(upload_folder, nome_final)
                    file.save(caminho_local)

                    # --- Upload Imediato para Google Drive ---
                    caminho_local_db = f"uploads/{novo_Crisma.id}/{nome_final}"
                    link_drive = None
                    try:
                        from functions.google_drive import buscar_ou_criar_pasta, upload_arquivo, PASTA_CRISMA_ID
                        
                        # Cria estrutura apenas uma vez (Lazy loading)
                        if p_aluno is None:
                            p_ano = buscar_ou_criar_pasta(str(datetime.now().year), PASTA_CRISMA_ID)
                            p_aluno = buscar_ou_criar_pasta(f"{novo_Crisma.id}_{nome_limpo}", p_ano)
                        
                        if p_aluno:
                            res = upload_arquivo(caminho_local, nome_final, p_aluno)
                            if res:
                                link_drive = res.get('webViewLink')
                    except Exception as drive_err:
                        print(f"Erro no upload Drive (Cadastro): {drive_err}")

                    novo_doc = Documento(
                        id_catequisando=novo_Crisma.id,
                        nome_documento=label,
                        tipo_documento=campo,
                        caminho_arquivo=caminho_local_db,
                        link_drive=link_drive,
                        status='analise'
                    )
                    database.session.add(novo_doc)

            database.session.commit()
            return redirect(url_for('user.verificar_situacao'))

        except Exception as e:
            database.session.rollback()
            print(f"ERRO NO CADASTRO CRISMA: {traceback.format_exc()}")
            return f"Erro ao processar cadastro: {e}", 500

    return render_template('pages/cadastro_Crisma.html', error_message=error_message, aviso_parcial=aviso_parcial)