/**
 * transitions.js
 * Gerencia transições suaves de página com blur + fade.
 * Adicione esta tag no <head> de qualquer página admin:
 *   <script src="{{ url_for('static', filename='js/transitions.js') }}" defer></script>
 */

(function () {
    // ── 1. Injeta o CSS de transição ──────────────────────────────────────────
    const style = document.createElement('style');
    style.textContent = `
        @keyframes pageEnter {
            from { opacity: 0; filter: blur(6px); transform: translateY(6px); }
            to   { opacity: 1; filter: blur(0);   transform: translateY(0); }
        }
        @keyframes pageExit {
            from { opacity: 1; filter: blur(0);   transform: translateY(0); }
            to   { opacity: 0; filter: blur(6px); transform: translateY(-6px); }
        }
        body.page-entering {
            animation: pageEnter 0.28s cubic-bezier(0.22, 1, 0.36, 1) forwards;
            pointer-events: none;
        }
        body.page-exiting {
            animation: pageExit 0.18s ease-in forwards;
            pointer-events: none;
        }
    `;
    document.head.appendChild(style);

    // ── 2. Anima entrada ao carregar ──────────────────────────────────────────
    document.addEventListener('DOMContentLoaded', () => {
        document.body.classList.add('page-entering');
        document.body.addEventListener('animationend', () => {
            document.body.classList.remove('page-entering');
        }, { once: true });
    });

    // ── 3. Intercepta cliques em links internos para animar saída ─────────────
    document.addEventListener('click', (e) => {
        const link = e.target.closest('a[href]');
        if (!link) return;

        const href = link.getAttribute('href');

        // Ignora: links externos, âncoras, mailto, javascript:, target _blank
        if (!href || href.startsWith('http') || href.startsWith('#') ||
            href.startsWith('mailto') || href.startsWith('javascript') ||
            link.target === '_blank') return;

        // Ignora links que usam location.replace (marcados com data-replace)
        if (link.dataset.replace) return;

        e.preventDefault();

        document.body.classList.add('page-exiting');

        const delay = 180; // ms — deve coincidir com a duração da pageExit
        setTimeout(() => { window.location.href = href; }, delay);
    });

    // ── 4. Anima entrada ao usar botão Voltar/Avançar (bfcache) ──────────────
    window.addEventListener('pageshow', (e) => {
        if (e.persisted) {
            document.body.classList.remove('page-exiting');
            document.body.classList.add('page-entering');
            document.body.addEventListener('animationend', () => {
                document.body.classList.remove('page-entering');
            }, { once: true });
        }
    });
})();
