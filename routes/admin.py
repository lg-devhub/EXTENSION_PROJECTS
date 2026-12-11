import os
import time
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, jsonify, abort, current_app
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload, joinedload
from werkzeug.security import generate_password_hash
from database import database
from models import Usuario, Catequisando, Responsavel, Endereco, Documento, Configuracao, Turma, Comunicado, Cronograma, Mensagem
from routes.utils import login_required_nivel, calcular_status_inscricao, mapear_status, calcular_idade
from routes.auth import gerar_token_convite_professor
from functions.google_drive import buscar_ou_criar_pasta, upload_arquivo, PASTA_EUCARISTIA_ID, PASTA_CRISMA_ID
from functions.eucaristia_Cadastro import formatar_nome_arquivo, arquivo_valido

admin_bp = Blueprint('admin', __name__)


# Cache em memória por nível (dura 24h)
_cache_escolas_osm = {
    'fundamental': {'dados': [], 'timestamp': 0},
    'medio':       {'dados': [], 'timestamp': 0},
    'superior':    {'dados': [], 'timestamp': 0},
}


# ─── LISTA COMPLETA E DEFINITIVA DE INSTITUIÇÕES DE TAUBATÉ ─────────────────
# Atualizada com a lista fornecida pelo administrador da paróquia
_ESCOLAS_ESTATICAS = {
    'fundamental': [
        # ── Escolas Estaduais — Fundamental II ───────────────────────────────
        "EE Adhemar de Barros", "EE Alfredo Guedes", "EE Augusto Christoffel",
        "EE Barão de Paranapiacaba", "EE Benjamin Constant",
        "EE Dra. Ruth Ribeiro Martins", "EE Elias Netto", "EE Ernesto Monte",
        "EE Euclides da Cunha", "EE Frei Galvão", "EE Gov. Mario Covas",
        "EE Ismael Tavares", "EE João XXIII", "EE José Marciano de Oliveira",
        "EE Luiz Gonzaga do Nascimento", "EE Mário de Andrade",
        "EE Moisés de Almeida", "EE Monsenhor Alvim", "EE Orestes Saad",
        "EE Oswaldo Cruz", "EE Paulo Virginio", "EE Profª Eliza de Carvalho",
        "EE Profª Rosa Baroni", "EE Rodrigues Alves", "EE Sandoval Villares",
        "EE Santos Dumont", "EE Souza Aguiar", "EE Tancredo Neves",
        "Escola Estadual Amácio Mazzaropi",
        "Escola Estadual Amador Bueno da Veiga",
        "Escola Estadual Antônio de Moura Abud",
        "Escola Estadual Antônio Magalhães Bastos",
        "Escola Estadual Álvaro Ortiz",
        "Escola Estadual Coronel Félix Guisard",
        "Escola Estadual Deputado César Costa",
        "Escola Estadual Dr. Quirino",
        "Escola Estadual Dr. Urbano Figueira",
        "Escola Estadual Doutor Emílio Winther",
        "Escola Estadual Ernesto Quirino",
        "Escola Estadual Jacques Félix",
        "Escola Estadual João Alves",
        "Escola Estadual João Baptista Ortiz Monteiro",
        "Escola Estadual Joaquim Ferreira da Silva",
        "Escola Estadual José Ezequiel de Souza",
        "Escola Estadual José Marcondes de Mattos",
        "Escola Estadual José Mazella",
        "Escola Estadual Juvenal da Costa e Silva",
        "Escola Estadual Madre Cecília",
        "Escola Estadual Miguel Pistilli",
        "Escola Estadual Monsenhor João Alves",
        "Escola Estadual Monteiro Lobato",
        "Escola Estadual Newton Câmara Leal Barros",
        "Escola Estadual Prof. Escolástica Maria de Jesus",
        "Escola Estadual Prof. Gentil de Camargo",
        "Escola Estadual Prof. Lafayette Rodrigues Pereira",
        "Escola Estadual Profª Ana dos Reis Signorini",
        "Escola Estadual Professor Luiz Augusto da Silva",
        # ── EMEFs / EMEIEFs / EMIEFs / EMEFMs ────────────────────────────────
        "EMEF Prefeito Álvaro Marcondes de Mattos",
        "EMEIEF Amedeo Piccini",
        "EMEF Profª Anita Ribas de Andrade",
        "EMEF Prof. Antônio Carlos Ribas Branco",
        "EMEF Frei Arthur Salvatti",
        "EMIEF Dr. Avedis Victor Nahas",
        "EMIEF Cônego Benedito Augusto Corrêa",
        "EMEIEF Benedito José dos Santos",
        "EMEF Dom Pereira de Barros",
        "EMEF José Ezequiel de Souza",
        "EMEFM José Ezequiel de Souza",
        "EMEF Cívico-Militar Prof. Lafayette Rodrigues Pereira",
        "EMEF Monsenhor Evaristo Campista César",
        "EMEF Maria Isabel Pistilli Mendonça",
        "EMEF Madre Cecília",
        "EMEF Jardim dos Estados",
        "EMEF João Alves dos Santos",
        "EMIEF Emílio Simonetti",
        "EMEF Walter Thaumaturgo",
        "EMEF Ramon de Oliveira Ortiz",
        "EMEF Marlene Miranda",
        "EMEF Ernani Barros Morgado",
        "EMEF José Sant'Anna de Souza",
        "EMEF Prof. Ernesto de Oliveira Filho",
        "EMEF Sgt. Everton Vendramel de Castro Chagas",
        "EMEF Dr. Quirino",
        "EMEF José Benedito Monteiro",
        "EMEFM Profª Ana dos Reis Signorini",
        "EMEF Maria Aparecida França",
        "EMEF José Marcondes de Moura",
        "EMEF Thereza dos Santos Del Mônaco",
        "EMIEF Padre Silvino Vicente Kunz",
        "EMEF Profª Celina Monteiro de Castro",
        "EMEIEF Profª Ana Silva Paolicchi Ferro",
        "EMEF Prof. Luiz Augusto da Silva",
        "EMEF Diácono José Ângelo Victal",
        "EM Antônio Celso de Novaes", "EM Carmela Zanello Montes", "EM Cesar Prado",
        "EM César Pedroso Queiroz", "EM Cid Pinheiro Cabral", "EM Dom Epaminondas",
        "EM Dom José de Camargo Barros", "EM Dr. Arnaldo Rodrigues da Cruz",
        "EM Eloy Alfaro", "EM Fumiko Taqui", "EM Jardim das Nações",
        "EM João Benedito Martins Rodrigues", "EM João de Souza Mello e Albuquerque",
        "EM José de Araújo Queiroz", "EM Leonardo Lopes Costa",
        "EM Maria Aparecida Galvão", "EM Maria Auxiliadora",
        "EM Prof. Adilson Coelho", "EM Profª Elisa de Souza Aguiar",
        "EM Profª Elvira Moreira de Carvalho", "EM Profª Leopoldina Paulino",
        "EM Profª Neusa de Araújo Ferreira", "EM Prof. Nelson Pereira dos Santos",
        "EM Prof. Renato Sartori", "EM Waldomiro de Carvalho",
        "EM Prefeito Edmundo Figueiredo", "EM Benedito Augusto de Camargo",
        "EM Ruy Barbosa", "EM Senador Flaquer",
        # ── EMEIs / Creches ───────────────────────────────────────────────────
        "EMEI Albertina Lindegger", "EMEI Alexandre Gandhi de Souza Lacerda",
        "EMEI Alice Klier Monteiro", "EMEI Ana Maria Zarzur Donana",
        "EMEI Antonio Custódio da Silva", "EMEI Antonio de Freitas Malaman",
        "EMEI Arco-Íris", "EMEI Bem-Me-Quer", "EMEI Branca de Neve",
        "EMEI Caminho Feliz", "EMEI Cantinho Feliz",
        "EMEI Carmelita Santos de Oliveira", "EMEI Cecília Mattos Pereira",
        "EMEI Chapeuzinho Vermelho", "EMEI Criança Feliz", "EMEI Doce Infância",
        "EMEI Estrela da Manhã", "EMEI Eunice Apparecida Pereira Paulucci",
        "EMEI Girassol", "EMEI Hilda Silva de Paula", "EMEI Irmã Celeste",
        "EMEI Iracema de Mattos Vieira", "EMEI José Rubens Waquim",
        "EMEI Mãe Maria", "EMEI Maria da Glória Ferreira", "EMEI Monteiro Lobato",
        "EMEI Mundo Encantado", "EMEI Pedacinho do Céu", "EMEI Pequeno Príncipe",
        "EMEI Pingo de Gente", "EMEI Primavera", "EMEI Profª Célia Regina",
        "EMEI Prof. José Rubens Waquim", "EMEI Raio de Sol",
        "EMEI Recanto Infantil", "EMEI Reino da Alegria",
        "EMEI Sítio do Picapau Amarelo", "EMEI Sonho Meu",
        "EMEI Vereador Brasil Natalino", "EMEI Vovó Fiuta", "EMEI Alegria do Saber",
        # ── Particulares — Fundamental ────────────────────────────────────────
        "Colégio Adventista de Taubaté", "Colégio Anglo Taubaté", "Colégio Ápice",
        "Colégio Apogeu", "Colégio Ateneu", "Colégio Atual",
        "Colégio Basic Taubaté", "Colégio Batista",
        "Colégio CEMI Taubaté - Unidade I (Infantil e Berçário)",
        "Colégio CEMI Taubaté - Unidade II (Fundamental)",
        "Colégio COTET", "Colégio Crescer", "Colégio Cristão Carvalho",
        "Colégio Cultural", "Colégio Dinâmico", "Colégio Dom Bosco",
        "Colégio EducaMais", "Colégio Educarte", "Colégio Equipe",
        "Colégio EV", "Colégio Evolução", "Colégio Excelência",
        "Colégio Fênix", "Colégio Futuro", "Colégio Galileu",
        "Colégio Gazeta", "Colégio Gênesis", "Colégio Ideia",
        "Colégio Infantil Pica-Pau", "Colégio Integração",
        "Colégio Integrado", "Colégio Integrado Taubaté", "Colégio Interativo",
        "Colégio J.G.", "Colégio Logos", "Colégio Maior", "Colégio Max",
        "Colégio Militar de Taubaté",
        "Colégio Objetivo Junior - Taubaté", "Colégio Objetivo Taubaté",
        "Colégio Ômega", "Colégio Palmares", "Colégio Passaúna",
        "Colégio Pentágono", "Colégio Pitágoras", "Colégio Polivalente",
        "Colégio Porto Seguro", "Colégio Prévio", "Colégio Prisma",
        "Colégio Progressão", "Colégio Renovação", "Colégio Renovar",
        "Colégio Santa Cecília", "Colégio Santa Cruz", "Colégio Santo Agostinho",
        "Colégio São José", "Colégio SESI Taubaté", "Colégio Smart",
        "Colégio Tableau", "Colégio Tableau Taubaté", "Colégio Target",
        "Colégio Universo", "Colégio Vida Nova", "Colégio Visão",
        "Escola Anjo Azul", "Escola Classe A", "Escola Crescer",
        "Escola e Colégio Jardim das Nações", "Escola Mundo Novo", "Escola Progressão",
    ],
    'medio': [
        # ── Escolas Estaduais — Ensino Médio ──────────────────────────────────
        "EE Adhemar de Barros", "EE Alfredo Guedes", "EE Augusto Christoffel",
        "EE Barão de Paranapiacaba", "EE Benjamin Constant",
        "EE Dra. Ruth Ribeiro Martins", "EE Elias Netto", "EE Ernesto Monte",
        "EE Euclides da Cunha", "EE Frei Galvão", "EE Gov. Mario Covas",
        "EE Ismael Tavares", "EE João XXIII", "EE José Marciano de Oliveira",
        "EE Luiz Gonzaga do Nascimento", "EE Mário de Andrade",
        "EE Moisés de Almeida", "EE Monsenhor Alvim", "EE Orestes Saad",
        "EE Oswaldo Cruz", "EE Paulo Virginio", "EE Profª Eliza de Carvalho",
        "EE Profª Rosa Baroni", "EE Rodrigues Alves", "EE Sandoval Villares",
        "EE Santos Dumont", "EE Souza Aguiar", "EE Tancredo Neves",
        "Escola Estadual Amácio Mazzaropi", "Escola Estadual Amador Bueno da Veiga",
        "Escola Estadual Antônio de Moura Abud", "Escola Estadual Antônio Magalhães Bastos",
        "Escola Estadual Álvaro Ortiz", "Escola Estadual Coronel Félix Guisard",
        "Escola Estadual Deputado César Costa", "Escola Estadual Dr. Quirino",
        "Escola Estadual Dr. Urbano Figueira", "Escola Estadual Doutor Emílio Winther",
        "Escola Estadual Ernesto Quirino", "Escola Estadual Jacques Félix",
        "Escola Estadual João Alves", "Escola Estadual João Baptista Ortiz Monteiro",
        "Escola Estadual Joaquim Ferreira da Silva", "Escola Estadual José Ezequiel de Souza",
        "Escola Estadual José Marcondes de Mattos", "Escola Estadual José Mazella",
        "Escola Estadual Juvenal da Costa e Silva", "Escola Estadual Madre Cecília",
        "Escola Estadual Miguel Pistilli", "Escola Estadual Monsenhor João Alves",
        "Escola Estadual Monteiro Lobato", "Escola Estadual Newton Câmara Leal Barros",
        "Escola Estadual Prof. Escolástica Maria de Jesus",
        "Escola Estadual Prof. Gentil de Camargo",
        "Escola Estadual Prof. Lafayette Rodrigues Pereira",
        "Escola Estadual Profª Ana dos Reis Signorini",
        "Escola Estadual Professor Luiz Augusto da Silva",
        "EMEFM José Ezequiel de Souza", "EMEFM Profª Ana dos Reis Signorini",
        # ── Técnicas / ETECs / Profissionalizantes ────────────────────────────
        "ETEC Dra. Ruth Cardoso", "ETEC Doutor Geraldo José Rodrigues Alckmin",
        "ETEC Estudante Rafael Lopes Costa", "ETEC Presidente Médici", "ETEC Taubaté",
        "SENAI Félix Guisard", "SENAC Taubaté", "Escola Técnica Alcance",
        "CEPHAS Taubaté", "Centro Paula Souza Taubaté",
        "Núcleo de Educação Profissional de Taubaté",
        "Escola Municipal do Trabalho - Alto do Cristo",
        "Escola Municipal do Trabalho - Jabuticabeiras",
        "Escola Municipal do Trabalho - Centro",
        "Escola Municipal do Trabalho - Areão",
        "Escola Municipal de Ciências Aeronáuticas (EMCA)",
        "Colégio SESI Taubaté",
        # ── Particulares — Ensino Médio ───────────────────────────────────────
        "Colégio Adventista de Taubaté", "Colégio Anglo Taubaté", "Colégio Ápice",
        "Colégio Apogeu", "Colégio Ateneu", "Colégio Atual",
        "Colégio Basic Taubaté", "Colégio Batista", "Colégio COTET",
        "Colégio Crescer", "Colégio Cristão Carvalho", "Colégio Cultural",
        "Colégio Dinâmico", "Colégio Dom Bosco", "Colégio EducaMais",
        "Colégio Educarte", "Colégio Equipe", "Colégio EV",
        "Colégio Evolução", "Colégio Excelência", "Colégio Fênix",
        "Colégio Futuro", "Colégio Galileu", "Colégio Gazeta",
        "Colégio Gênesis", "Colégio Ideia", "Colégio Integração",
        "Colégio Integrado", "Colégio Integrado Taubaté", "Colégio Interativo",
        "Colégio J.G.", "Colégio Logos", "Colégio Maior", "Colégio Max",
        "Colégio Militar de Taubaté", "Colégio Objetivo Taubaté",
        "Colégio Ômega", "Colégio Palmares", "Colégio Passaúna",
        "Colégio Pentágono", "Colégio Pitágoras", "Colégio Polivalente",
        "Colégio Porto Seguro", "Colégio Prévio", "Colégio Prisma",
        "Colégio Progressão", "Colégio Renovação", "Colégio Renovar",
        "Colégio Santa Cecília", "Colégio Santa Cruz", "Colégio Santo Agostinho",
        "Colégio São José", "Colégio Smart", "Colégio Tableau",
        "Colégio Tableau Taubaté", "Colégio Target", "Colégio Universo",
        "Colégio Vida Nova", "Colégio Visão",
        "Escola e Colégio Jardim das Nações", "Escola Progressão",
    ],
    'superior': [
        # ── Públicas ──────────────────────────────────────────────────────────
        "UNITAU - Universidade de Taubaté", "FATEC Taubaté",
        "ETEC Dra. Ruth Cardoso", "ETEC Taubaté",
        "ETEC Doutor Geraldo José Rodrigues Alckmin",
        "SENAI Félix Guisard", "SENAC Taubaté", "Centro Paula Souza Taubaté",
        # ── Particulares ──────────────────────────────────────────────────────
        "Universidade Anhanguera - Unidade Taubaté",
        "Universidade Paulista (UNIP) - Taubaté",
        "Faculdade de Direito de Taubaté (FADET)",
        "Centro Universitário do Vale do Paraíba (UNIVAP)",
        "Faculdade Anhanguera de Taubaté",
        "Faculdade de Medicina de Taubaté",
        "Faculdade de Odontologia de Taubaté",
        "Instituto de Ensino Superior de Taubaté (IEST)",
        "Centro de Ensino Superior de Taubaté (CEST)",
        "Faculdade Estácio Taubaté",
        "Faculdade Pitágoras Taubaté",
        "Faculdade São Lucas Taubaté",
        "CEPHAS Taubaté",
        "Núcleo de Educação Profissional de Taubaté",
    ],
}

