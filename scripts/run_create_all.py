import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app, database, setup_admin

def run():
    with app.app_context():
        try:
            print("Executando create_all()...")
            database.create_all()
            print("Executando setup_admin()...")
            setup_admin()
            print("Concluído!")
        except Exception as e:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    run()
