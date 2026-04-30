import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app, database
from sqlalchemy import inspect

def check():
    with app.app_context():
        inspector = inspect(database.engine)
        columns = [c['name'] for c in inspector.get_columns('catequisandos')]
        print("Colunas em catequisandos:", columns)

if __name__ == "__main__":
    check()
