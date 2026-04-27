from app import app
from database import database
from models import Mensagem

def create_table():
    with app.app_context():
        try:
            database.create_all()
            print("Tabela 'mensagens' criada com sucesso.")
        except Exception as e:
            print("Erro ao criar tabela:", e)

if __name__ == "__main__":
    create_table()
