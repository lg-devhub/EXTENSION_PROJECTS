# Revisão técnica e QA — 11/12/2026

## Correções e motivo
| Área | Alteração | Motivo |
|---|---|---|
| Cadastro | Validação no servidor de idade, campos, termos, identidade e anexos básicos | Impedir que requisições diretas contornem o JavaScript |
| Crisma | Dados obrigatórios do responsável apenas para menores; fallback de contato do adulto | Evitar erro de banco quando a seção fica oculta |
| Edição | Campo de e-mail ausente incluído; novos anexos com chave única; retorno à análise e desalocação | Evitar falha NOT NULL, sobrescrita e aprovação de dados já modificados |
| Responsáveis | Relação por inscrição, nullable para legado | Irmãos de uma conta não devem exibir responsável/endereço errado |
| Status | Aprovação de documento aceita a grafia enviada pelo front; parecer explícito separado da apresentação | Corrigir botão Aprovar e estados divergentes |
| Permissões | Cada rota declara explicitamente níveis; professor limitado às próprias turmas | Impedir que um perfil entre em fluxos alheios por URL direta |
| Arquivos | Pasta privada, controle por cadastro e destinatário, nome aleatório, verificação da assinatura, recuperação autenticada de novos anexos Drive | Reduzir exposição e colisões |
| Contas | Login limpa sessão; logout POST/CSRF; Google verifica a identidade e acesso fechado; remoção do script de senha fixa | Proteger sessão e reduzir acessos indevidos |
| Turmas | Validar curso, professor, capacidade e aprovação; vínculo ORM na distribuição; não reduzir abaixo dos alocados | Evitar lotação excedida e alocação incompatível |
| Gestão | Exclusão administrativa de ficha; bloqueio de exclusão de contas vinculadas; validações de mural, configurações e API, limpeza de anexos locais após exclusão | Evitar referências órfãs e mensagens genéricas |
| Chat | Participantes atuais, aprovação e permissão por turma | Evitar leitura de conversa de catequista anterior |
| Encerramento | Confirmação no servidor, bloqueio de pendências, contagem de cursos esperados e bloqueio de falha parcial | Evitar perda de dados quando arquivamento falha; neutralizar fórmulas em CSV |
| Erros | Páginas de erro acessíveis e respostas JSON coerentes; rollback e erro de bootstrap visível | Diagnóstico e recuperação mais claros |
| Interface | Painéis com identidade azul-petróleo/dourado, menus, foco, contraste, banners, feedback e ícones locais | Melhor orientação e independência do CDN de ícones |

## Resultado da verificação
- 18 testes de integração automatizados, 18 aprovados (SQLite isolado, Python 3.10). Inclui senha incorreta e duplicidade, sessão lembrada, Crisma adulta, JSON inválido, consistência do parecer, visibilidade de cronograma e fechamento completo simulado.
- Navegação Chromium/Edge com cadastro Eucaristia real via formulário, arquivo fictício, acompanhamento, perfil administrativo, parecer e telas de gestão.
- Chrome/Edge headless a 1370 × 920 e mobile a 390 × 844. Verificações de largura em painel e formulário, sem rolagem horizontal.
- Serviços externos simulados na captura (CEP e lista de escolas), sem dados reais. Google OAuth/Drive reais e banco MySQL/PostgreSQL não exercitados.
- Aviso de depreciação SQLAlchemy Query.get e Google Python 3.10 no ambiente; não foram erros de teste.

## Riscos e próximos passos antes da publicação
- Revisar permissões previamente públicas dos anexos no Drive e definir retenção. Não houve alteração de dados, usuários ou arquivos reais.
- Validar a migração de vínculo de responsáveis com uma cópia de banco real, particularmente contas com múltiplos inscritos.
- Testar concorrência de inscrições, distribuição de turmas e operações do Drive em homologação; limites ainda usam contagem seguida de escrita.
- Testar acesso Google com credenciais reais e persistência de uploads após reinício/deploy.
- Validar entrega de e-mail/recuperação de senha se for acrescentada futuramente; atualmente não existe esse fluxo.
- Preservar backup completo e testar recuperação antes de realizar fechamento letivo; o CSV contém dados pessoais e não substitui backup.
- Nenhum commit, push ou deploy realizado nesta revisão.
