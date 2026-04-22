import functools
from app import app
from database import database
from models import Configuracao

with app.app_context():
    database.create_all()
    print("Tabelas verificadas/criadas com sucesso.")
