from flask import request, redirect, url_for, flash
from database import database
from models import Documento, Catequisando
from flask_login import login_required, current_user
import os
from werkzeug.utils import secure_filename

import os
from flask import request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from database import database
from models import Documento, Catequisando
from datetime import datetime

def upload_arquivo(doc_id):
    doc = Documento.query.get_or_404(doc_id)
    cate = Catequisando.query.get(doc.id_catequisando)
    
    arquivo = request.files.get('documento')
    
    if arquivo and arquivo.filename != '':
        
        extensao = os.path.splitext(arquivo.filename)[1]
        nome_limpo = f"{cate.id}_{doc.nome_documento}_{cate.nome}{extensao}"
        
        pasta_curso = "Eucaristia" if cate.curso == "Eucaristia" else "Crisma_ou_Crisma_maiores_de_idade"
        
        diretorio = os.path.join('storage', 'documentos', pasta_curso, doc.nome_documento)
        
        os.makedirs(diretorio, exist_ok=True)
        
        caminho_final = os.path.join(diretorio, nome_limpo)

        try:
            arquivo.save(caminho_final)

            doc.caminho_arquivo = caminho_final
            doc.tipo_documento = "Recebido" 
            doc.data_entrega = datetime.now()
            
            database.session.commit()
            
            flash(f'Documento {doc.nome_documento} enviado com sucesso!')
        except Exception as e:
            database.session.rollback()
            flash(f'Erro ao salvar: {e}')
            
    return redirect(url_for('home'))