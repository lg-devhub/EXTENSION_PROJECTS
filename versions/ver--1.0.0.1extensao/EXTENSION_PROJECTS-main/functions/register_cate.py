from flask import render_template, request, redirect, url_for
from database import database
from datetime import datetime,date
from models import Catequisando
from models import Documento
from flask_login import current_user
import os

def registrar_cate():
    if request.method == 'POST':
        nome = request.form.get('nome')
        data_nascimento_str = request.form.get('date')

        try:
            data_objeto = datetime.strptime(data_nascimento_str, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            data_objeto = datetime.now().date()

        hoje = date.today()
        idade_num = hoje.year - data_objeto.year - ((hoje.month, hoje.day) < (data_objeto.month, data_objeto.day))
        
        if idade_num >= 18:
            curso = "Crisma_Maiores_de_idade"
        elif 12 <= idade_num < 18:
            curso = "Crisma"
        elif 7 <= idade_num < 12:
            curso = "Eucaristia"
        else:
            curso = "Batismo ou Pré-Catequese"

        novo_catequisando = Catequisando(
            nome=nome,
            id_usuario=current_user.id,
            data_cadastro=data_objeto,
            idade=idade_num,
            curso=curso
        )

        try:
            database.session.add(novo_catequisando)
            database.session.flush()

            folder_name = f"{novo_catequisando.id}_{nome.replace(' ', '_')}"
            upload_path = os.path.join(os.getcwd(), 'templates/storage/Documentos', folder_name) 

            if not os.path.exists(upload_path):
                os.makedirs(upload_path)

            tipos_documentos = []
            if curso == "Eucaristia":
                tipos_documentos = ['Certidão de batismo', 'Certidão de nascimento ou RG', 'Comprovante de residência']
            elif curso in ["Crisma", "Crisma_Maiores_de_idade"]:
                tipos_documentos = ['Certidão de batismo', 'Certidão de nascimento ou RG', 'Lembrança da primeira eucaristia', 'Foto 3x4 recente', 'Comprovante de residência']
            
            for tipo in tipos_documentos:
                reserva_doc = Documento(
                    id_catequisando=novo_catequisando.id,
                    nome_documento=tipo,       
                    tipo_documento="Pendente", 
                    caminho_arquivo=upload_path,
                    data_entrega=hoje
                )
                database.session.add(reserva_doc)

            database.session.commit()
            return redirect(url_for('home')) 
            
        except Exception as e:
            database.session.rollback()
            print(f"Erro ao salvar: {e}")
            return "Erro ao processar o cadastro."

    return render_template('pages/register_cate.html')