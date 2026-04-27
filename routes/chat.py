from flask import Blueprint, render_template, abort, request, jsonify, redirect, url_for
from flask_login import login_required, current_user
from database import database
from models import Usuario, Catequisando, Mensagem
from routes.utils import login_required_nivel

chat_bp = Blueprint('chat', __name__)

@chat_bp.route('/usuario/comunicacao')
@login_required_nivel(1)
def usuario_comunicacao():
    """Lista todos os inscritos do usuário para iniciar um chat."""
    inscritos = Catequisando.query.filter_by(id_usuario=current_user.id).all()
    return render_template('pages/usuario_chats.html', inscritos=inscritos)

@chat_bp.route('/professor/comunicacao')
@login_required_nivel(3)
def professor_comunicacao():
    """Lista os alunos das turmas do professor para comunicação."""
    turmas_ids = [t.id for t in current_user.turmas_como_professor]
    alunos = Catequisando.query.filter(
        Catequisando.id_turma.in_(turmas_ids), 
        Catequisando.status == 'Aprovado'
    ).order_by(Catequisando.id_usuario).all()
    return render_template('pages/professor_chats.html', alunos=alunos)

@chat_bp.route('/chat/<int:id_catequisando>')
@login_required
def abrir_chat(id_catequisando):
    """Abre a janela de chat direto entre as partes interessadas."""
    aluno = Catequisando.query.get_or_404(id_catequisando)
    
    # Validação de acesso baseada no nível do usuário
    if current_user.nivel == 1: # Usuário Comum
        if aluno.id_usuario != current_user.id:
            abort(403)
        if aluno.status != 'Aprovado':
            return redirect(url_for('chat.usuario_comunicacao'))
        destinatario_id = aluno.turma.id_professor if aluno.turma else None
    elif current_user.nivel == 3: # Professor
        if not aluno.turma or aluno.turma.id_professor != current_user.id:
            abort(403)
        destinatario_id = aluno.id_usuario
    else:
        abort(403)

    if not destinatario_id:
        return "Erro: Turma sem professor atribuído ainda.", 400

    mensagens = Mensagem.query.filter_by(id_catequisando=id_catequisando).order_by(Mensagem.data_envio.asc()).all()
    
    # Marcar mensagens como lidas ao abrir o chat
    mensagens_nao_lidas = Mensagem.query.filter_by(id_catequisando=id_catequisando, id_destinatario=current_user.id, lida=False).all()
    for m in mensagens_nao_lidas:
        m.lida = True
    database.session.commit()

    destinatario = Usuario.query.get(destinatario_id)
    return render_template('pages/chat.html', aluno=aluno, mensagens=mensagens, destinatario=destinatario)

@chat_bp.route('/chat/enviar', methods=['POST'])
@login_required
def enviar_mensagem():
    """Endpoint API para envio de mensagens via AJAX."""
    id_catequisando = request.form.get('id_catequisando')
    id_destinatario = request.form.get('id_destinatario')
    texto = request.form.get('texto')

    if not texto:
        return jsonify({"success": False, "error": "Mensagem vazia"}), 400

    nova_msg = Mensagem(
        id_catequisando=id_catequisando,
        id_remetente=current_user.id,
        id_destinatario=id_destinatario,
        texto=texto
    )
    database.session.add(nova_msg)
    database.session.commit()
    return jsonify({"success": True})
