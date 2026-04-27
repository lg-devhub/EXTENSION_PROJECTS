from app import app
from database import database
from sqlalchemy import text

def create_cronograma_table():
    with app.app_context():
        try:
            database.session.execute(text("""
                CREATE TABLE IF NOT EXISTS cronogramas (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    curso VARCHAR(50) NOT NULL,
                    titulo VARCHAR(200) NOT NULL,
                    tipo VARCHAR(20) NOT NULL,
                    conteudo TEXT,
                    caminho_arquivo VARCHAR(300),
                    data_publicacao DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """))
            database.session.commit()
            print("Tabela 'cronogramas' criada com sucesso!")
        except Exception as e:
            database.session.rollback()
            print("Erro:", e)

if __name__ == "__main__":
    create_cronograma_table()
