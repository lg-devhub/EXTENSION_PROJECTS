from app import app
from database import database
from models import Documento

def check_docs():
    with app.app_context():
        docs = Documento.query.filter_by(id_catequisando=5).all()
        for d in docs:
            print(f"ID: {d.id} | Nome: {d.nome_documento} | Status: {d.status} | Caminho: {d.caminho_arquivo}")

if __name__ == "__main__":
    check_docs()
