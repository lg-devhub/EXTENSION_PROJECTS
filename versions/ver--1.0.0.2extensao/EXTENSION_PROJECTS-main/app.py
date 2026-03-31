from flask import Flask, render_template, request, redirect, url_for, abort
from flask_login import LoginManager, login_required, current_user, logout_user
from database import database
from models import Usuario
from models import Catequisando
from models import Documento
from werkzeug.security import generate_password_hash
from functools import wraps
import requests

# Importação das suas funções customizadas
import functions.register as register
import functions.login as login_conta
import functions.register_cate as register_cate
import functions.documentos as documentos

app = Flask(__name__)

# --- Configurações ---
app.secret_key = '4f9a1c7e2b6d8f0a3c5e9b7d1f2a6c8e0d3b5f7a9c1e2d4f6b8a0c3e5d7f9a1bc2e4f6a8b0d1f3c5e7a9b2d4f6c8e0a1b3d5f7c9e2a4b6d8f0c1e3a5b7d9f2'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/database_igreja'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# --- Inicialização de Extensões ---
database.init_app(app)
lm = LoginManager(app)
lm.login_view = 'home2'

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
    return render_template('home2.html')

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
    return render_template('selecionaCat.html')

@app.route('/principal-page.html')
@login_required_nivel(1)
def principalPage():
    return render_template('principal-page.html')

@app.route('/cadastroCatequese.html')
@login_required_nivel(1)
def cadastroCatequese():
    return render_template('cadastroCatequese.html')

@app.route('/cadastroCrisma.html')
@login_required_nivel(1)
def cadastroCrisma():
    return render_template('cadastroCrisma.html')




with app.app_context():
    db.create_all()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        cep = request.form['cep']
        # Consumo da API ViaCEP
        response = requests.get(f'https://viacep.com.br/ws/{cep}/json/')
        data = response.json()

        # Salvar no banco de dados
        novo_endereco = Endereco(
            cep=data['cep'],
            logradouro=data['logradouro'],
            localidade=data['localidade'],
            uf=data['uf']
        )
        responsavel.session.add(novo_endereco)
        responsavel.session.commit()
        return f"Endereço {data['logradouro']} salvo!"
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)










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
