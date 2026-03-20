from flask import Flask, render_template, request, redirect
from database import database
from models import Usuario
from datetime import datetime
from werkzeug.security import generate_password_hash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/database_igreja'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

database.init_app(app)

@app.route('/')
def home():
        return render_template('/home.html')

@app.route('/registrar', methods=['GET', 'POST'])
def registrar():
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        data_nascimento_str = request.form.get('date')
        
        senha_criptografada = generate_password_hash(senha)
        data_objeto = datetime.strptime(data_nascimento_str, '%Y-%m-%d').date()

        novo_usuario = Usuario(
            nome=nome, 
            email=email, 
            senha=senha_criptografada, 
            data_cadastro=data_objeto
        )
        
        try:
            database.session.add(novo_usuario)
            database.session.commit()
            return redirect('/')
        except Exception as e:
            print(f"Erro ao salvar: {e}")
            return "Erro interno no servidor."

    return render_template('paginas/register.html')

if __name__ == '__main__':
    with app.app_context():
        database.create_all()
    app.run(debug=True)