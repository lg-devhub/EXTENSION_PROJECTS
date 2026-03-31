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
import functions.register_cate as register_cate
import  functions.documentos as documentos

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

# --- Rotas ---

@app.route('/', methods=['GET', 'POST'])
def home():
    
    return login_conta.logar()



@app.route('/logout')
@login_required
def logout():
    logout_user()
    return render_template('home.html')

@app.route('/documentos/<int:id>')
def documentos_html(id):
    pessoa = Catequisando.query.get_or_404(id)
    return render_template('pages/documentos.html', catequisando=pessoa)

@app.route('/fazer-upload/<int:doc_id>', methods=['POST'])
@login_required_nivel(1)
def upload(doc_id):
    return documentos.upload_arquivo(doc_id)

@app.route('/registrar', methods=['GET', 'POST'])
def rota_registrar():
    return register.registrar()

@app.route('/selecionar_Catequese', methods=['GET', 'POST'])
@login_required_nivel(1)
def selecionar_Catequese():
    return render_template('pages/cadastro_aluno.html')

@app.route('/principal-page.html')
@login_required_nivel(1)
def principalPage():
    return render_template('pages/dashboard.html')

@app.route('/cadastroCatequese.html')
@login_required_nivel(1)
def cadastroCatequese():
    return render_template('pages/cadastro_Catequese.html')

@app.route('/cadastroCrisma.html')
@login_required_nivel(1)
def cadastroCrisma():
    return render_template('pages/cadastro_Crisma.html')

@app.route('/verificar_situacao')
@login_required_nivel(1)
def verificar_situacao():
    alunos = database.session.query(Catequisando).filter_by(id_usuario=current_user.id).all()
    return render_template('pages/verificar_situacao.html', alunos=alunos)

@app.route('/test_Admin')
@login_required_nivel(2)
def teste_admin():
    dados = database.session.query(Catequisando, Usuario).join(Usuario, Catequisando.id_usuario == Usuario.id).all()
    return render_template('pages/test_admin.html', dados=dados)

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
