from flask import Flask, render_template, request, redirect, url_for, abort
from flask_login import LoginManager, login_required, current_user, logout_user
from database import database
from models import Usuario
from models import Catequisando
from models import Documento
from werkzeug.security import generate_password_hash
from functools import wraps

# Importação das suas funções customizadas
import functions.register as register
import functions.login as login_conta
import functions.eucaristia_Cadastro as eucaristiaCadastro
import functions.crisma_Cadastro as crismaCadastro

app = Flask(__name__)

# --- Configurações ---
app.secret_key = 'igreja_code'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/database_igreja'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# --- Inicialização de Extensões ---
database.init_app(app)
lm = LoginManager(app)
lm.login_view = 'home'

def login_required_nivel(nivel_minimo):
    def decorator(f):
        @wraps(f)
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
    try:
        if id is None or id == 'None':
            return None
        return database.session.get(Usuario, int(id))
    except (ValueError, TypeError):
        return None

# 1. ----------- PADRONIZAÇÃO DE ROTAS ------------------------------
@app.route('/', methods=['GET', 'POST'])
def home():
    return login_conta.logar()
#--------------------------------------------------------------------

# 2. ----------- ROTA PARA LOGOUT -----------------------------------
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return render_template('home.html')
#--------------------------------------------------------------------------------------

# 3. ------------ ROTA PARA REGISTRAR CONTA NO SITE -----------------------------------
@app.route('/registrar', methods=['GET', 'POST'])
def rota_registrar():
    return register.registrar()
#--------------------------------------------------------------------------------------

# 4. ------------ ROTA PARA SELECIONAR O FORMULÁRIO DE CATEQUESE (EUCARISTIA OU CRISMA)
@app.route('/selecionar_Catequese', methods=['GET', 'POST'])
@login_required_nivel(1)
def selecionar_Catequese():
    return render_template('pages/selecionar_Catequese.html')
#---------------------------------------------------------------------------------------

# 5. ------------ ROTA PARA PÁGINA PRINCIPAL / DASHBOARD -------------------------------
@app.route('/dashboard.html')
@login_required_nivel(1)
def principalPage():
    return render_template('pages/dashboard.html')
#----------------------------------------------------------------------------------------

# 6. ---------- ROTAS PARA DIRECIONAR AOS FORMULÁRIOS DE INSCRIÇÃO DE CATEQUESE----------
@app.route('/cadastro_Eucaristia')
@login_required_nivel(1)
def cadastroEucaristia():
    return render_template('pages/cadastro_Eucaristia.html')

@app.route('/cadastro_Crisma')
@login_required_nivel(1)
def cadastroCrisma():
    return render_template('pages/cadastro_Crisma.html')
#-----------------------------------------------------------------------------------------


# 6. ---------- ROTAS PARA SALVAR OS FORMULÁRIOS DE INSCRIÇÃO DE CATEQUESE----------
@app.route('/cadastrar_Eucaristia', methods=['GET', 'POST'])
@login_required_nivel(1)
def rota_Eucaristia():
    return eucaristiaCadastro.eucaristia_Cadastro()

@app.route('/cadastrar_Crisma', methods=['GET', 'POST']) 
@login_required_nivel(1)
def rota_Crisma():
    return crismaCadastro.crisma_Cadastro()
#---------------------------------------------------------------------------------------------


# 8. ----------- ROTA PARA VERIFICAR A SITUAÇÃO DO INSCRITO ----------------------------------
@app.route('/verificar_situacao')
@login_required_nivel(1)
def verificar_situacao():
    alunos = database.session.query(Catequisando).filter_by(id_usuario=current_user.id).all()
    return render_template('pages/verificar_situacao.html', alunos=alunos)
#----------------------------------------------------------------------------------------------



@app.route('/documentos/<int:id>')
@login_required
def documentos_html(id):
    # Aqui você busca o catequisando pelo ID para exibir os documentos dele
    catequisando = Catequisando.query.get_or_404(id)
    return render_template('pages/documentos.html', aluno=catequisando)









# 9. ----------- ROTA PARA PÁGINA DO ADMIN / SECRETÁRIA ----------------------------------------------------------------
@app.route('/test_Admin')
@login_required_nivel(2)
def teste_admin():
    dados = database.session.query(Catequisando, Usuario).join(Usuario, Catequisando.id_usuario == Usuario.id).all()
    return render_template('pages/test_admin.html', dados=dados)
#-----------------------------------------------------------------------------------------------------------------------
def admin_account():  
        admin_email = "admin@gmail.com"
        admin_existe = Usuario.query.filter_by(email=admin_email).first()
        
        if not admin_existe:
            admin = Usuario(
                nome="admin", 
                email=admin_email, 
                senha=generate_password_hash("admin1234"), 
                codigo=1111,
                nivel=2
            )
            try:
                database.session.add(admin)
                database.session.commit()
                print("Usuário Admin criado com sucesso!")
            except Exception as e:
                database.session.rollback()
                print(f"Erro ao criar admin: {e}")
        else:
            print("Usuário admin já existe no banco.")

# --- Execução ---
if __name__ == '__main__':
    with app.app_context():
        database.create_all()
        admin_account()
    app.run(debug=True)
