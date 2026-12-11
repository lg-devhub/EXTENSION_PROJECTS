import io
import os
import tempfile
import unittest
from datetime import date
from unittest.mock import patch
from pathlib import Path

# Never use a configured real database or drive.
os.environ.update(DATABASE_URL='sqlite:///:memory:', SECRET_KEY='isolated-test-key',
                  FLASK_ENV='development', GOOGLE_CLIENT_ID='', GOOGLE_CLIENT_SECRET='',
                  GOOGLE_REFRESH_TOKEN='', ADMIN_EMAIL='', ADMIN_PASSWORD='')
os.environ.pop('RENDER', None)
from app import app
from database import database
from models import Usuario, Catequisando, Turma, Documento, Configuracao, Comunicado, Mensagem
from werkzeug.security import generate_password_hash

class PortalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        app.config.update(TESTING=True, UPLOAD_FOLDER=self.tmp.name)
        with app.app_context():
            database.drop_all()
            database.create_all()
            for i, nivel in enumerate((1,2,3,1,3),1):
                database.session.add(Usuario(id=i,nome=f'Pessoa {i}',email=f'p{i}@example.test',
                    codigo=str(i),nivel=nivel,senha=generate_password_hash('teste123')))
            database.session.commit()
        self.client = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def login(self, id=1):
        self.client.get('/')
        self.assertEqual(self.post('/', {'email':f'p{id}@example.test','senha':'teste123'}).status_code,302)

    def token(self):
        with self.client.session_transaction() as s:
            return s['csrf_token']

    def post(self, url, data=None, json=None):
        # Login rotates the session; GET a page to generate the next token.
        with self.client.session_transaction() as s:
            exists = 'csrf_token' in s
        if not exists: self.client.get('/')
        if json is not None:
            return self.client.post(url,json=json,headers={'X-CSRFToken':self.token()})
        return self.client.post(url,data={**(data or {}),'csrf_token':self.token()})

    def form(self, course='Eucaristia', name='Aluno Exemplo', uploads=True):
        age=11 if course=='Eucaristia' else 16
        d=dict(nome=name,data_nascimento=f'{date.today().year-age-1}-12-31',batizado='Não',
            nivel_ensino='fundamental',instituicao_ensino='Escola Exemplo',serie_ano_grau='6º ano',
            nome_responsavel='Responsável fictício',cpf_responsavel='000.000.000-00',
            telefone_responsavel='(12) 00000-0000',email_responsavel='familia@example.test',
            cep='12000-000',endereco='Rua Exemplo, 10',bairro='Centro',cidade='Taubaté',estado='SP',aceite_termos='on')
        if uploads and course=='Eucaristia':
            for field in ('foto','doc_id','comprovante'):
                d[field]=(io.BytesIO(b'%PDF-1.4\n'), field+'.pdf')
        return d

    def aluno(self, id=1, curso='Eucaristia', status='Aprovado', turma=None):
        with app.app_context():
            a=Catequisando(id=id,id_usuario=1,nome=f'Aluno {id}',idade=f'{date.today().year-11}-01-01',
                curso=curso,status=status,id_turma=turma,batizado='Não')
            database.session.add(a)
            database.session.commit()

    def test_login_permissions_logout_csrf(self):
        self.assertEqual(self.client.get('/admin/dashboard').status_code,302)
        self.login()
        self.assertEqual(self.client.get('/admin/dashboard').status_code,403)
        self.assertEqual(self.client.post('/logout').status_code,400)
        self.assertEqual(self.post('/logout').status_code,302)
        self.assertEqual(self.client.get('/dashboard.html').status_code,302)

    def test_registration(self):
        r=self.post('/registrar',dict(nome='Nova Pessoa',email='nova@example.test',senha='teste123',confirmar_senha='teste123'))
        self.assertEqual(r.status_code,302)
        with app.app_context(): self.assertEqual(Usuario.query.filter_by(email='nova@example.test').count(),1)

    def test_eucaristia_create_list_edit_delete(self):
        self.login()
        self.assertEqual(self.post('/cadastrar_Eucaristia',self.form()).status_code,302)
        self.assertEqual(self.client.get('/verificar_situacao').status_code,200)
        self.assertEqual(self.client.get('/minha_ficha/1').status_code,200)
        self.assertEqual(self.client.get('/editar_aluno/1').status_code,200)
        self.assertEqual(self.post('/editar_aluno/1',self.form(name='Nome atualizado',uploads=False)).status_code,302)
        with app.app_context(): self.assertEqual(database.session.get(Catequisando,1).nome,'Nome atualizado')
        self.login(2)
        self.assertEqual(self.client.get('/admin/alunos_catequese').status_code,200)
        self.assertEqual(self.post('/admin/alunos/excluir/1').status_code,302)
        with app.app_context(): self.assertEqual(Catequisando.query.count(),0); self.assertEqual(Documento.query.count(),0)

    def test_crisma_and_responsavel_per_student(self):
        self.login()
        self.assertEqual(self.post('/cadastrar_Eucaristia',self.form()).status_code,302)
        f=self.form('Crisma'); f['nome_responsavel']='Outro responsável'
        self.assertEqual(self.post('/cadastrar_Crisma',f).status_code,302)
        with app.app_context():
            self.assertEqual(database.session.get(Catequisando,2).get_responsavel().nome_responsavel,'Outro responsável')
        self.assertEqual(self.client.get('/minha_ficha/2').status_code,200)

    def test_invalid_forms(self):
        self.login()
        for changes in ({'data_nascimento':'2030-01-01'}, {'aceite_termos':''}, {'nome':''}, {'foto':(io.BytesIO(b'fake'),'foto.png')}):
            self.assertEqual(self.post('/cadastrar_Eucaristia',{**self.form(),**changes}).status_code,400)
        with app.app_context(): self.assertEqual(Catequisando.query.count(),0)

    def test_closed_enrollment(self):
        self.login()
        with app.app_context():
            database.session.add(Configuracao(chave='acesso_liberado',valor='false')); database.session.commit()
        self.assertEqual(self.post('/cadastrar_Eucaristia',self.form()).status_code,400)

    def test_document_review_and_privacy(self):
        self.login()
        self.assertEqual(self.post('/cadastrar_Eucaristia',self.form()).status_code,302)
        with app.app_context():
            doc=Documento.query.first(); path=doc.caminho_arquivo; docid=doc.id
        with self.client.get('/'+path) as response: self.assertEqual(response.status_code,200)
        self.login(4)
        self.assertEqual(self.client.get('/'+path).status_code,403)
        self.assertEqual(self.client.get('/static/'+path).status_code,403)
        self.assertEqual(self.client.get('/minha_ficha/1').status_code,403)
        self.login(2)
        self.assertTrue(self.post(f'/admin/atualizar_documento_status/{docid}',json={'status':'aprovado'}).json['success'])
        self.assertEqual(self.post('/admin/finalizar_ficha/1',{'acao':'aprovar'}).status_code,302)
        with app.app_context(): self.assertEqual(database.session.get(Catequisando,1).status,'Aprovado')

    def test_turmas_crud_and_capacity(self):
        self.login(2)
        self.assertEqual(self.post('/admin/turmas/api/create',json={'nome':'A','tipo':'invalid','capacidade':1}).status_code,400)
        self.assertEqual(self.post('/admin/turmas/api/create',json={'nome':'A','tipo':'eucaristia','capacidade':1,'id_professor':1}).status_code,400)
        r=self.post('/admin/turmas/api/create',json={'nome':'A','tipo':'eucaristia','capacidade':1,'id_professor':3})
        tid=r.json['id']
        for i in range(1,4): self.aluno(i)
        self.assertTrue(self.post('/admin/turmas/api/auto_distribute',json={'curso':'eucaristia'}).json['success'])
        with app.app_context(): self.assertEqual(len(database.session.get(Turma,tid).alunos),1)
        self.assertEqual(self.client.get('/admin/turmas').status_code,200)
        self.assertTrue(self.post(f'/admin/turmas/api/update/{tid}',json={'nome':'Turma B','capacidade':2}).json['success'])
        self.assertTrue(self.post(f'/admin/turmas/api/delete/{tid}').json['success'])
        with app.app_context(): self.assertEqual(Turma.query.count(),0)

    def test_manual_allocation_and_chat(self):
        self.aluno()
        with app.app_context():
            database.session.add(Turma(id=1,nome='A',tipo='Eucaristia',capacidade=2,id_professor=3))
            database.session.add(Turma(id=2,nome='B',tipo='Crisma Jovem',capacidade=2,id_professor=5))
            database.session.commit()
        self.login(2)
        self.assertEqual(self.post('/admin/turmas/api/move_student',json={'aluno_id':1,'turma_id':2}).status_code,400)
        self.assertTrue(self.post('/admin/turmas/api/move_student',json={'aluno_id':1,'turma_id':1}).json['success'])
        self.login(1)
        self.assertTrue(self.post('/chat/enviar',{'id_catequisando':1,'texto':'Olá'}).json['success'])
        self.login(3)
        self.assertEqual(self.client.get('/chat/1').status_code,200)
        self.login(5)
        self.assertEqual(self.client.get('/chat/1').status_code,403)

    def test_admin_entities_and_views(self):
        self.login(2)
        for path in ['/admin/dashboard','/admin/turmas','/admin/mural','/admin/configuracoes','/admin/crismandos']:
            self.assertEqual(self.client.get(path).status_code,200,path)
        self.assertTrue(self.post('/admin/adicionar_membro',json=dict(nome='Catequista',email='cat@example.test',senha='teste123',nivel=3)).json['success'])
        with app.app_context(): id=Usuario.query.filter_by(email='cat@example.test').first().id
        self.assertTrue(self.post(f'/admin/deletar_membro/{id}').json['success'])
        self.assertEqual(self.post('/admin/mural/post',dict(titulo='Aviso teste',contexto='comunicados',conteudo='Mensagem',destinatario='todos')).status_code,302)
        self.assertEqual(self.post('/admin/comunicados/deletar/1').status_code,302)
        self.assertEqual(self.post('/admin/salvar_limites',json={'vagas_eucaristia':-1}).status_code,400)
        self.assertTrue(self.post('/admin/salvar_limites',json={'vagas_eucaristia':10}).json['success'])

    def test_year_closing_partial_failure(self):
        self.aluno()
        self.login(2)
        with patch('functions.year_closing.arquivar_ano',return_value={'sucesso':1,'total':2,'erros':['Falha']}):
            self.assertFalse(self.post('/admin/fechar_ano',json={'confirmacao':'CONFIRMAR'}).json['success'])
        with app.app_context(): self.assertEqual(Catequisando.query.count(),1)

    def test_all_user_teacher_views(self):
        self.login()
        for path in ['/dashboard.html','/selecionar_Catequese','/cadastro_Eucaristia','/cadastro_Crisma','/verificar_situacao','/mural','/usuario/comunicacao']:
            self.assertEqual(self.client.get(path).status_code,200,path)
        self.login(3)
        for path in ['/professor/dashboard','/professor/turmas','/professor/mural','/professor/comunicacao']:
            self.assertEqual(self.client.get(path).status_code,200,path)

    def test_wrong_login_duplicate_registration_and_remember(self):
        self.assertEqual(self.post('/', {'email':'p1@example.test','senha':'incorreta'}).status_code,200)
        self.assertEqual(self.client.get('/dashboard.html').status_code,302)
        self.assertIn('em uso',self.post('/registrar',dict(nome='Duplicado',email='p1@example.test',senha='teste123',confirmar_senha='teste123')).get_data(as_text=True))
        self.assertEqual(self.post('/', {'email':'p1@example.test','senha':'teste123','lembrar':'on'}).status_code,302)
        self.assertTrue(self.client.get_cookie('remember_token'))
        self.assertEqual(self.post('/logout').status_code,302)
        self.assertIsNone(self.client.get_cookie('remember_token'))

    def test_adult_crisma_without_responsavel_fields(self):
        self.login()
        f=self.form('Crisma')
        f['data_nascimento']=f'{date.today().year-25}-01-01'
        for key in ('nome_responsavel','cpf_responsavel','telefone_responsavel','email_responsavel'): f.pop(key)
        self.assertEqual(self.post('/cadastrar_Crisma',f).status_code,302)
        with app.app_context():
            a=Catequisando.query.first()
            self.assertEqual(a.get_responsavel().nome_responsavel,a.nome)

    def test_invalid_json_and_explicit_role(self):
        self.login(2)
        self.assertEqual(self.post('/admin/turmas/api/create',json=[]).status_code,400)
        self.assertEqual(self.client.get('/cadastro_Eucaristia').status_code,403)
        self.assertEqual(self.post('/admin/reset-banco-secreto').status_code,403)

    def test_status_read_does_not_mutate_and_document_approval(self):
        self.login()
        self.assertEqual(self.post('/cadastrar_Eucaristia',self.form()).status_code,302)
        self.login(2)
        with app.app_context(): ids=[d.id for d in Documento.query.all()]
        for id in ids: self.assertTrue(self.post(f'/admin/atualizar_documento_status/{id}',json={'status':'aprovado'}).json['success'])
        self.assertIn('Em Análise',self.client.get('/admin/alunos_catequese').get_data(as_text=True))
        with app.app_context(): self.assertEqual(Catequisando.query.first().status,'analise')
        self.assertEqual(self.post('/admin/finalizar_ficha/1',{'acao':'aprovar'}).status_code,302)
        self.client.get('/admin/alunos_catequese')
        with app.app_context(): self.assertEqual(Catequisando.query.first().status,'Aprovado')

    def test_cronograma_file_audience(self):
        self.login(2)
        self.assertEqual(self.post('/admin/mural/post',dict(titulo='Agenda',contexto='cronograma',curso='Geral',tipo_item='arquivo',destinatario='professores',arquivo=(io.BytesIO(b'%PDF-1.4'), 'agenda.pdf'))).status_code,302)
        from models import Cronograma
        with app.app_context(): path=Cronograma.query.first().caminho_arquivo
        self.login(1)
        self.assertEqual(self.client.get('/'+path).status_code,403)
        self.login(3)
        with self.client.get('/'+path) as response: self.assertEqual(response.status_code,200)
        self.login(2)
        self.assertEqual(self.post('/admin/cronograma/deletar/1').status_code,302)
        self.assertFalse((Path(self.tmp.name)/path.removeprefix('uploads/')).exists())

    def test_year_closing_full_and_pending(self):
        self.aluno(status='analise')
        self.login(2)
        with patch('functions.year_closing.arquivar_ano') as mocked:
            self.assertEqual(self.post('/admin/fechar_ano',json={'confirmacao':'CONFIRMAR'}).status_code,409)
            mocked.assert_not_called()
        with app.app_context():
            Catequisando.query.first().status='Aprovado'; database.session.commit()
        with patch('functions.year_closing.arquivar_ano',return_value={'sucesso':1,'total':1,'erros':[]}):
            self.assertTrue(self.post('/admin/fechar_ano',json={'confirmacao':'CONFIRMAR'}).json['success'])
        with app.app_context():
            self.assertEqual(Catequisando.query.count(),0)
            self.assertEqual(Usuario.query.filter_by(nivel=1).count(),0)
            self.assertEqual(Usuario.query.filter_by(nivel=2).count(),1)

if __name__ == '__main__': unittest.main()
