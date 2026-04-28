import sys
import os

# Adiciona o diretório raiz ao path para encontrar o app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, database, setup_admin

def reset_db():
    with app.app_context():
        print("⚠️  AVISO: Iniciando reset do banco de dados...")
        
        try:
            # Remove todas as tabelas
            print("🗑️  Removendo tabelas existentes...")
            database.drop_all()
            
            # Cria as tabelas do zero
            print("🏗️  Criando novas tabelas...")
            database.create_all()
            
            # Recria o usuário admin padrão
            print("👤  Configurando usuário admin padrão...")
            setup_admin()
            
            print("✅  SUCESSO: Banco de dados resetado e pronto para uso!")
        except Exception as e:
            print(f"❌  ERRO ao resetar banco: {e}")

if __name__ == "__main__":
    confirm = input("Isso apagará TODOS os dados. Tem certeza? (s/n): ")
    if confirm.lower() == 's':
        reset_db()
    else:
        print("Operação cancelada.")
