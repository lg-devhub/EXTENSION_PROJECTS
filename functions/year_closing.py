"""
year_closing.py
---------------
Módulo responsável pelo processo de encerramento do ano letivo.

Fluxo:
1. Para cada catequisando com status 'Aprovado':
   - Coleta os dados para a planilha consolidada do curso.
2. Gera uma planilha .csv consolidada para Eucaristia e outra para Crisma.
3. Faz o upload das planilhas para as pastas correspondentes no Google Drive.
4. Após todos os uploads, apaga do banco:
   - Mensagens, Documentos, Catequisandos, Turmas, Comunicados, Cronogramas.
   - Mantém: Usuários (admins e professores) e Configurações.
"""

import os
import tempfile
import csv
from datetime import datetime
from functions.google_drive import buscar_ou_criar_pasta, upload_arquivo, PASTA_EUCARISTIA_ID, PASTA_CRISMA_ID
from functions.eucaristia_Cadastro import formatar_nome_arquivo


def _safe_csv(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return chr(39) + value
    return value


def gerar_csv_alunos(alunos_com_dados, curso, ano):
    """
    Gera um arquivo CSV consolidado com todos os alunos de um determinado curso.
    Retorna o caminho do arquivo temporário gerado.
    """
    header = [
        'ID', 'Nome', 'Data Nasc.', 'CPF', 'RG', 'Curso', 'Batizado', 
        'Instituição', 'Série/Ano', 'Telefone Aluno', 'Observações',
        'Responsável', 'CPF Responsável', 'Telefone Responsável', 'Email Responsável',
        'Endereço', 'Bairro', 'Cidade', 'Estado', 'CEP'
    ]

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow(header)

        for item in alunos_com_dados:
            aluno = item['aluno']
            resp = item['responsavel']
            end = item['endereco']

            if aluno.curso != curso:
                continue

            writer.writerow([_safe_csv(v) for v in [
                aluno.id, aluno.nome, aluno.idade, aluno.cpf or '', aluno.rg or '', aluno.curso, aluno.batizado or '',
                aluno.instituicao_ensino or '', aluno.serie_ano_grau or '', aluno.telefone_aluno or '', aluno.observacoes or '',
                resp.nome_responsavel if resp else '', resp.cpf_responsavel if resp else '', 
                resp.telefone_responsavel if resp else '', resp.email_responsavel if resp else '',
                end.endereco if end else '', end.bairro if end else '', 
                end.cidade if end else '', end.estado if end else '', end.cep if end else ''
            ]])
        
        return f.name


def arquivar_ano(ano, alunos_aprovados_com_dados):
    """
    Orquestra o arquivamento de todos os alunos aprovados para o Google Drive.

    Parâmetros:
        ano (int): Ano letivo a ser arquivado (ex: 2026).
        alunos_aprovados_com_dados (list): Lista de dicts com chaves:
            'aluno', 'responsavel', 'endereco', 'documentos'

    Retorna:
        dict: { 'sucesso': int, 'erros': list[str], 'total': int }
    """
    resultado = {'sucesso': 0, 'erros': [], 'total': len(alunos_aprovados_com_dados)}
    
    # IDs de pastas de ano para upload consolidado do CSV
    pastas_ano = {'Eucaristia': None, 'Crisma': None}

    resultado = {'sucesso': 0, 'erros': [], 'total': len(alunos_aprovados_com_dados)}
    
    # IDs de pastas de ano para upload consolidado do CSV
    pastas_ano = {'Eucaristia': None, 'Crisma': None}

    # Passo 1: Localiza ou cria as pastas de ano para cada curso presente
    for item in alunos_aprovados_com_dados:
        aluno = item['aluno']
        try:
            pasta_raiz_id = PASTA_EUCARISTIA_ID if aluno.curso == 'Eucaristia' else PASTA_CRISMA_ID
            pasta_ano_id = buscar_ou_criar_pasta(str(ano), pasta_raiz_id)
            if pasta_ano_id:
                pastas_ano[aluno.curso] = pasta_ano_id
        except Exception as e:
            print(f"Erro ao preparar pastas para {aluno.curso}: {e}")

    # Passo 2: GERAÇÃO E UPLOAD DAS PLANILHAS CONSOLIDADAS (O Coração do Arquivamento agora)
    for curso, pasta_id in pastas_ano.items():
        if not pasta_id:
            continue
        
        try:
            print(f"Gerando planilha consolidada para {curso}...")
            caminho_csv = gerar_csv_alunos(alunos_aprovados_com_dados, curso, ano)
            nome_csv_drive = f"Relatorio_Geral_{curso}_{ano}.csv"
            
            res_csv = upload_arquivo(caminho_csv, nome_csv_drive, pasta_id)
            
            try: os.remove(caminho_csv)
            except: pass
            
            if res_csv:
                print(f"[OK] Planilha {nome_csv_drive} enviada ao Drive.")
                # Como agora não há mais fichas individuais, contamos o sucesso baseado na planilha
                resultado['sucesso'] += 1 
            else:
                print(f"[!] Falha ao enviar planilha {nome_csv_drive}.")
                resultado['erros'].append(f"Falha ao enviar planilha consolidada de {curso}")
                
        except Exception as e:
            msg = f"Erro ao processar planilha de {curso}: {e}"
            print(f"[!] {msg}")
            resultado['erros'].append(msg)

    # Ajusta o total para refletir que agora o objetivo são as planilhas consolidadas
    resultado['total'] = len({item['aluno'].curso for item in alunos_aprovados_com_dados})
    
    return resultado


def resetar_banco_letivo(database, models):
    """
    Apaga todos os dados do ano letivo do banco.
    Preserva: Usuários (admins e professores) e Configurações.
    Apaga: Mensagens, Documentos, Catequisandos, Turmas, Comunicados, Cronogramas.
    
    Parâmetros:
        database: instância do SQLAlchemy
        models: módulo models importado pelo chamador
    """
    try:
        # Ordem importa por causa das FKs
        database.session.query(models.Mensagem).delete()
        database.session.query(models.Documento).delete()
        database.session.query(models.Catequisando).delete()
        database.session.query(models.Endereco).delete()
        database.session.query(models.Responsavel).delete()
        database.session.query(models.Turma).delete()
        database.session.query(models.Comunicado).delete()
        database.session.query(models.Cronograma).delete()
        
        # Exclui todos os logins de pais/alunos (nível 1). Mantém apenas Admin(2) e Prof(3)
        database.session.query(models.Usuario).filter(models.Usuario.nivel == 1).delete(synchronize_session=False)
        
        database.session.commit()
        return True
    except Exception as e:
        database.session.rollback()
        print(f"[ERRO] Falha ao resetar banco: {e}")
        raise e
