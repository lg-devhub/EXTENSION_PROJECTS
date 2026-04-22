from app import app
from database import database
from sqlalchemy import text

def add_status_column():
    with app.app_context():
        try:
            # Comando SQL para adicionar a coluna status na tabela documentos
            sql = text("ALTER TABLE documentos ADD COLUMN status VARCHAR(50) DEFAULT 'analise'")
            database.session.execute(sql)
            database.session.commit()
            print("Coluna 'status' adicionada com sucesso à tabela 'documentos'!")
        except Exception as e:
            print(f"Erro ao adicionar coluna (provavelmente ela já existe): {e}")

if __name__ == "__main__":
    add_status_column()