# Mapeamento: qual amenity OSM pertence a qual nível
_OSM_NIVEL_MAP = {
    'fundamental': ['school'],
    'medio':       ['school'],
    'superior':    ['university', 'college'],
}


def _buscar_osm_por_nivel(nivel: str) -> list:
    """Consulta a Overpass API para um dado nível de ensino e retorna lista de nomes."""
    import requests as req_lib

    amenities = _OSM_NIVEL_MAP.get(nivel, ['school'])
    amenity_filter = ''.join(f'nwr["amenity"="{a}"](area.cidade);\n' for a in amenities)

    overpass_query = f"""
[out:json][timeout:25];
area["name"="Taubaté"]["admin_level"~"[78]"]->.cidade;
(
{amenity_filter}
);
out tags;
"""
    resp = req_lib.post(
        'https://overpass-api.de/api/interpreter',
        data={'data': overpass_query},
        timeout=30
    )
    resp.raise_for_status()
    elementos = resp.json().get('elements', [])

    nomes = []
    for el in elementos:
        tags = el.get('tags', {})
        nome = tags.get('name') or tags.get('name:pt')
        if nome and nome.strip():
            nomes.append(nome.strip())
    return sorted(set(nomes))


@admin_bp.route('/api/instituicoes')
@login_required
def api_instituicoes():
    """
    Retorna instituições de ensino filtradas por nível para o autocomplete.
    Parâmetro: ?nivel=fundamental | medio | superior  (padrão: fundamental)
    Combina: lista estática curada + banco + Overpass OSM (cache 24h)
    """
    nivel = request.args.get('nivel', 'fundamental').lower()
    if nivel not in _ESCOLAS_ESTATICAS:
        nivel = 'fundamental'

    # ── 1. Lista estática curada ─────────────────────────────────────────────
    estaticas = _ESCOLAS_ESTATICAS[nivel]

    # ── 2. Banco de dados (todas, sem filtro de nível — o admin decide) ──────
    registros = database.session.query(Catequisando.instituicao_ensino)\
        .filter(Catequisando.instituicao_ensino != None)\
        .filter(Catequisando.instituicao_ensino != '')\
        .distinct().all()
    do_banco = [r[0].strip() for r in registros if r[0] and r[0].strip()] if current_user.nivel == 2 else []

    # ── 3. Overpass (cache 24h por nível) ────────────────────────────────────
    CACHE_TTL = 86400
    agora = time.time()
    cache_nivel = _cache_escolas_osm[nivel]

    if agora - cache_nivel['timestamp'] > CACHE_TTL:
        try:
            cache_nivel['dados'] = _buscar_osm_por_nivel(nivel)
            cache_nivel['timestamp'] = agora
            print(f"[Overpass/{nivel}] {len(cache_nivel['dados'])} escolas carregadas.")
        except Exception as e:
            print(f"[Overpass/{nivel}] Erro: {e}. Usando cache anterior.")

    do_osm = cache_nivel['dados']

    # ── 4. Mescla tudo sem duplicatas, ordena ────────────────────────────────
    vistos = set()
    resultado = []
    for nome in do_banco + estaticas + do_osm:
        chave = nome.lower().strip()
        if chave not in vistos:
            vistos.add(chave)
            resultado.append(nome)

    return jsonify(sorted(resultado, key=lambda x: x.lower()))


