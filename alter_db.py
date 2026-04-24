from app import app
from database import database
from models import Turma, Comunicado
from sqlalchemy import text

def add_columns_and_tables():
    with app.app_context():
        try:
            # Criação de novas tabelas (Turmas e Comunicados)
            database.create_all()
            print("Novas tabelas verificadas/criadas.")
        except Exception as e:
            print("Erro ao criar tabelas:", e)
            
        try:
            # Adiciona id_turma em catequisandos
            database.session.execute(text("ALTER TABLE catequisandos ADD COLUMN id_turma INT;"))
            database.session.execute(text("ALTER TABLE catequisandos ADD CONSTRAINT fk_turma FOREIGN KEY (id_turma) REFERENCES turmas(id);"))
            database.session.commit()
            print("Coluna 'id_turma' e ForeignKey adicionadas com sucesso.")
        except Exception as e:
            database.session.rollback()
            print("Erro ao adicionar 'id_turma' (pode já existir):", e)

if __name__ == "__main__":
    add_columns_and_tables()
