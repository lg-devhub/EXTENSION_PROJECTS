import functools
import os
from datetime import datetime
from flask import Flask, render_template, abort, request, jsonify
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

def login_required_nivel(nivel_minimo):
    """Restringe acesso baseado no nível (1: Usuário, 2: Admin)."""
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return lm.unauthorized()
            if current_user.nivel < nivel_minimo:
                abort(403) 
            return f(*args, **kwargs)
        return decorated_function
    return decorator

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
    limite_j = int(Configuracao.query.filter_by(chave='vagas_crisma_jovens').first().valor or 0)
    limite_a = int(Configuracao.query.filter_by(chave='vagas_crisma_adultos').first().valor or 0)
    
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
    return render_template('pages/verificar_situacao.html', alunos=alunos)

# ==========================================
# ROTAS DE ADMINISTRAÇÃO - PAINEL
# ==========================================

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

# ==========================================
# INICIALIZAÇÃO DO SISTEMA
# ==========================================

def setup_admin():  
    """Garante que a conta admin exista no primeiro boot."""
    if not Usuario.query.filter_by(email=ADMIN_EMAIL).first():
        admin = Usuario(
            nome="admin", 
            email=ADMIN_EMAIL, 
            senha=generate_password_hash(ADMIN_PASSWORD), 
            codigo="1111", # Código padrão
            nivel=2
        )
        database.session.add(admin)
        database.session.commit()

if __name__ == '__main__':
    with app.app_context():
        database.create_all()
        setup_admin()
    app.run(debug=True)
