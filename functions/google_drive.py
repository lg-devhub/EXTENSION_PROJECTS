from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from googleapiclient.http import MediaFileUpload
import os
import mimetypes
import traceback

# ==========================================
# CONFIGURAÇÕES DE AUTENTICAÇÃO OAUTH2
# ==========================================
# Credenciais carregadas do arquivo .env (nunca hardcoded)
CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
REFRESH_TOKEN = os.getenv("GOOGLE_REFRESH_TOKEN", "")

# IDs de Pastas Raiz (Google Drive)
PASTA_EUCARISTIA_ID = os.getenv("PASTA_EUCARISTIA_ID", "1jr5m6ZiM7TClaVaJe-E5rXBYen1bKKRO")
PASTA_CRISMA_ID = os.getenv("PASTA_CRISMA_ID", "1Bwxf2w-Ohb8o8kB6cklSj1wMTILLehGm")

def get_drive_service():
    """
    Autentica e retorna o serviço do Google Drive.
    Utiliza o Refresh Token para obter acesso permanente sem intervenção manual.
    """
    try:
        creds = Credentials(
            None,
            refresh_token=REFRESH_TOKEN,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET
        )
        return build('drive', 'v3', credentials=creds)
    except Exception as e:
        error_msg = f"ERRO DE AUTENTICAÇÃO NO DRIVE: {e}\n"
        print(error_msg)
        with open("drive_error_log.txt", "a", encoding="utf-8") as f: f.write(error_msg)
        return None

def buscar_ou_criar_pasta(nome, parent_id=None):
    """
    Gerencia a hierarquia de pastas no Drive.
    Busca uma pasta por nome dentro de um diretório pai. Se não existir, cria.
    """
    service = get_drive_service()
    if not service: return None

    try:
        # Escapa aspas simples e barras invertidas para evitar quebra/injeção na query do Drive
        safe_nome = str(nome).replace("\\", "\\\\").replace("'", "\\'")
        query = f"name = '{safe_nome}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        if parent_id:
            safe_parent = str(parent_id).replace("\\", "\\\\").replace("'", "\\'")
            query += f" and '{safe_parent}' in parents"

        resultado = service.files().list(q=query, fields="files(id, name)").execute()
        arquivos = resultado.get('files', [])

        # Se a pasta já existir, retorna o ID dela
        if arquivos:
            return arquivos[0]['id']

        # Caso contrário, cria a pasta
        metadata = {
            'name': nome,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        if parent_id:
            metadata['parents'] = [parent_id]

        pasta = service.files().create(body=metadata, fields='id').execute()
        return pasta.get('id')
    except Exception as e:
        error_msg = f"ERRO AO GERENCIAR PASTA '{nome}': {e}\n"
        print(error_msg)
        with open("drive_error_log.txt", "a", encoding="utf-8") as f: f.write(error_msg)
        return None

def upload_arquivo(caminho_local, nome_drive, pasta_id):
    """
    Realiza o upload físico do arquivo local para o Google Drive.
    Retorna o dicionário com ID e webViewLink (link público para visualização).
    """
    service = get_drive_service()
    if not service: return None

    # Detecta automaticamente o tipo de arquivo (jpg, png, pdf, etc)
    mime = mimetypes.guess_type(caminho_local)[0] or 'application/octet-stream'

    file_metadata = {
        'name': nome_drive,
        'parents': [pasta_id]
    }
    
    try:
        media = MediaFileUpload(caminho_local, mimetype=mime, resumable=False)
        
        # Envia o arquivo e solicita o link de visualização web
        arquivo = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id, webViewLink'
        ).execute()

        # Torna o arquivo público para visualização (necessário para o Render/Usuário ver)
        try:
            service.permissions().create(
                fileId=arquivo.get('id'),
                body={'type': 'anyone', 'role': 'reader'}
            ).execute()
        except Exception as perm_err:
            print(f"Aviso: Não foi possível definir permissões públicas: {perm_err}")
        
        return arquivo
    except Exception as e:
        error_msg = f"ERRO GERAL NO UPLOAD DO ARQUIVO '{nome_drive}': {e}\n"
        print(error_msg)
        with open("drive_error_log.txt", "a", encoding="utf-8") as f: f.write(error_msg)
        return None