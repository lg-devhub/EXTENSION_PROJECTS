from flask import Blueprint, render_template, abort, request, jsonify, redirect, url_for
from flask_login import login_required, current_user
from sqlalchemy.orm import joinedload
from database import database
from models import Usuario, Catequisando, Mensagem
from routes.utils import login_required_nivel

chat_bp = Blueprint('chat', __name__)


def _resolver_destinatario_chat(aluno):
    """Valida se o usuário atual pode acessar o chat do aluno e retorna o ID do destinatário."""
    if current_user.nivel == 1:
        if aluno.id_usuario != current_user.id:
            abort(403)
        if aluno.status != 'Aprovado':
            return None, 'not_approved'
        destinatario_id = aluno.turma.id_professor if aluno.turma else None
        return destinatario_id, None
    if current_user.nivel == 3:
        if aluno.status != 'Aprovado':
            abort(403)
        if not aluno.turma or aluno.turma.id_professor != current_user.id:
            abort(403)
        return aluno.id_usuario, None
    abort(403)


@chat_bp.route('/usuario/comunicacao')
@login_required_nivel(1)
def usuario_comunicacao():
    """Lista todos os inscritos do usuário para iniciar um chat."""
    inscritos = Catequisando.query.options(
        joinedload(Catequisando.turma)
    ).filter_by(id_usuario=current_user.id).all()
    return render_template('pages/usuario_chats.html', inscritos=inscritos)


@chat_bp.route('/professor/comunicacao')
@login_required_nivel(3)
def professor_comunicacao():
    """Lista os alunos das turmas do professor para comunicação."""
    turmas_ids = [t.id for t in current_user.turmas_como_professor]
    if not turmas_ids:
        alunos = []
    else:
        alunos = Catequisando.query.options(
            joinedload(Catequisando.usuario_criador),
            joinedload(Catequisando.turma)
        ).filter(
            Catequisando.id_turma.in_(turmas_ids),
            Catequisando.status == 'Aprovado'
        ).order_by(Catequisando.id_usuario).all()
    return render_template('pages/professor_chats.html', alunos=alunos)


@chat_bp.route('/chat/<int:id_catequisando>')
@login_required
def abrir_chat(id_catequisando):
    """Abre a janela de chat direto entre as partes interessadas."""
    aluno = database.session.get(Catequisando, id_catequisando)
    if not aluno:
        abort(404)

    destinatario_id, status_err = _resolver_destinatario_chat(aluno)
    if status_err == 'not_approved':
        return redirect(url_for('chat.usuario_comunicacao'))

    if not destinatario_id:
        return "Erro: Turma sem professor atribuído ainda.", 400

    mensagens = Mensagem.query.filter_by(id_catequisando=id_catequisando).filter(Mensagem.id_remetente.in_([current_user.id, destinatario_id]), Mensagem.id_destinatario.in_([current_user.id, destinatario_id])).order_by(Mensagem.data_envio.asc()).all()

    # Marcar mensagens como lidas ao abrir o chat
    Mensagem.query.filter_by(
        id_catequisando=id_catequisando,
        id_destinatario=current_user.id,
        lida=False
    ).update({'lida': True})
    database.session.commit()

    destinatario = database.session.get(Usuario, destinatario_id)
    return render_template('pages/chat.html', aluno=aluno, mensagens=mensagens, destinatario=destinatario)


@chat_bp.route('/chat/enviar', methods=['POST'])
@login_required
def enviar_mensagem():
    """Endpoint API para envio de mensagens via AJAX com validação de autorização."""
    id_catequisando_raw = request.form.get('id_catequisando')
    texto = (request.form.get('texto') or '').strip()

    if not id_catequisando_raw or not str(id_catequisando_raw).isdigit():
        return jsonify({"success": False, "error": "Catequisando inválido"}), 400

    if not texto:
        return jsonify({"success": False, "error": "Mensagem vazia"}), 400

    if len(texto) > 2000:
        return jsonify({"success": False, "error": "Mensagem excede o limite de 2000 caracteres"}), 400

    aluno = database.session.get(Catequisando, int(id_catequisando_raw))
    if not aluno:
        return jsonify({"success": False, "error": "Catequisando não encontrado"}), 404

    destinatario_id, status_err = _resolver_destinatario_chat(aluno)
    if status_err == 'not_approved' or not destinatario_id:
        return jsonify({"success": False, "error": "Chat indisponível para este inscrito"}), 403

    nova_msg = Mensagem(
        id_catequisando=aluno.id,
        id_remetente=current_user.id,
        id_destinatario=destinatario_id,
        texto=texto
    )
    database.session.add(nova_msg)
    database.session.commit()
    return jsonify({"success": True})
