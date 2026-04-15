from flask import render_template, request, redirect, url_for, flash
from flask_login import current_user
from database import database
from models import Catequisando, Endereco, Responsavel

def crisma_Cadastro():
    if request.method == 'POST':
        try:
            # 1. Responsável - Usamos commit() para gerar o ID imediatamente
            novo_Responsavel = Responsavel(
                id_usuario=current_user.id,
                nome_responsavel=request.form.get('nome_responsavel'),
                cpf_responsavel=request.form.get('cpf_responsavel'),
                telefone_responsavel=request.form.get('telefone_responsavel'),
                email_responsavel=request.form.get('email_responsavel')
            )
            database.session.add(novo_Responsavel)
            database.session.commit() # <--- Garante o ID para o próximo passo

            # 2. Endereço
            novo_Endereco = Endereco(
                id_responsavel=novo_Responsavel.id,
                endereco=request.form.get('endereco'),
                bairro=request.form.get('bairro'),
                cidade=request.form.get('cidade'),
                estado=request.form.get('estado'),
                cep=request.form.get('cep')
            )

            # 3. Catequisando (Curso definido como Crisma)
            novo_Crisma = Catequisando(
                id_usuario=current_user.id,
                nome=request.form.get('nome'),
                idade=request.form.get('data_nascimento'),
                curso="Crisma",
                cpf=request.form.get('cpf'),
                rg=request.form.get('rg'),
                batizado=request.form.get('batizado')
            )

            database.session.add(novo_Endereco)
            database.session.add(novo_Crisma)
            database.session.commit()
            
            print("SUCESSO: Cadastro de Crisma realizado!")
            return redirect(url_for('verificar_situacao'))

        except Exception as e:
            database.session.rollback()
            print(f"ERRO NA CRISMA: {e}")
            return f"Erro ao salvar Crisma: {e}", 500

    return render_template('pages/cadastro_Crisma.html')