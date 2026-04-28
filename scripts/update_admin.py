"""
Script de migracao: atualiza o usuario admin existente no banco
para ter nome='admin' e email='admin@gmail.com'.
Execute com: py scripts/update_admin.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from database import database
from models import Usuario
from werkzeug.security import generate_password_hash

with app.app_context():
    # Localiza admin pelo codigo reservado ou pelo email antigo
    admin = Usuario.query.filter(
        (Usuario.codigo == "1111") |
        (Usuario.email == "admin@example.com") |
        (Usuario.email == "admin@gmail.com") |
        (Usuario.nome == "Administrador") |
        (Usuario.nome == "admin")
    ).first()

    if admin:
        admin.nome = "admin"
        admin.email = "admin@gmail.com"
        admin.senha = generate_password_hash("admin")
        admin.nivel = 2
        admin.codigo = "1111"
        database.session.commit()
        print(f"[OK] Admin atualizado: email=admin@gmail.com, usuario=admin, senha=admin")
    else:
        # Cria do zero se nao existir
        novo = Usuario(
            nome="admin",
            email="admin@gmail.com",
            senha=generate_password_hash("admin"),
            codigo="1111",
            nivel=2
        )
        database.session.add(novo)
        database.session.commit()
        print("[OK] Admin criado: email=admin@gmail.com, usuario=admin, senha=admin")