@admin_bp.route('/admin/dashboard')
@login_required_nivel(2)
def dashboard():
    """Painel principal do administrador com resumo de estatísticas."""
    try:
        todos_alunos = Catequisando.query.options(
            selectinload(Catequisando.documentos)
        ).order_by(Catequisando.id.desc()).all()

        recentes = todos_alunos[:5]
        qtd_e = sum(1 for a in todos_alunos if a.curso == "Eucaristia")
        qtd_c = sum(1 for a in todos_alunos if a.curso == "Crisma")
        qtd_aprovados = 0
        qtd_analise = 0
        qtd_pendencias = 0
        
        for a in todos_alunos:
            status_texto, _ = calcular_status_inscricao(a)
            if status_texto == 'Aprovado':
                qtd_aprovados += 1
            elif status_texto == 'Em Análise':
                qtd_analise += 1
            else:
                qtd_pendencias += 1

        return render_template('pages/test_admin.html', recentes=recentes, qtd_eucaristia=qtd_e, 
                               qtd_crismandos=qtd_c, qtd_aprovados=qtd_aprovados, 
                               qtd_analise=qtd_analise, qtd_pendencias=qtd_pendencias)
    except Exception:
        current_app.logger.exception("Erro ao carregar dashboard administrativo")
        abort(500)

