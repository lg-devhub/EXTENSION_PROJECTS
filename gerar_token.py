import os
import json
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ['https://www.googleapis.com/auth/drive.file']

# Credenciais geradas e injetadas automaticamente
client_id = '397693327250-lpv4git6joognet6kv7cm1f0alr1oltv.apps.googleusercontent.com'
client_secret = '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'

client_config = {
    'web': {
        'client_id': client_id,
        'client_secret': client_secret,
        'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
        'token_uri': 'https://oauth2.googleapis.com/token',
        'redirect_uris': ['http://localhost:8080']
    }
}

def gerar_token():
    print("="*50)
    print("⏳ ABRINDO O NAVEGADOR PARA AUTENTICAÇÃO...")
    print("="*50)
    
    try:
        flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
        creds = flow.run_local_server(port=8080, prompt='select_account')
        
        env_content = f"GOOGLE_CLIENT_ID={client_id}\nGOOGLE_CLIENT_SECRET={client_secret}\nGOOGLE_REFRESH_TOKEN={creds.refresh_token}\n"
        
        with open('.env', 'w', encoding='utf-8') as f:
            f.write(env_content)
        
        print("\n✅ SUCESSO ABSOLUTO! Arquivo .env criado automaticamente na raiz do projeto!")
        print("🎉 Pode reiniciar o Flask (python app.py) e testar os cadastros no Drive.")
    except Exception as e:
        print(f"\n❌ Erro: {e}")

if __name__ == '__main__':
    gerar_token()
