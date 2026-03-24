from flask import Flask, render_template, request, redirect, url_for
from flask_login import LoginManager, login_required, current_user, logout_user
from database import database
from models import Usuario
from models import Catequisando
from models import Documento

# Importação das suas funções customizadas
import functions.register as register
import functions.login as login_conta
import functions.register_cate as register_cate

app = Flask(__name__)

# --- Configurações ---
app.secret_key = 'igreja_code'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/database_igreja'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# --- Inicialização de Extensões ---
database.init_app(app)
lm = LoginManager(app)
lm.login_view = 'home'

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
    return render_template('pages/register.html')

@app.route('/registrar', methods=['GET', 'POST'])
def rota_registrar():
    return register.registrar()

@app.route('/registrar_cate', methods=['GET', 'POST'])
@login_required
def rota_registrar_cate():
    return register_cate.registrar_cate()

@app.route('/test')
@login_required
def teste():
    return render_template('pages/test.html')

# --- Execução ---
if __name__ == '__main__':
    with app.app_context():
        database.create_all()
    app.run(debug=True)