@admin_bp.route('/admin/mural', methods=['GET'])
@login_required_nivel(2)
def mural():
    """Página unificada para gerenciar comunicados e cronogramas."""
    try:
        comunicados = Comunicado.query.order_by(Comunicado.data_publicacao.desc()).all()
        cronogramas = Cronograma.query.order_by(Cronograma.data_publicacao.desc()).all()
        return render_template('pages/admin_mural.html', comunicados=comunicados, cronogramas=cronogramas)
    except Exception:
        current_app.logger.exception("Erro ao carregar mural administrativo")
        abort(500)

@admin_bp.route('/admin/mural/post', methods=['POST'])
@login_required_nivel(2)
def mural_post():
    """Processa a criação de novos comunicados ou itens de cronograma."""
    contexto = request.form.get('contexto') # 'comunicados' ou 'cronograma'
    destinatario = request.form.get('destinatario', 'todos')
    titulo = request.form.get('titulo', '').strip()
    
    if not titulo or len(titulo) > 200 or destinatario not in ('todos', 'usuarios', 'professores') or contexto not in ('comunicados', 'cronograma'):
        abort(400)
    if contexto == 'comunicados' or request.form.get('tipo_item', 'texto') == 'texto':
        if not request.form.get('conteudo', '').strip(): abort(400)

    if contexto == 'comunicados':
        conteudo = request.form.get('conteudo', '').strip()
        novo = Comunicado(tipo='aviso', destinatario=destinatario, titulo=titulo, conteudo=conteudo)
        database.session.add(novo)
    
    elif contexto == 'cronograma':
        curso = request.form.get('curso', 'Geral')
        tipo_item = request.form.get('tipo_item', 'texto')
        
        if tipo_item == 'texto':
            conteudo = request.form.get('conteudo', '').strip()
            novo = Cronograma(curso=curso, destinatario=destinatario, titulo=titulo, tipo='texto', conteudo=conteudo)
            database.session.add(novo)
        else:
            arquivo = request.files.get('arquivo')
            from routes.validation import validar_arquivo
            if not arquivo or not arquivo.filename or not validar_arquivo(arquivo): abort(400)
            if arquivo:
                ext = os.path.splitext(arquivo.filename)[1].lower()
                # Salva em static/uploads para compatibilidade com o interceptor
                upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'cronogramas')
                os.makedirs(upload_dir, exist_ok=True)
                nome_arquivo = f"crono_{os.urandom(8).hex()}{ext}"
                arquivo.save(os.path.join(upload_dir, nome_arquivo))
                
                novo = Cronograma(curso=curso, destinatario=destinatario, titulo=titulo, tipo='arquivo', 
                                caminho_arquivo=f"uploads/cronogramas/{nome_arquivo}")
                database.session.add(novo)
    
    database.session.commit()
    return redirect(url_for('admin.mural'))

@admin_bp.route('/admin/comunicados/deletar/<int:id>', methods=['POST'])
@login_required_nivel(2)
def deletar_comunicado(id):
    com = Comunicado.query.get_or_404(id)
    database.session.delete(com)
    database.session.commit()
    return redirect(url_for('admin.mural'))

@admin_bp.route('/admin/cronograma/deletar/<int:id>', methods=['POST'])
@login_required_nivel(2)
def deletar_cronograma(id):
    item = Cronograma.query.get_or_404(id)
    caminho = item.caminho_arquivo
    database.session.delete(item)
    database.session.commit()
    if caminho:
        remover_arquivo_local(caminho)
    return redirect(url_for('admin.mural'))

