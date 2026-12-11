/**
 * form_utils.js
 * Utilitários compartilhados para os formulários de cadastro.
 * - Máscaras: CPF, telefone, RG, CEP
 * - ViaCEP com validação de cidade (Taubaté) e raio de 3km da Paróquia
 * - Autocomplete de Instituição de Ensino
 */

// ─── COORDENADAS DA PARÓQUIA SAGRADA FAMÍLIA ────────────────────────────────
// Rua Polônia, 130 – Jardim das Nações, Taubaté – SP
const PAROQUIA_LAT = -23.0378;
const PAROQUIA_LNG = -45.5595;
const RAIO_KM = 3.0;

// ─── LISTA BASE DE ESCOLAS DE TAUBATÉ ───────────────────────────────────────
// Usada como fallback quando não há escolas cadastradas no banco ainda.
const ESCOLAS_TAUBATE = [
    "EE Adhemar de Barros",
    "EE Alfredo Guedes",
    "EE Augusto Christoffel",
    "EE Barão de Paranapiacaba",
    "EE Benjamin Constant",
    "EE Dra. Ruth Ribeiro Martins",
    "EE Elias Netto",
    "EE Ernesto Monte",
    "EE Euclides da Cunha",
    "EE Frei Galvão",
    "EE Gov. Mario Covas",
    "EE Ismael Tavares",
    "EE João XXIII",
    "EE José Marciano de Oliveira",
    "EE Luiz Gonzaga do Nascimento",
    "EE Mário de Andrade",
    "EE Moisés de Almeida",
    "EE Monsenhor Alvim",
    "EE Orestes Saad",
    "EE Oswaldo Cruz",
    "EE Paulo Virginio",
    "EE Profª Eliza de Carvalho",
    "EE Profª Rosa Baroni",
    "EE Rodrigues Alves",
    "EE Sandoval Villares",
    "EE Santos Dumont",
    "EE Souza Aguiar",
    "EE Tancredo Neves",
    "EE Técnico de Taubaté",
    "EM Antônio Celso de Novaes",
    "EM Carmela Zanello Montes",
    "EM Cesar Prado",
    "EM César Pedroso Queiroz",
    "EM Cid Pinheiro Cabral",
    "EM Dom Epaminondas",
    "EM Dom José de Camargo",
    "EM Dr. Arnaldo Rodrigues",
    "EM Eloy Alfaro",
    "EM Fumiko Taqui",
    "EM Jardim das Nações",
    "EM João Benedito Martins",
    "EM João de Souza Mello",
    "EM José de Araújo",
    "EM Leonardo Lopes Costa",
    "EM Maria Aparecida Galvão",
    "EM Maria Auxiliadora",
    "EM Prof. Adilson Coelho",
    "EM Profª Elisa de Souza Aguiar",
    "EM Profª Elvira Moreira",
    "EM Profª Leopoldina Paulino",
    "EM Profª Neusa de Araújo",
    "EM Prof. Nelson Pereira",
    "EM Prof. Renato Sartori",
    "EM Waldomiro de Carvalho",
    "ETEC Dra. Ruth Cardoso",
    "ETEC Estudante Rafael Lopes Costa",
    "ETEC Taubaté",
    "Colégio Apogeu",
    "Colégio Atual",
    "Colégio Dom Bosco",
    "Colégio Equipe",
    "Colégio EV",
    "Colégio Gazeta",
    "Colégio Ideia",
    "Colégio Integrado",
    "Colégio J.G.",
    "Colégio Logos",
    "Colégio Maior",
    "Colégio Militar de Taubaté",
    "Colégio Objetivo Taubaté",
    "Colégio Palmares",
    "Colégio Passaúna",
    "Colégio Pentágono",
    "Colégio Pitágoras",
    "Colégio Polivalente",
    "Colégio Porto Seguro",
    "Colégio Prévio",
    "Colégio Santa Cecília",
    "Colégio Santa Cruz",
    "Colégio Santo Agostinho",
    "Colégio São José",
    "Colégio Sesi Taubaté",
    "Colégio Tableau",
    "Colégio Target",
    "Colégio Visão",
    "Faculdade de Direito de Taubaté",
    "FATEC Taubaté",
    "Unitau - Universidade de Taubaté",
    "Universidade Anhanguera Taubaté",
    "Universidade Paulista (UNIP) Taubaté",
];

// ─── AUTOCOMPLETE COMPARTILHADO ──────────────────────────────────────────────
// escolasDoSistema: lista ativa para o nível selecionado
let escolasDoSistema = [];

/**
 * Busca escolas do servidor filtradas pelo nível de ensino.
 * Chamada sempre que o usuário clica em um botão de nível.
 * @param {string} nivel - valor do data-nivel do botão ('Fundamental', 'Ensino Médio', 'Ensino Superior')
 */
function buscarEscolasPorNivel(nivel) {
    const nivelMap = {
        'Fundamental':     'fundamental',
        'Ensino Médio':    'medio',
        'Ensino Superior': 'superior',
    };
    const nivelParam = nivelMap[nivel];
    if (!nivelParam) { escolasDoSistema = []; return; }

    fetch(`/api/instituicoes?nivel=${nivelParam}`)
        .then(r => r.json())
        .then(data => { escolasDoSistema = data; })
        .catch(() => {
            // Fallback: filtra a lista estática local pelo nível
            escolasDoSistema = ESCOLAS_TAUBATE;
        });
}

