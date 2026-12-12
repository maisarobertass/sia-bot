# Arquitetura

Documento obtido por engenharia reversa do código-fonte (módulos na raiz e pasta `handlers/`).

## 1. Camadas

| Camada | Arquivos | Responsabilidade |
|---|---|---|
| Entrada | `main.py` | Registra handlers e inicia o polling (`drop_pending_updates=True`) |
| Handlers | `handlers/commands.py`, `callbacks.py`, `messages.py` | Comandos, botões inline e texto livre |
| Regras | `classifiers.py`, pipeline em `messages.py` | Decide o tipo da consulta e monta o contexto |
| IA | `ai_engine.py` | Prompt de sistema e chamada à API do Groq |
| Dados | `database.py` | Cliente REST do Supabase e funções `repo_*` |
| Apresentação | `formatters.py`, `keyboards.py` | Texto das respostas e teclados |
| Suporte | `config.py`, `states.py`, `utils.py` | Configuração, estados em RAM e utilitários |

Dependências entre módulos (setas = "importa"):

```mermaid
flowchart TD
    main --> callbacks & commands & messages
    messages --> classifiers & states & keyboards & formatters & database & ai_engine & utils
    callbacks --> database & formatters & keyboards & states & ai_engine & utils
    commands --> database & formatters & keyboards & states
    classifiers --> utils
    database --> config & utils
    ai_engine --> config & states
    states -. import tardio .-> callbacks
    messages -. import tardio .-> callbacks
```

As linhas pontilhadas são importações feitas dentro de funções (`from handlers.callbacks import ...`) para evitar importação circular.

## 2. Ordem dos handlers (`main.py`)

1. `CallbackQueryHandler` (cliques em botões inline)
2. `CommandHandler` para cada comando
3. `MessageHandler(filters.TEXT & ~filters.COMMAND)`, ou seja, texto livre e atalhos do teclado fixo

## 3. Jornada de uma mensagem de texto

```mermaid
flowchart TD
    A[Texto recebido] --> B{É atalho do teclado fixo?}
    B -- sim --> B1[_processar_atalho]
    B -- não --> C{Fluxo de chamado ativo?}
    C -- sim --> C1[crud_processar: grava o passo]
    C -- não --> D[classificar]
    D --> E[hist_add user]
    E --> F[pipeline_processar_mensagem]
    F --> G{Tipo}
    G -- LOCAL / LOCAL_TENTATIVA --> L[repo_buscar_localizacao e formatação, sem IA]
    G -- ERRO --> R1[repo_buscar_erro + manuais]
    G -- PARAM --> R2[repo_buscar_parametro + manuais]
    G -- PERGUNTA / RELATORIO --> R3[repo_buscar_manuais]
    R1 & R2 & R3 --> I[chamar_ia]
    I --> M[_limpar_md]
    M --> N[Cabeçalho + registro em historico_manutencao]
    L --> O[Resposta ao usuário]
    N --> O
```

## 4. Classificador de intenção (`classifiers.py`)

Regras avaliadas em ordem; a primeira que casa decide.

| Ordem | Condição | Resultado |
|---|---|---|
| 1 | Regex `\bE(\d+)\b` | `ERRO`, ref = `E<n>` |
| 2 | Regex `\bP(\d{3,})\b` | `PARAM`, ref = `P<nnn>` |
| 3 | Palavras de relatório (relatório, atendimento, chamado, ocorrência, histórico, últimos registros) | `RELATORIO` |
| 4 | Texto contém termo de local | ver subárvore abaixo |
| 5 | Até 5 palavras, sem termo técnico nem de problema | `LOCAL_TENTATIVA` |
| 6 | Qualquer outro | `PERGUNTA` |

Subárvore da regra 4 (`tem_local` verdadeiro):

| Condição | Resultado |
|---|---|
| Também casa `_RE_BUSCA_LOCAL` (onde, fica, endereço, gps, mapa...) | `LOCAL` |
| Casa vocabulário de problema ou técnico | `PERGUNTA` |
| Nenhuma das anteriores | `LOCAL` |

Distinção crítica: **P com 3 ou mais dígitos é parâmetro**; **P com 1 ou 2 dígitos é sufixo de poço**. Por isso `P101` vira `PARAM` e `P05A` segue para a busca de local.

`LOCAL_TENTATIVA` tenta o banco primeiro; se não houver resultado, o tipo cai para `PERGUNTA`.

## 5. Pipeline (`pipeline_processar_mensagem`)

| Tipo | Contexto enviado à IA | Observação |
|---|---|---|
| `ERRO` | Linha da tabela `erros` + chunks de manual relacionados | Se o código não existir, busca manual por `erro <cod> SSW07` e o tipo vira `PERGUNTA` |
| `PARAM` | Linha de `parametros` (com flags) + chunks de manual | Mesmo fallback do erro |
| `PERGUNTA` | Chunks de `manuais_pdf` para até 6 termos extraídos | Sem chunks, o contexto é vazio e o prompt manda responder "não encontrei" |
| `RELATORIO` | Cai no ramo `else` (busca em manuais) | Veja `PROBLEMAS_CONHECIDOS.md` |
| `LOCAL` | Nenhum (sem IA) | Resposta formatada direto do banco |

Após a IA: `_limpar_md` remove markdown, o texto ganha um cabeçalho por tipo e o atendimento é gravado em `historico_manutencao` por `asyncio.create_task` (não bloqueia a resposta).

## 6. Motor de IA (`ai_engine.py`)

- Endpoint: `POST https://api.groq.com/openai/v1/chat/completions`
- Modelo: `llama-3.3-70b-versatile`, `temperature 0.15`, `top_p 0.9`, `max_tokens 1200`, timeout de 60 s
- Mensagens: `[system, ...histórico do usuário, user]`
- O prompt de sistema define persona, especialidades, regras absolutas (usar só o contexto, nunca inventar, nunca usar markdown) e três formatos de saída: `[ERRO]`, `[PARÂMETRO]`, `[PERGUNTA / MANUAL]`
- Em qualquer falha devolve uma mensagem fixa de indisponibilidade

## 7. Estados em memória (`states.py`)

| Estrutura | Tipo | Conteúdo |
|---|---|---|
| `_historico` | `dict[int, list[dict]]` | Últimas `MAX_HISTORY * 2` mensagens por usuário (padrão: 16) |
| `_crud` | `dict[int, dict]` | Estado do fluxo de chamado (`passo` + campos já preenchidos) |

Consequências: reiniciar o processo apaga ambos, e o bot deve rodar em **uma única instância**.

Fluxo de chamado (`_PASSOS_CRUD`): título, local, equipamento, data/hora, descrição. Depois vem o resumo com botões Confirmar, Recomeçar e Cancelar.

## 8. Padrões de interface

- **Callbacks** têm o formato `ACAO|parametro|uid`, divididos por `split("|")`.
- `safe_edit` tenta editar a mensagem do botão e, se falhar, envia uma nova.
- Respostas são truncadas em 4096 caracteres (limite do Telegram).
- Teclado fixo (`KB_FIXO`) + mapa `_ATALHOS` convertem o texto dos botões em ações.

## 9. Tratamento de erros

- `database.py` captura exceções, registra no log e devolve lista vazia ou `False`.
- `handler_callback` envolve o roteador em `try/except` e mostra "Erro interno" ao usuário.
- `ai_engine.py` nunca propaga exceção.