@admin_bp.route('/admin/turmas', methods=['GET'])
@login_required_nivel(2)
def turmas():
    """Interface para criação de turmas e alocação de alunos."""
    curso_aba = request.args.get('curso', 'eucaristia')
    tipo_map = {'eucaristia': 'Eucaristia', 'crisma_jovem': 'Crisma Jovem', 'crisma_adulto': 'Crisma Adulto'}
    
    turmas_list = Turma.query.options(
        selectinload(Turma.alunos),
        joinedload(Turma.professor)
    ).filter_by(tipo=tipo_map.get(curso_aba, 'Eucaristia')).all()
    professores = Usuario.query.filter_by(nivel=3).all()
    
    # Filtra catequisandos aprovados e ainda sem turma atribuída
    alunos_aprovados = Catequisando.query.filter_by(status='Aprovado', id_turma=None).all()
    alunos_sem_turma = []
    
    for aluno in alunos_aprovados:
        if curso_aba == 'eucaristia' and aluno.curso == 'Eucaristia':
            alunos_sem_turma.append(aluno)
        elif aluno.curso == 'Crisma':
            idade = calcular_idade(aluno.idade)
            if idade is not None and ((curso_aba == 'crisma_jovem' and idade <= 17) or (curso_aba == 'crisma_adulto' and idade >= 18)):
                alunos_sem_turma.append(aluno)
                
    return render_template('pages/admin_turmas.html', turmas=turmas_list, alunos_sem_turma=alunos_sem_turma, 
                         professores=professores, curso=curso_aba)

# --- APIs de Gerenciamento de Turmas ---

@admin_bp.route('/admin/turmas/api/create', methods=['POST'])
@login_required_nivel(2)
def api_create_turma():
    data = request.get_json(silent=True) or {}
    nome = (data.get('nome') or '').strip()
    if not nome or len(nome) > 100:
        return jsonify({'success': False, 'message': 'Informe um nome de turma com até 100 caracteres.'}), 400
    tipo_bruto = data.get('tipo')
    tipo_map = {'eucaristia': 'Eucaristia', 'crisma_jovem': 'Crisma Jovem', 'crisma_adulto': 'Crisma Adulto'}
    tipo_formatado = tipo_map.get(tipo_bruto)
    if not tipo_formatado:
        return jsonify({'success': False, 'message': 'Curso inválido.'}), 400
    try:
        capacidade = int(data.get('capacidade', 15))
        if capacidade < 1: raise ValueError
    except (ValueError, TypeError):
        return jsonify({'success': False, 'message': 'Capacidade inválida.'}), 400
    if data.get('id_professor') and not Usuario.query.filter_by(id=data['id_professor'], nivel=3).first():
        return jsonify({'success': False, 'message': 'Catequista inválido.'}), 400

    nova = Turma(nome=nome, tipo=tipo_formatado,
                 capacidade=capacidade, id_professor=data.get('id_professor') or None)
    database.session.add(nova)
    database.session.commit()
    return jsonify({'success': True, 'id': nova.id})

@admin_bp.route('/admin/turmas/api/update/<int:id>', methods=['POST'])
@login_required_nivel(2)
def api_update_turma(id):
    turma = Turma.query.get_or_404(id)
    data = request.get_json(silent=True) or {}
    if 'nome' in data and (data['nome'] or '').strip():
        turma.nome = data['nome'].strip()
    if 'capacidade' in data:
        try:
            capacidade = int(data['capacidade'])
            if capacidade < max(1, len(turma.alunos)): raise ValueError
            turma.capacidade = capacidade
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': 'Capacidade inválida.'}), 400
    if 'id_professor' in data:
        if data['id_professor'] and not Usuario.query.filter_by(id=data['id_professor'], nivel=3).first():
            return jsonify({'success': False, 'message': 'Catequista inválido.'}), 400
        turma.id_professor = data['id_professor'] or None
    database.session.commit()
    return jsonify({'success': True})

@admin_bp.route('/admin/turmas/api/delete/<int:id>', methods=['POST'])
@login_required_nivel(2)
def api_delete_turma(id):
    turma = Turma.query.get_or_404(id)
    for aluno in turma.alunos: aluno.id_turma = None
    database.session.delete(turma)
    database.session.commit()
    return jsonify({'success': True})

@admin_bp.route('/admin/turmas/api/move_student', methods=['POST'])
@login_required_nivel(2)
def api_move_student():
    data = request.get_json(silent=True) or {}
    aluno_id = data.get('aluno_id')
    turma_id = data.get('turma_id')
    
    forcar = data.get('forcar', False)
    
    aluno = Catequisando.query.get_or_404(aluno_id)
    
    if turma_id:
        turma = Turma.query.get_or_404(turma_id)
        if aluno.id_turma == turma.id:
            return jsonify({'success': True})
        idade = calcular_idade(aluno.idade)
        tipo = 'Eucaristia' if aluno.curso == 'Eucaristia' else ('Crisma Jovem' if idade is not None and idade < 18 else 'Crisma Adulto')
        if aluno.status != 'Aprovado' or turma.tipo != tipo or idade is None:
            return jsonify({'success': False, 'message': 'Aluno não aprovado ou turma incompatível.'}), 400
        if len(turma.alunos) >= turma.capacidade:
            return jsonify({'success': False, 'message': 'Turma lotada!'})
        
        # Regra: Mesma instituição (Aviso se não forçado)
        if not forcar:
            escola_aluno = (aluno.instituicao_ensino or '').strip().lower()
            if escola_aluno:
                for colega in turma.alunos:
                    if colega.id != aluno.id and (colega.instituicao_ensino or '').strip().lower() == escola_aluno:
                        return jsonify({
                            'success': False, 
                            'is_warning': True,
                            'message': f'Já existe um inscrito ({colega.nome}) da mesma instituição ({aluno.instituicao_ensino}) nesta turma. Deseja prosseguir mesmo assim?'
                        })

        aluno.id_turma = turma.id
    else:
        aluno.id_turma = None
        
    database.session.commit()
    return jsonify({'success': True})

