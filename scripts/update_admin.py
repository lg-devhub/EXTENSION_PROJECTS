"""Configura administrador com as credenciais do ambiente, sem senha padrão."""
from app import app, setup_admin
if __name__ == "__main__":
    with app.app_context():
        setup_admin()