// Filtra e exibe sugestões no input de instituição
function filtrarEscola(valor) {
    const lista = document.getElementById('lista-escolas');
    if (!lista) return;
    lista.innerHTML = '';

    const termos = valor.trim().toLowerCase();
    if (!termos) { lista.style.display = 'none'; return; }

    // Primeiro: começa com o termo; depois: contém o termo
    const comecam = escolasDoSistema.filter(e => e.toLowerCase().startsWith(termos));
    const contem  = escolasDoSistema.filter(e => !e.toLowerCase().startsWith(termos) && e.toLowerCase().includes(termos));
    const resultado = [...comecam, ...contem].slice(0, 8);

    if (resultado.length === 0) { lista.style.display = 'none'; return; }

    resultado.forEach(nome => {
        const li = document.createElement('li');
        const regex = new RegExp(`(${termos.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
        const partes = nome.split(regex);
        partes.forEach((parte, idx) => {
            if (!parte) return;
            if (idx % 2 === 1) {
                const strong = document.createElement('strong');
                strong.textContent = parte;
                li.appendChild(strong);
            } else {
                li.appendChild(document.createTextNode(parte));
            }
        });
        li.onclick = () => {
            const input = document.getElementById('instituicao_ensino');
            if (input) input.value = nome;
            lista.style.display = 'none';
        };
        lista.appendChild(li);
    });
    lista.style.display = 'block';
}

// Fecha o dropdown ao clicar fora
document.addEventListener('click', e => {
    if (!e.target.closest('.autocomplete-wrap')) {
        const lista = document.getElementById('lista-escolas');
        if (lista) lista.style.display = 'none';
    }
});


// ─── FÓRMULA DE HAVERSINE ────────────────────────────────────────────────────
function haversineKm(lat1, lng1, lat2, lng2) {
    const R = 6371;
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLng = (lng2 - lng1) * Math.PI / 180;
    const a =
        Math.sin(dLat / 2) ** 2 +
        Math.cos(lat1 * Math.PI / 180) *
        Math.cos(lat2 * Math.PI / 180) *
        Math.sin(dLng / 2) ** 2;
    return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

// ─── MÁSCARA DE CPF: 000.000.000-00 ─────────────────────────────────────────
function mascaraCPF(e) {
    let v = e.target.value.replace(/\D/g, '').substring(0, 11);
    if (v.length > 9)      v = v.replace(/^(\d{3})(\d{3})(\d{3})(\d{1,2})$/, '$1.$2.$3-$4');
    else if (v.length > 6) v = v.replace(/^(\d{3})(\d{3})(\d{1,3})$/, '$1.$2.$3');
    else if (v.length > 3) v = v.replace(/^(\d{3})(\d{1,3})$/, '$1.$2');
    e.target.value = v;
}

// ─── MÁSCARA DE TELEFONE: (00) 00000-0000 ───────────────────────────────────
function mascaraTelefone(e) {
    let v = e.target.value.replace(/\D/g, '').substring(0, 11);
    if (v.length === 11)      v = `(${v.slice(0,2)}) ${v.slice(2,7)}-${v.slice(7)}`;
    else if (v.length >= 10)  v = `(${v.slice(0,2)}) ${v.slice(2,6)}-${v.slice(6)}`;
    else if (v.length > 6)    v = `(${v.slice(0,2)}) ${v.slice(2)}`;
    else if (v.length > 2)    v = `(${v.slice(0,2)}) ${v.slice(2)}`;
    e.target.value = v;
}

// ─── MÁSCARA DE RG ───────────────────────────────────────────────────────────
function mascaraRG(e) {
    let v = e.target.value.replace(/\D/g, '').substring(0, 9);
    if (v.length > 8)      v = v.replace(/^(\d{2})(\d{3})(\d{3})(\d{1})$/, '$1.$2.$3-$4');
    else if (v.length > 5) v = v.replace(/^(\d{2})(\d{3})(\d{1,3})$/, '$1.$2.$3');
    else if (v.length > 2) v = v.replace(/^(\d{2})(\d{1,3})$/, '$1.$2');
    e.target.value = v;
}

// ─── MÁSCARA DE CEP: 00000-000 ───────────────────────────────────────────────
function mascaraCEP(e) {
    let v = e.target.value.replace(/\D/g, '').substring(0, 8);
    if (v.length > 5) v = v.slice(0, 5) + '-' + v.slice(5);
    e.target.value = v;
    if (v.replace(/\D/g, '').length === 8) buscarCEP();
}

// ─── LIMPAR CAMPOS DE ENDEREÇO ───────────────────────────────────────────────
function limparCamposEndereco() {
    ['endereco', 'bairro', 'cidade', 'estado'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
    });
}

// ─── MOSTRAR ERRO OU AVISO DE CEP ───────────────────────────────────────────
function mostrarErroCEP(msg, tipo = 'erro') {
    const erroEl = document.getElementById('cep-erro');
    const inputCep = document.getElementById('cep');
    if (!erroEl) return;
    
    erroEl.innerHTML = msg;
    erroEl.style.display = 'block';
    
    if (tipo === 'erro') {
        erroEl.style.background = '#fff1f2';
        erroEl.style.borderColor = '#fda4af';
        erroEl.style.color = '#9f1239';
        if (inputCep) inputCep.style.borderColor = '#ef4444';
    } else {
        // Alerta/Aviso (Fora da área prioritária)
        erroEl.style.background = '#fffbeb';
        erroEl.style.borderColor = '#fcd34d';
        erroEl.style.color = '#92400e';
        if (inputCep) inputCep.style.borderColor = '#f59e0b';
    }
}

function limparErroCEP() {
    const erroEl = document.getElementById('cep-erro');
    const inputCep = document.getElementById('cep');
    if (erroEl) erroEl.style.display = 'none';
    if (inputCep) inputCep.style.borderColor = '#cbd5e1';
}

// ─── BUSCAR CEP (API Interna com validação de Taubaté e Prioridade) ─────────
async function buscarCEP() {
    const inputCep = document.getElementById('cep');
    if (!inputCep) return;
    const cep = inputCep.value.replace(/\D/g, '');
    if (cep.length !== 8) return;

    limparErroCEP();
    // Preserva o endereço já digitado em caso de falha da consulta.

    const originalPlaceholder = inputCep.placeholder;
    inputCep.placeholder = 'Buscando...';
    inputCep.disabled = true;

    try {
        // Busca na nossa API interna
        const resp = await fetch(`/api/check_cep/${cep}`);
        const data = await resp.json();

        inputCep.disabled = false;
        inputCep.placeholder = originalPlaceholder;

        if (resp.status === 404) {
            mostrarErroCEP('❌ CEP não encontrado. Verifique os dígitos.', 'erro');
            return;
        }

        if (!resp.ok || data.error) throw new Error('Serviço indisponível');
        // 1. Preenchimento Automático (Sempre preenche se o CEP for válido)
        const setVal = (id, val) => { const el = document.getElementById(id); if (el) el.value = val || ''; };
        setVal('endereco', data.logradouro);
        setVal('bairro',   data.bairro);
        setVal('cidade',   data.cidade);
        setVal('estado',   data.uf);

        // 2. Validação Visual (Avisos sem bloqueio conforme Opção 1)
        if (!data.is_taubate) {
            mostrarErroCEP('🏙️ <strong>Aviso:</strong> Este CEP está fora de Taubaté (faixa permitida: 12000-000 a 12119-969). O bairro está fora do raio de atendimento da Igreja. Você pode prosseguir e efetuar a inscrição normalmente, mas solicitamos que entre em contato com a Secretaria.', 'alerta');
        } 
        else if (!data.is_priority) {
            mostrarErroCEP('📍 <strong>Aviso:</strong> O bairro informado está fora do raio de atendimento prioritário da Igreja. Você pode prosseguir e efetuar a inscrição normalmente, mas solicitamos que entre em contato com a Secretaria.', 'alerta');
        } else {
            // Feedback positivo para área prioritária
            const erroEl = document.getElementById('cep-erro');
            if (erroEl) {
                erroEl.innerHTML = '✅ <strong>Endereço Autorizado:</strong> Endereço localizado dentro da área de atendimento da Paróquia.';
                erroEl.style.display = 'block';
                erroEl.style.background = '#f0fdf4';
                erroEl.style.borderColor = '#86efac';
                erroEl.style.color = '#166534';
            }
        }

        if (data.logradouro) {
            const endEl = document.getElementById('endereco');
            if (endEl) endEl.focus();
        }

    } catch (err) {
        inputCep.disabled = false;
        inputCep.placeholder = originalPlaceholder;
        console.error('Erro ao buscar CEP:', err);
        mostrarErroCEP('⚠️ Erro ao consultar o CEP. Preencha os campos manualmente.', 'erro');
    }
}


// ─── APLICAR MÁSCARAS AO CARREGAR ────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    // CPF do aluno
    document.getElementById('cpf')?.addEventListener('input', mascaraCPF);
    // CPF do responsável
    document.getElementById('cpf_responsavel')?.addEventListener('input', mascaraCPF);
    // Telefone do responsável
    document.getElementById('telefone_responsavel')?.addEventListener('input', mascaraTelefone);
    // Telefone do aluno (Crisma)
    document.getElementById('telefone_aluno')?.addEventListener('input', mascaraTelefone);
    // RG do aluno
    document.getElementById('rg')?.addEventListener('input', mascaraRG);
    // CEP
    document.getElementById('cep')?.addEventListener('input', mascaraCEP);
});

// ─── UPLOAD E EXIBIÇÃO DE ARQUIVO ────────────────────────────────────────────
function upload(id) {
    document.getElementById(id)?.click();
}

function showFile(input, spanId) {
    const nome = input.files[0]?.name || 'Nenhum arquivo escolhido';
    const el = document.getElementById(spanId);
    if (el) el.innerText = nome;
}