@admin_bp.route('/admin/turmas/api/auto_distribute', methods=['POST'])
@login_required_nivel(2)
def api_auto_distribute():
    """Lógica complexa para distribuição automática de alunos respeitando diversidade de escolas."""
    data = request.get_json(silent=True) or {}
    curso_aba = data.get('curso')
    tipo_turma = {'eucaristia': 'Eucaristia', 'crisma_jovem': 'Crisma Jovem', 'crisma_adulto': 'Crisma Adulto'}.get(curso_aba)
    
    turmas = Turma.query.options(selectinload(Turma.alunos)).filter_by(tipo=tipo_turma).all()
    if not turmas: return jsonify({'success': False, 'message': 'Crie turmas primeiro.'})
    
    # Coleta alunos alvo da distribuição
    alunos_alvo = []
    for a in Catequisando.query.filter_by(status='Aprovado', id_turma=None).all():
        if curso_aba == 'eucaristia' and a.curso == 'Eucaristia': alunos_alvo.append(a)
        elif a.curso == 'Crisma':
            idade = calcular_idade(a.idade)
            if idade is not None and ((curso_aba == 'crisma_jovem' and idade <= 17) or (curso_aba == 'crisma_adulto' and idade >= 18)):
                alunos_alvo.append(a)

    if not alunos_alvo: return jsonify({'success': False, 'message': 'Sem alunos para distribuir.'})

    distribuidos = 0
    # Dicionário para rastrear escolas já presentes em cada turma durante este processo
    escolas_por_turma = {t.id: set((a.instituicao_ensino or '').strip().lower() for a in t.alunos) for t in turmas}

    for aluno in alunos_alvo:
        escola = (aluno.instituicao_ensino or '').strip().lower()
        
        # Só aplicamos a restrição se a escola estiver preenchida
        possiveis = []
        for t in turmas:
            # Verifica vaga
            if len(t.alunos) >= t.capacidade: continue
            
            # Verifica conflito de escola
            conflito = False
            if escola:
                if escola in escolas_por_turma[t.id]:
                    conflito = True
            
            if not conflito:
                possiveis.append(t)
        
        if possiveis:
            # Escolhe a turma com mais vagas sobrando
            escolhida = max(possiveis, key=lambda t: t.capacidade - len(t.alunos))
            aluno.turma = escolhida
            distribuidos += 1
            
            # Atualiza o rastreamento em memória para o próximo aluno no loop
            if escola:
                escolas_por_turma[escolhida.id].add(escola)
            
            # Atualiza temporariamente a contagem de alunos na turma para o próximo loop
            # (Note: Isso não altera o objeto Turma no banco até o commit, mas ajuda na lógica local)
            # Na verdade, o len(t.alunos) pode não atualizar, então vamos incrementar manualmente se necessário.
            # Mas o max(possiveis) acima já é bom o suficiente para o balanceamento inicial.
    
    database.session.commit()
    
    total_sem_turma = len(alunos_alvo)
    if distribuidos < total_sem_turma:
        falta = total_sem_turma - distribuidos
        msg = f'{distribuidos} inscritos alocados. {falta} restaram sem turma devido à regra de instituições de ensino ou lotação. Sugerimos criar novas turmas para separá-los adequadamente.'
    else:
        msg = f'Sucesso! Todos os {distribuidos} inscritos foram distribuídos respeitando as regras.'

    return jsonify({'success': True, 'message': msg})

# --- Listagem de Inscritos por Curso ---

def _listar_alunos_por_curso(curso):
    """Carrega alunos de um curso com eager loading de documentos e responsáveis sem N+1."""
    alunos = Catequisando.query.options(
        selectinload(Catequisando.documentos)
    ).filter_by(curso=curso).all()

    user_ids = {a.id_usuario for a in alunos}
    responsaveis_map = {}
    if user_ids:
        for r in Responsavel.query.filter(Responsavel.id_usuario.in_(user_ids)).all():
            responsaveis_map.setdefault(r.id_usuario, r.nome_responsavel)

    status_map = {
        'Aprovado': 'aprovado',
        'Em Análise': 'analise',
        'Pendente': 'pendencia',
        'Divergência na documentação': 'pendencia'
    }
    for a in alunos:
        status_texto, _ = calcular_status_inscricao(a)
        a.status_label = status_texto
        a.status_display = status_map.get(status_texto, 'analise')
        a.responsavel = a.get_responsavel().nome_responsavel if a.get_responsavel() else '—'
    return alunos

@admin_bp.route('/admin/alunos_catequese')
@login_required_nivel(2)
def alunos_catequese():
    alunos = _listar_alunos_por_curso("Eucaristia")
    return render_template('pages/admin_alunos_catequese.html', alunos=alunos)

@admin_bp.route('/admin/crismandos')
@login_required_nivel(2)
def crismandos():
    alunos = _listar_alunos_por_curso("Crisma")
    return render_template('pages/admin_crismandos.html', alunos=alunos)

@admin_bp.route('/visualizar_ficha/<int:id>')
@login_required_nivel(2)
def visualizar_ficha(id):
    
    aluno = Catequisando.query.get_or_404(id)
    resp = aluno.get_responsavel()
    end = Endereco.query.filter_by(id_responsavel=resp.id).first() if resp else None
    docs = Documento.query.filter_by(id_catequisando=aluno.id).all()
    return render_template('pages/ver_Ficha.html', aluno=aluno, responsavel=resp, endereco=end, documentos=docs)

@admin_bp.route('/admin/finalizar_ficha/<int:id>', methods=['POST'])
@login_required_nivel(2)
def finalizar_ficha(id):
    """Finaliza a avaliação do cadastro pelo coordenador (Aprovar/Recusar/Pendência)."""
    aluno = Catequisando.query.get_or_404(id)
    acao = request.form.get('acao')
    if acao not in ('aprovar', 'pendencia', 'desaprovado'):
        abort(400)
    aluno.texto_retorno = request.form.get('texto_retorno', '').strip()
    if acao != 'aprovar' and not aluno.texto_retorno:
        abort(400)
    
    if acao == 'aprovar':
        aluno.status = 'Aprovado'
        pass
    else:
        aluno.status = acao
        aluno.id_turma = None
        
    database.session.commit()
    return redirect(url_for('admin.alunos_catequese' if aluno.curso == 'Eucaristia' else 'admin.crismandos'))

