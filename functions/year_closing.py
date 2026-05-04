"""
year_closing.py
---------------
Módulo responsável pelo processo de encerramento do ano letivo.

Fluxo:
1. Para cada catequisando com status 'Aprovado':
   - Gera um arquivo .txt com a ficha completa de dados.
   - Faz o upload para a mesma pasta do Google Drive onde seus documentos já estão.
2. Após todos os uploads, apaga do banco:
   - Mensagens, Documentos, Catequisandos, Turmas, Comunicados, Cronogramas.
   - Mantém: Usuários (admins e professores) e Configurações.
"""

import os
import tempfile
from datetime import datetime
from functions.google_drive import buscar_ou_criar_pasta, upload_arquivo, PASTA_EUCARISTIA_ID, PASTA_CRISMA_ID
from functions.eucaristia_Cadastro import formatar_nome_arquivo


def gerar_ficha_txt(aluno, responsavel, endereco, documentos, ano):
    """
    Gera o conteúdo da ficha do aluno como texto formatado.
    Retorna uma string com o conteúdo completo.
    """
    linhas = []
    sep = "=" * 55

    linhas.append(sep)
    linhas.append(f"  FICHA DE CADASTRO — ANO LETIVO {ano}")
    linhas.append(f"  Paróquia Sagrada Família")
    linhas.append(sep)
    linhas.append("")

    # Dados do Aluno
    linhas.append("[ DADOS DO CATEQUIZANDO ]")
    linhas.append(f"  Nome Completo    : {aluno.nome}")
    linhas.append(f"  Data Nasc.       : {aluno.idade}")
    linhas.append(f"  CPF              : {aluno.cpf or '—'}")
    linhas.append(f"  RG               : {aluno.rg or '—'}")
    linhas.append(f"  Curso            : {aluno.curso}")
    linhas.append(f"  Batizado         : {aluno.batizado or '—'}")
    linhas.append(f"  Instituição      : {aluno.instituicao_ensino or '—'}")
    linhas.append(f"  Série/Ano        : {aluno.serie_ano_grau or '—'}")
    if aluno.telefone_aluno:
        linhas.append(f"  Telefone (aluno) : {aluno.telefone_aluno}")
    if aluno.observacoes:
        linhas.append(f"  Observações      : {aluno.observacoes}")
    linhas.append("")

    # Dados do Responsável
    if responsavel:
        linhas.append("[ RESPONSÁVEL ]")
        linhas.append(f"  Nome      : {responsavel.nome_responsavel}")
        linhas.append(f"  CPF       : {responsavel.cpf_responsavel}")
        linhas.append(f"  Telefone  : {responsavel.telefone_responsavel}")
        linhas.append(f"  E-mail    : {responsavel.email_responsavel}")
        linhas.append("")

    # Endereço
    if endereco:
        linhas.append("[ ENDEREÇO ]")
        linhas.append(f"  Logradouro : {endereco.endereco}")
        linhas.append(f"  Bairro     : {endereco.bairro}")
        linhas.append(f"  Cidade     : {endereco.cidade} / {endereco.estado}")
        linhas.append(f"  CEP        : {endereco.cep}")
        linhas.append("")

    # Documentos
    if documentos:
        linhas.append("[ DOCUMENTOS ENVIADOS ]")
        for i, doc in enumerate(documentos, 1):
            status_label = doc.status or "—"
            linhas.append(f"  {i}. {doc.tipo_documento or doc.nome_documento} — Status: {status_label}")
        linhas.append("")

    # Rodapé
    linhas.append(sep)
    linhas.append(f"  Arquivado em: {datetime.now().strftime('%d/%m/%Y às %H:%M')}")
    linhas.append(sep)

    return "\n".join(linhas)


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

    for item in alunos_aprovados_com_dados:
        aluno = item['aluno']
        responsavel = item['responsavel']
        endereco = item['endereco']
        documentos = item['documentos']

        try:
            # Determina pasta raiz (Eucaristia ou Crisma)
            pasta_raiz_id = PASTA_EUCARISTIA_ID if aluno.curso == 'Eucaristia' else PASTA_CRISMA_ID

            # Navega/cria a hierarquia: raiz > ano > pasta individual do aluno
            pasta_ano_id = buscar_ou_criar_pasta(str(ano), pasta_raiz_id)
            if not pasta_ano_id:
                raise Exception(f"Falha ao acessar pasta do ano {ano} no Drive.")

            nome_pasta_aluno = f"{aluno.id}_{formatar_nome_arquivo(aluno.nome)}"
            pasta_aluno_id = buscar_ou_criar_pasta(nome_pasta_aluno, pasta_ano_id)
            if not pasta_aluno_id:
                raise Exception(f"Falha ao acessar pasta do aluno '{aluno.nome}' no Drive.")

            # Gera conteúdo do .txt
            conteudo_txt = gerar_ficha_txt(aluno, responsavel, endereco, documentos, ano)

            # Salva temporariamente em disco para fazer upload
            with tempfile.NamedTemporaryFile(
                mode='w', suffix='.txt', delete=False,
                encoding='utf-8', prefix=f"ficha_{aluno.id}_"
            ) as f:
                f.write(conteudo_txt)
                caminho_temp = f.name

            # Nome do arquivo no Drive
            nome_drive = f"FICHA_{formatar_nome_arquivo(aluno.nome).upper()}_{ano}.txt"

            # Faz o upload para a pasta do aluno
            res = upload_arquivo(caminho_temp, nome_drive, pasta_aluno_id)

            # Limpa arquivo temporário independente do resultado
            try:
                os.remove(caminho_temp)
            except Exception:
                pass

            if not res:
                raise Exception(f"Upload da ficha de '{aluno.nome}' retornou vazio.")

            resultado['sucesso'] += 1
            print(f"[OK] Ficha de '{aluno.nome}' arquivada no Drive.")

        except Exception as e:
            msg = f"Erro ao arquivar '{aluno.nome}': {str(e)}"
            resultado['erros'].append(msg)
            print(f"[ERRO] {msg}")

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
        database.session.query(models.Endereco).delete()
        database.session.query(models.Responsavel).delete()
        database.session.query(models.Catequisando).delete()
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
