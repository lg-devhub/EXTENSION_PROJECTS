"""Validações de inscrições no servidor, independentes do JavaScript."""
import re
from flask import request
from flask_login import current_user
from models import Configuracao
from routes.utils import calcular_idade, DOCS_OBRIGATORIOS

def validar_inscricao(curso, edicao=False):
    f = request.form
    idade = calcular_idade(f.get('data_nascimento'))
    if idade is None or not (0 <= idade <= 120) or (not edicao and not (10 <= idade <= 12 if curso == 'Eucaristia' else 13 <= idade <= 120)):
        return 'Data de nascimento incompatível com o curso (Eucaristia: 10 a 12; Crisma: a partir de 13 anos).'
    if not edicao:
        conf = Configuracao.query.filter_by(chave='acesso_liberado').first()
        if conf and conf.valor == 'false':
            return 'As inscrições estão temporariamente fechadas.'
        if not f.get('aceite_termos'):
            return 'Leia e aceite os termos e condições.'
    campos = {'nome': 100, 'endereco': 150, 'bairro': 150, 'cidade': 150, 'estado': 2, 'cep': 9}
    if idade < 18 or edicao:
        campos.update(nome_responsavel=100, cpf_responsavel=20, telefone_responsavel=150, email_responsavel=150)
    for campo, limite in campos.items():
        valor = f.get(campo, '').strip()
        if not valor or len(valor) > limite:
            return f'Preencha corretamente o campo {campo.replace("_", " ")}.'
    if not re.fullmatch(r'\d{5}-?\d{3}', f.get('cep','')):
        return 'Informe um CEP com 8 dígitos.'
    if f.get('email_responsavel') and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', f['email_responsavel']):
        return 'Informe um e-mail válido para o responsável.'
    if f.get('batizado') not in ('Sim', 'Não'):
        return 'Informe se o inscrito é batizado.'
    if not edicao and f.get('nivel_ensino') != 'Nenhuma' and not all(f.get(x,'').strip() for x in ('instituicao_ensino','serie_ano_grau')):
        return 'Informe a instituição e a série ou selecione Nenhuma.'
    for campo, limite in {'cpf':20,'rg':20,'telefone_aluno':20,'instituicao_ensino':150,'serie_ano_grau':50,'observacoes':10000}.items():
        if len(f.get(campo,'')) > limite:
            return f'O campo {campo.replace("_", " ")} é muito longo.'
    for campo, arquivo in request.files.items():
        if arquivo.filename and not validar_arquivo(arquivo):
            return f'Arquivo inválido em {campo}. Use PDF, JPG ou PNG.'
    # Eucaristia exige os três anexos básicos; Crisma permite complementar depois.
    if not edicao and curso == 'Eucaristia':
        for campo in ('foto','doc_id','comprovante'):
            if not request.files.get(campo):
                return 'Anexe a foto, o documento de identidade e o comprovante de endereço.'
    return None

def validar_arquivo(arquivo):
    ext = arquivo.filename.rsplit('.',1)[-1].lower()
    pos = arquivo.stream.tell()
    header = arquivo.stream.read(12)
    arquivo.stream.seek(pos)
    return (ext == 'pdf' and header.startswith(b'%PDF-') or
            ext in ('jpg','jpeg') and header.startswith(b'\xff\xd8\xff') or
            ext == 'png' and header.startswith(b'\x89PNG\r\n\x1a\n'))
