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
        li.innerHTML = nome.replace(regex, '<strong>$1</strong>');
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

// ─── MOSTRAR ERRO DE CEP ─────────────────────────────────────────────────────
function mostrarErroCEP(msg, cor = '#ef4444') {
    const erroEl = document.getElementById('cep-erro');
    const inputCep = document.getElementById('cep');
    if (!erroEl) return;
    erroEl.innerHTML = msg;
    erroEl.style.display = 'block';
    if (inputCep) inputCep.style.borderColor = cor;
    const btn = document.querySelector('.btn-submit');
    if (btn) { btn.disabled = true; btn.style.opacity = '0.5'; btn.style.cursor = 'not-allowed'; }
}

function limparErroCEP() {
    const erroEl = document.getElementById('cep-erro');
    const inputCep = document.getElementById('cep');
    if (erroEl) erroEl.style.display = 'none';
    if (inputCep) inputCep.style.borderColor = '#cbd5e1';
    const btn = document.querySelector('.btn-submit');
    if (btn) { btn.disabled = false; btn.style.opacity = '1'; btn.style.cursor = 'pointer'; }
}

// ─── BUSCAR CEP (ViaCEP + Nominatim) ────────────────────────────────────────
async function buscarCEP() {
    const inputCep = document.getElementById('cep');
    if (!inputCep) return;
    const cep = inputCep.value.replace(/\D/g, '');
    if (cep.length !== 8) return;

    limparErroCEP();
    limparCamposEndereco();

    const originalPlaceholder = inputCep.placeholder;
    inputCep.placeholder = 'Buscando...';
    inputCep.disabled = true;

    try {
        // 1) Busca dados do CEP via ViaCEP
        const resp = await fetch(`https://viacep.com.br/ws/${cep}/json/`);
        if (!resp.ok) throw new Error('Erro de rede');
        const data = await resp.json();

        inputCep.disabled = false;
        inputCep.placeholder = originalPlaceholder;

        if (data.erro) {
            mostrarErroCEP('❌ CEP não encontrado. Verifique se os dígitos estão corretos.');
            return;
        }

        // 2) Validar cidade = Taubaté (sem preencher campos ainda)
        const cidadeNorm = (data.localidade || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
        if (cidadeNorm !== 'taubate') {
            mostrarErroCEP('🏙️ <strong>Cidade não permitida.</strong><br>Este sistema é exclusivo para residentes de <strong>Taubaté – SP</strong>.');
            return;
        }

        // 3) Busca coordenadas via Nominatim para calcular distância real
        const query = encodeURIComponent(`${data.logradouro || data.bairro}, Taubaté, SP, Brasil`);
        const nominatimUrl = `https://nominatim.openstreetmap.org/search?q=${query}&format=json&limit=1&countrycodes=br`;

        const nomResp = await fetch(nominatimUrl, {
            headers: { 'Accept-Language': 'pt-BR', 'User-Agent': 'ParoquiaCatequese/1.0' }
        });
        const nomData = await nomResp.json();

        // 4) Validar distância (se não encontrou coordenadas, aceita CEP de Taubaté)
        if (nomData && nomData.length > 0) {
            const lat = parseFloat(nomData[0].lat);
            const lng = parseFloat(nomData[0].lon);
            const dist = haversineKm(PAROQUIA_LAT, PAROQUIA_LNG, lat, lng);

            if (dist > RAIO_KM) {
                const bairroNome = data.bairro || 'Não identificado';
                mostrarErroCEP(
                    `📍 <strong>Fora do raio de atendimento.</strong><br>` +
                    `O bairro <strong>${bairroNome}</strong> está a aproximadamente <strong>${dist.toFixed(1)} km</strong> da Paróquia Sagrada Família.<br>` +
                    `Apenas endereços dentro do raio de <strong>${RAIO_KM} km</strong> são aceitos online.`,
                    '#f59e0b'
                );
                // Campos NÃO são preenchidos — retorna sem preencher
                return;
            }
        }

        // 5) Só chega aqui se passou em TODAS as validações → preenche os campos
        const setVal = (id, val) => { const el = document.getElementById(id); if (el) el.value = val || ''; };
        setVal('endereco', data.logradouro);
        setVal('bairro',   data.bairro);
        setVal('cidade',   data.localidade);
        setVal('estado',   data.uf);

        limparErroCEP();
        if (data.logradouro) {
            const endEl = document.getElementById('endereco');
            if (endEl) endEl.focus();
        }

    } catch (err) {
        inputCep.disabled = false;
        inputCep.placeholder = originalPlaceholder;
        mostrarErroCEP('⚠️ Erro ao consultar o CEP. Verifique sua conexão ou preencha manualmente.');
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