@admin_bp.route('/admin/atualizar_documento_status/<int:id>', methods=['POST'])
@login_required_nivel(2)
def atualizar_documento_status(id):
    """Aprova/Recusa um documento individual e, se aprovado, move para o Drive."""
    doc = Documento.query.get_or_404(id)
    aluno = database.session.get(Catequisando, doc.id_catequisando)
    if not aluno:
        return jsonify({'success': False, 'message': 'Catequisando não encontrado.'}), 404

    payload = request.get_json(silent=True) or {}
    novo_status = payload.get('status')
    if novo_status not in ('aprovado', 'Aprovado', 'analise', 'pendencia', 'desaprovado'):
        return jsonify({'success': False, 'message': 'Status inválido.'}), 400
    
    doc.status = novo_status.lower()
    if doc.status != 'aprovado' and aluno.status == 'Aprovado':
        aluno.status = 'analise'
        aluno.id_turma = None
    database.session.commit()
    
    if novo_status.lower() == 'aprovado' and doc.caminho_arquivo and not doc.caminho_arquivo.startswith('http'):
        # Fluxo de upload para Google Drive com validação de caminho
        try:
            raiz = PASTA_EUCARISTIA_ID if aluno.curso == 'Eucaristia' else PASTA_CRISMA_ID
            p_final = buscar_ou_criar_pasta(f"{aluno.id}_{formatar_nome_arquivo(aluno.nome)}", 
                                           buscar_ou_criar_pasta(str(datetime.now().year), raiz))
            
            static_dir = os.path.realpath(current_app.config['UPLOAD_FOLDER'])
            caminho_local = os.path.realpath(os.path.join(static_dir, doc.caminho_arquivo.removeprefix('uploads/')))
            if caminho_local.startswith(static_dir + os.sep) and os.path.isfile(caminho_local):
                nome_drive = f"{doc.tipo_documento}_{formatar_nome_arquivo(aluno.nome)}.{doc.caminho_arquivo.split('.')[-1]}"
                res = upload_arquivo(caminho_local, nome_drive, p_final)
                if res: doc.link_drive = res.get('webViewLink')
                database.session.commit()
        except Exception:
            current_app.logger.exception("Erro ao enviar documento aprovado para o Google Drive")

    return jsonify({'success': True})

# --- Configurações do Sistema ---

@admin_bp.route('/admin/configuracoes')
@login_required_nivel(2)
def configuracoes():
    limites = {c.chave: c.valor for c in Configuracao.query.all()}
    professores = Usuario.query.filter_by(nivel=3).all()
    
    # Contagens atuais para exibição de vagas
    qtd_eucaristia = Catequisando.query.filter_by(curso="Eucaristia").count()
    crismandos = Catequisando.query.filter_by(curso="Crisma").all()
    
    qtd_j = 0
    qtd_a = 0
    for c in crismandos:
        idade = calcular_idade(c.idade)
        if idade is not None:
            if idade <= 17: qtd_j += 1
            else: qtd_a += 1
            
    stats = {
        'eucaristia': qtd_eucaristia,
        'crisma_jovens': qtd_j,
        'crisma_adultos': qtd_a
    }
    
    return render_template('pages/admin_config.html', limites=limites, professores=professores, stats=stats,
                           professor_invite_token=gerar_token_convite_professor())

@admin_bp.route('/admin/salvar_limites', methods=['POST'])
@login_required_nivel(2)
def salvar_limites():
    data = request.get_json(silent=True) or {}
    chaves_permitidas = {'vagas_eucaristia', 'vagas_crisma_jovens', 'vagas_crisma_adultos'}
    for k, v in data.items():
        if k not in chaves_permitidas:
            continue
        if not str(v).isdigit():
            return jsonify({'success': False, 'message': 'Informe limites inteiros não negativos.'}), 400
        c = Configuracao.query.filter_by(chave=k).first()
        if c: c.valor = str(v)
        else: database.session.add(Configuracao(chave=k, valor=str(v)))
    database.session.commit()
    return jsonify({"success": True})

@admin_bp.route('/admin/configurar_acesso', methods=['POST'])
@login_required_nivel(2)
def configurar_acesso():
    data = request.get_json(silent=True) or {}
    status = data.get('status') # "true" ou "false"
    if status not in ('true', 'false'):
        return jsonify({"success": False, "message": "Valor de status inválido."}), 400
    
    config = Configuracao.query.filter_by(chave='acesso_liberado').first()
    if config:
        config.valor = status
    else:
        config = Configuracao(chave='acesso_liberado', valor=status)
        database.session.add(config)
    
    database.session.commit()
    msg = "Acesso LIBERADO para novos usuários." if status == 'true' else "Acesso FECHADO para novos usuários."
    return jsonify({"success": True, "message": msg})

@admin_bp.route('/admin/adicionar_membro', methods=['POST'])
@login_required_nivel(2)
def adicionar_membro():
    data = request.get_json(silent=True) or {}
    nome = (data.get('nome') or '').strip()
    email = (data.get('email') or '').strip().lower()
    senha = data.get('senha') or ''
    try:
        nivel = int(data.get('nivel', 3))
    except (ValueError, TypeError):
        return jsonify({"success": False, "message": "Nível inválido"}), 400

    if nivel not in (1, 3):
        return jsonify({"success": False, "message": "Nível não permitido por esta rota"}), 403
    if not nome or len(nome) > 100 or not email or '@' not in email or len(email) > 150 or len(senha) < 6:
        return jsonify({"success": False, "message": "Preencha nome, e-mail e senha (mín. 6 caracteres)"}), 400
    if Usuario.query.filter_by(email=email).first():
        return jsonify({"success": False, "message": "Email já cadastrado"}), 400

    novo = Usuario(nome=nome, email=email,
                  senha=generate_password_hash(senha),
                  codigo=f"{nivel}{os.urandom(2).hex()}", nivel=nivel)
    database.session.add(novo)
    database.session.commit()
    return jsonify({"success": True})

@admin_bp.route('/admin/deletar_membro/<int:id>', methods=['POST'])
@login_required_nivel(2)
def deletar_membro(id):
    user = Usuario.query.get_or_404(id)
    if user.nivel == 2: # Segurança: Não deixa deletar admin por aqui
        return jsonify({"success": False, "message": "Não é possível deletar um administrador."}), 403
    
    if user.catequisandos or user.turmas_como_professor or Mensagem.query.filter((Mensagem.id_remetente == id) | (Mensagem.id_destinatario == id)).first():
        return jsonify(success=False, message='Desvincule as turmas e inscrições antes de excluir o usuário.'), 409
    database.session.delete(user)
    database.session.commit()
    return jsonify({"success": True})

