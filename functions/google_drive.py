from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from googleapiclient.http import MediaFileUpload
import os
import mimetypes
import traceback

# ==========================================
# CONFIGURAÇÕES DE AUTENTICAÇÃO OAUTH2
# ==========================================
# Estes dados permitem que o sistema use o espaço de armazenamento da conta Google.
CLIENT_ID = "397693327250-lpv4git6joognet6kv7cm1f0alr1oltv.apps.googleusercontent.com"
CLIENT_SECRET = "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"
REFRESH_TOKEN = "1//04vgHMMvvvoDECgYIARAAGAQSNwF-L9Irggtf5dwa0Ao30s3xRzXGhd49omDRV3DxuQOhLJMPlULnmW97BUWQgMO6gJ3EN6gzZ8U"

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
        print(f"ERRO DE AUTENTICAÇÃO NO DRIVE: {e}")
        return None

def buscar_ou_criar_pasta(nome, parent_id=None):
    """
    Gerencia a hierarquia de pastas no Drive.
    Busca uma pasta por nome dentro de um diretório pai. Se não existir, cria.
    """
    service = get_drive_service()
    if not service: return None

    try:
        # Define a query de busca (nome exato, apenas pastas, não deletadas)
        query = f"name = '{nome}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        if parent_id:
            query += f" and '{parent_id}' in parents"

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
        print(f"ERRO AO GERENCIAR PASTA '{nome}': {e}")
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
        
        return arquivo
    except Exception as e:
        print(f"FALHA NO UPLOAD DO ARQUIVO: {traceback.format_exc()}")
        return None