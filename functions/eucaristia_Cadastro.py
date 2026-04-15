from flask import render_template, request, redirect, url_for, flash
from flask_login import current_user
from database import database
from models import Catequisando, Endereco, Responsavel

def eucaristia_Cadastro():
    if request.method == 'POST':
        try:
            # 1. Criar o Responsável e dar COMMIT imediato para gerar o ID
            novo_Responsavel = Responsavel(
                id_usuario=current_user.id,
                nome_responsavel=request.form.get('nome_responsavel'),
                cpf_responsavel=request.form.get('cpf_responsavel'),
                # IMPORTANTE: Os nomes abaixo devem ser iguais ao 'name' no HTML
                telefone_responsavel=request.form.get('telefone_responsavel'),
                email_responsavel=request.form.get('email_responsavel')
            )
            database.session.add(novo_Responsavel)
            database.session.commit() # <--- Garante que o ID seja gerado agora

            # 2. Criar o Endereço usando o ID gerado acima
            novo_Endereco = Endereco(
                id_responsavel=novo_Responsavel.id,
                endereco=request.form.get('endereco'),
                bairro=request.form.get('bairro'),
                cidade=request.form.get('cidade'),
                estado=request.form.get('estado'),
                cep=request.form.get('cep')
            )

            # 3. Criar o Catequisando
            novo_Catequisando = Catequisando(
                id_usuario=current_user.id,
                nome=request.form.get('nome'),
                idade=request.form.get('data_nascimento'),
                curso="Eucaristia", # Ou "Crisma" no outro ficheiro
                cpf=request.form.get('cpf'),
                rg=request.form.get('rg'),
                batizado=request.form.get('batizado')
            )

            database.session.add(novo_Endereco)
            database.session.add(novo_Catequisando)
            database.session.commit()
            
            print("SUCESSO: Tudo salvo corretamente!")
            return redirect(url_for('verificar_situacao'))

        except Exception as e:
            database.session.rollback()
            print(f"ERRO CRÍTICO: {e}")
            return f"Erro ao salvar: {e}", 500

    return render_template('pages/cadastro_Eucaristia.html')