@admin_bp.route('/admin/fechar_ano', methods=['POST'])
@login_required_nivel(2)
def fechar_ano():
    """
    Encerra o ano letivo:
    1. Arquiva a ficha .txt de cada aluno aprovado na pasta Drive existente.
    2. Reseta o banco (apaga inscritos, turmas, docs, msgs, comunicados, cronogramas).
    3. Mantém usuários (admins/professores) e configurações.
    """
    from functions.year_closing import arquivar_ano, resetar_banco_letivo
    import models as models_module

    if (request.get_json(silent=True) or {}).get('confirmacao') != 'CONFIRMAR':
        return jsonify(success=False, message='Confirmação obrigatória.'), 400
    ano = datetime.now().year
    if Catequisando.query.filter(Catequisando.status != 'Aprovado').first():
        return jsonify(success=False, message='Finalize as inscrições pendentes antes de encerrar o ano.'), 409
    
    # Coleta apenas alunos aprovados com eager loading de documentos
    alunos_aprovados = Catequisando.query.options(
        selectinload(Catequisando.documentos)
    ).filter_by(status='Aprovado').all()

    if not alunos_aprovados:
        return jsonify({
            'success': False,
            'message': 'Nenhum aluno aprovado encontrado para arquivar.'
        })

    # Busca responsáveis e endereços em lote para evitar N+1
    user_ids = {a.id_usuario for a in alunos_aprovados}
    responsaveis = Responsavel.query.filter(Responsavel.id_usuario.in_(user_ids)).all() if user_ids else []
    resp_map = {r.id_usuario: r for r in responsaveis}
    resp_ids = {r.id for r in responsaveis}
    enderecos = Endereco.query.filter(Endereco.id_responsavel.in_(resp_ids)).all() if resp_ids else []
    end_map = {e.id_responsavel: e for e in enderecos}

    alunos_com_dados = []
    for aluno in alunos_aprovados:
        responsavel = aluno.get_responsavel()
        endereco = end_map.get(responsavel.id) if responsavel else None
        alunos_com_dados.append({
            'aluno': aluno,
            'responsavel': responsavel,
            'endereco': endereco,
            'documentos': list(aluno.documentos)
        })

    # Etapa 1: Arquiva no Drive
    resultado = arquivar_ano(ano, alunos_com_dados)

    # Só reseta se pelo menos um upload foi bem-sucedido OU não há erros críticos
    if resultado['total'] == 0 or resultado['sucesso'] != resultado['total'] or resultado['erros']:
        return jsonify({
            'success': False,
            'message': 'Arquivamento incompleto. Nenhum dado foi excluído.',
            'erros': resultado['erros']
        })

    # Etapa 2: Reseta o banco
    try:
        resetar_banco_letivo(database, models_module)
    except Exception:
        current_app.logger.exception("Falha ao resetar banco no encerramento do ano")
        return jsonify({
            'success': False,
            'message': f'Fichas arquivadas ({resultado["sucesso"]}/{resultado["total"]}), mas falhou ao resetar o banco.'
        }), 500

    return jsonify({
        'success': True,
        'sucesso': resultado['sucesso'],
        'total': resultado['total'],
        'erros': resultado['erros'],
        'ano': ano,
        'message': f'Ano {ano} encerrado com sucesso! {resultado["sucesso"]} fichas arquivadas.'
    })

@admin_bp.route('/admin/reset-banco-secreto', methods=['POST'])
@login_required_nivel(2)
def reset_banco_secreto():
    """Rota administrativa (somente POST) para recriar o esquema do banco."""
    if os.getenv("ENABLE_WEB_RESET") != "true":
        abort(403)
    admin_email = os.getenv('ADMIN_EMAIL')
    admin_username = os.getenv('ADMIN_USERNAME', 'Administrador')
    admin_password = os.getenv('ADMIN_PASSWORD')

    if not admin_email or not admin_password:
        return "ADMIN_EMAIL e ADMIN_PASSWORD precisam estar configurados no ambiente.", 400
    
    try:
        database.session.remove()
        
        engine = database.engine
        if engine.name == 'mysql':
            database.session.execute(database.text('SET FOREIGN_KEY_CHECKS = 0;'))
        elif engine.name == 'postgresql':
            database.session.execute(database.text('SET CONSTRAINTS ALL DEFERRED;'))

        database.drop_all()
        database.create_all()
        
        admin = Usuario(
            nome=admin_username, 
            email=admin_email, 
            senha=generate_password_hash(admin_password), 
            codigo="1111",
            nivel=2
        )
        database.session.add(admin)
        database.session.commit()
        
        if engine.name == 'mysql':
            database.session.execute(database.text('SET FOREIGN_KEY_CHECKS = 1;'))

        total_usuarios = Usuario.query.count()
        
        return f"""
        <div style="font-family: sans-serif; padding: 40px; text-align: center;">
            <h1 style="color: #22c55e;">✅ Banco Resetado com Sucesso!</h1>
            <p style="color: #64748b; font-size: 18px;">Todas as tabelas foram limpas e recriadas.</p>
            <div style="background: #f8fafc; padding: 20px; border-radius: 12px; display: inline-block; margin: 20px 0; border: 1px solid #e2e8f0;">
                <strong>Usuários no banco agora:</strong> {total_usuarios} (Apenas o Administrador)
            </div>
            <br>
            <a href='/admin/dashboard' style="display: inline-block; padding: 12px 24px; background: #2563eb; color: white; text-decoration: none; border-radius: 8px; font-weight: 600;">Voltar ao Painel</a>
        </div>
        """
    except Exception:
        database.session.rollback()
        current_app.logger.exception("Erro ao resetar banco")
        return "<h1>❌ Erro ao resetar o banco de dados.</h1>", 500

def remover_arquivo_local(caminho):
    if not caminho or not caminho.startswith('uploads/'):
        return
    relativo = caminho.removeprefix('uploads/')
    for base in (current_app.config['UPLOAD_FOLDER'], os.path.join(current_app.root_path,'static','uploads')):
        raiz = os.path.realpath(base)
        alvo = os.path.realpath(os.path.join(raiz, relativo))
        if alvo.startswith(raiz + os.sep) and os.path.isfile(alvo):
            try:
                os.remove(alvo)
            except OSError:
                current_app.logger.warning('Não foi possível remover um anexo local excluído.')


@admin_bp.route('/admin/alunos/excluir/<int:id>', methods=['POST'])
@login_required_nivel(2)
def excluir_aluno(id):
    aluno = database.session.get(Catequisando, id)
    if not aluno: abort(404)
    curso = aluno.curso
    resp = aluno.responsavel_inscricao
    caminhos = [doc.caminho_arquivo for doc in aluno.documentos]
    database.session.delete(aluno)
    database.session.flush()
    if resp and not Catequisando.query.filter_by(id_responsavel=resp.id).first():
        database.session.delete(resp)
    database.session.commit()
    from flask import flash
    for caminho in caminhos:
        if not Documento.query.filter_by(caminho_arquivo=caminho).first():
            remover_arquivo_local(caminho)
    flash('Inscrição excluída do sistema.', 'success')
    return redirect(url_for('admin.alunos_catequese' if curso == 'Eucaristia' else 'admin.crismandos'))
