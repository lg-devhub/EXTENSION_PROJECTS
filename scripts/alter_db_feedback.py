from app import app
from database import database
from sqlalchemy import text

def add_feedback_column():
    with app.app_context():
        try:
            database.session.execute(text("ALTER TABLE catequisandos ADD COLUMN texto_retorno TEXT;"))
            database.session.commit()
            print("Coluna 'texto_retorno' adicionada com sucesso!")
        except Exception as e:
            database.session.rollback()
            print("Erro ao adicionar a coluna (pode já existir):", e)

if __name__ == "__main__":
    add_feedback_column()
