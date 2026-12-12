# SIA — Documentação Completa

Manual único para entender, montar, configurar, executar e manter o projeto, do BotFather até a implantação em servidor.

## Sumário

1. [O que é o projeto](#1-o-que-é-o-projeto)
2. [Como o sistema funciona (visão geral)](#2-como-o-sistema-funciona-visão-geral)
3. [Pré-requisitos](#3-pré-requisitos)
4. [Passo 1 — Criar o bot no Telegram (BotFather)](#4-passo-1--criar-o-bot-no-telegram-botfather)
5. [Passo 2 — Criar a chave da IA (Groq)](#5-passo-2--criar-a-chave-da-ia-groq)
6. [Passo 3 — Criar o banco de dados (Supabase)](#6-passo-3--criar-o-banco-de-dados-supabase)
7. [Passo 4 — Preparar o projeto no computador](#7-passo-4--preparar-o-projeto-no-computador)
8. [Estrutura de pastas e arquivos](#8-estrutura-de-pastas-e-arquivos)
9. [Explicação detalhada de cada módulo](#9-explicação-detalhada-de-cada-módulo)
10. [Passo 5 — Popular o banco com dados](#10-passo-5--popular-o-banco-com-dados)
11. [Passo 6 — Executar o bot](#11-passo-6--executar-o-bot)
12. [Como usar o bot (roteiro de testes)](#12-como-usar-o-bot-roteiro-de-testes)
13. [Implantação em servidor](#13-implantação-em-servidor)
14. [Solução de problemas](#14-solução-de-problemas)
15. [Segurança, manutenção e evolução](#15-segurança-manutenção-e-evolução)
16. [Glossário](#16-glossário)

---

## 1. O que é o projeto

O **SIA (Sistema Inteligente de Apoio)** é um bot de Telegram que apoia operadores e técnicos de campo com informação técnica rápida. Em vez de procurar em manuais, planilhas e mensagens soltas, a pessoa escreve no chat e recebe a resposta.

O que o bot faz:

| Função | Exemplo de uso | Usa IA? |
|---|---|---|
| Diagnóstico de erro de equipamento | Digitar `E05` | Sim |
| Ficha de parâmetro | Digitar `P401` | Sim |
| Pergunta técnica livre | "Como resetar o equipamento?" | Sim |
| Localização de instalações | "Onde fica Reservatório R1?" | Não |
| Chamados manuais | `/registro add` | Não |
| Relatório e ranking de erros | `/relatorio`, `/erros_comuns` | Não |
| Status do sistema | `/status` | Não |

**Princípio central: dado primeiro, IA depois.** O bot busca a informação no seu banco e só então pede ao modelo de linguagem que *redija* a resposta com base nesse material. Se não houver material, o bot responde que não encontrou. Isso reduz respostas inventadas, o que é crítico em contexto operacional.

> Esta versão é genérica. O domínio de exemplo é o de soft-starters (WEG SSW07), mas o conteúdo (erros, parâmetros, manuais, instalações) vem do **seu** banco, e você pode trocá-lo por qualquer outro equipamento.

## 2. Como o sistema funciona (visão geral)

Quatro serviços externos conversam com o seu código Python:

```mermaid
flowchart LR
    U[Usuário no Telegram] <--> T[Telegram Bot API]
    T <-->|polling| B[Seu bot Python]
    B <-->|HTTP REST| S[(Supabase - banco)]
    B <-->|HTTP| G[Groq - LLM]
```

| Serviço | Papel | Credencial |
|---|---|---|
| Telegram Bot API | Entrega mensagens e cliques ao bot | `TELEGRAM_TOKEN` |
| Groq | Gera o texto das respostas | `GROQ_API_KEY` |
| Supabase | Guarda erros, parâmetros, manuais, instalações, chamados e histórico | `SUPABASE_URL`, `SUPABASE_KEY` |

**Polling:** o bot pergunta ao Telegram, de tempos em tempos, se há mensagens novas. Por isso não precisa de domínio, HTTPS nem servidor web; basta uma máquina com internet.

**Ciclo de uma mensagem:**

1. O usuário envia `E05`.
2. O classificador identifica "erro" pelo padrão da letra E seguida de números.
3. O bot busca `E05` na tabela `erros` e trechos relacionados em `manuais_pdf`.
4. Esse material vai ao Groq dentro do prompt de sistema, junto com o histórico recente.
5. A resposta passa por um limpador de markdown, ganha cabeçalho e é enviada.
6. O atendimento é gravado em `historico_manutencao` em segundo plano.

## 3. Pré-requisitos

| Item | Detalhe |
|---|---|
| Python | 3.11 ou superior (`python --version`) |
| Git | Para clonar e versionar |
| Editor | VS Code ou similar |
| Telegram | Conta ativa, no celular ou desktop |
| Groq | Conta gratuita em console.groq.com |
| Supabase | Conta gratuita em supabase.com |
| Internet | Saída HTTPS para `api.telegram.org`, `api.groq.com` e `*.supabase.co` |

## 4. Passo 1 — Criar o bot no Telegram (BotFather)

O **BotFather** é o bot oficial do Telegram para criar e configurar bots.

### 4.1 Criar o bot

1. Abra o Telegram e busque por **@BotFather** (confirme o selo azul de verificado).
2. Toque em **Iniciar** (ou envie `/start`).
3. Envie `/newbot`.
4. O BotFather pergunta o **nome de exibição**. Exemplo: `SIA Suporte Técnico`. Pode ter espaços e acentos.
5. Depois pergunta o **username**. Regras: termina em `bot`, só letras, números e `_`, e deve ser único. Exemplo: `sia_suporte_demo_bot`.
6. Ao concluir, ele envia uma mensagem com o **token**, parecido com:

```
123456789:AAExampleTokenGeradoPeloBotFather
```

7. Copie e guarde o token. Ele vai para a variável `TELEGRAM_TOKEN` do arquivo `.env`.

> **O token é uma senha.** Quem o tiver controla o bot. Nunca publique no GitHub, em prints ou em mensagens. Se vazar, use `/revoke` no BotFather para gerar outro (e atualize o `.env`).

### 4.2 Configurar a aparência e o menu do bot

Todos os comandos abaixo são enviados ao BotFather; ele pede para você escolher o bot e depois digitar o valor.

| Comando | O que faz | Exemplo de valor |
|---|---|---|
| `/setdescription` | Texto mostrado na tela inicial do bot, antes do primeiro contato | `Assistente de suporte técnico: erros, parâmetros, localização e chamados.` |
| `/setabouttext` | Texto curto do perfil do bot | `Suporte técnico operacional` |
| `/setuserpic` | Foto do bot | Envie uma imagem quadrada |
| `/setcommands` | Menu de comandos (botão "/" no chat) | Veja bloco abaixo |
| `/setprivacy` | Privacidade em grupos | Mantenha **Enabled** se for usar só em conversa privada |

Para `/setcommands`, envie exatamente este bloco (sem barras, no formato `comando - descrição`):

```
start - Menu principal
ajuda - Guia de uso
limpar - Apagar histórico da conversa
cancelar - Cancelar fluxo ativo
status - Status do sistema
relatorio - Relatório de atendimentos
erros - Lista de erros
parametros - Lista de parâmetros
erros_comuns - Erros mais frequentes
locais - Todas as instalações
buscar - Buscar instalação
registro - Chamados manuais
```

### 4.3 Outros comandos úteis do BotFather

| Comando | Uso |
|---|---|
| `/mybots` | Lista seus bots e abre o painel de cada um |
| `/token` (dentro de `/mybots` → API Token) | Rever o token |
| `/revoke` | Gera novo token e invalida o antigo |
| `/setname` | Mudar o nome de exibição |
| `/deletebot` | Apagar o bot (irreversível) |

### 4.4 Descobrir o seu ID de usuário (recomendado)

Útil para restringir o acesso ao bot (melhoria S1 em `PROBLEMAS_CONHECIDOS.md`). Envie qualquer mensagem para **@userinfobot**; ele responde com o seu `Id` numérico. Anote.

## 5. Passo 2 — Criar a chave da IA (Groq)

1. Acesse **console.groq.com** e crie a conta (e-mail ou Google).
2. No menu, abra **API Keys** e clique em **Create API Key**.
3. Dê um nome (ex.: `sia-bot`) e copie a chave exibida. Ela só aparece uma vez.
4. Essa chave vai para `GROQ_API_KEY`.

Observações:

- O modelo usado é `llama-3.3-70b-versatile` (constante `GROQ_MODEL` em `config.py`). Se o provedor descontinuar o modelo, atualize esse valor.
- Planos gratuitos têm limite de requisições por minuto e por dia. Ao estourar, a API devolve HTTP 429 e o bot responde "SIA temporariamente indisponível".
- Cada mensagem que usa IA consome cota. Por isso a recomendação de restringir o acesso ao bot.

## 6. Passo 3 — Criar o banco de dados (Supabase)

### 6.1 Criar o projeto

1. Acesse **supabase.com**, entre e clique em **New project**.
2. Escolha organização, **nome** (ex.: `sia-bot`), **senha do banco** (guarde) e **região** mais próxima.
3. Aguarde alguns minutos até o projeto ficar pronto.

### 6.2 Criar as tabelas

1. No menu lateral, abra **SQL Editor** → **New query**.
2. Cole todo o conteúdo de `sql/schema.sql` e clique em **Run**.
3. Confira em **Table Editor** se as seis tabelas apareceram: `erros`, `parametros`, `manuais_pdf`, `cco_localizacoes`, `historico_manutencao`, `registros_manuais`.
4. Opcional: execute `sql/seed_example.sql` para inserir dados fictícios de teste.

### 6.3 Obter URL e chave

1. Abra **Project Settings → API** (em versões novas do painel pode aparecer como **API Keys**).
2. Copie a **Project URL** (formato `https://abcdefgh.supabase.co`) para `SUPABASE_URL`.
3. Copie a chave de servidor (**service_role** ou **secret key**) para `SUPABASE_KEY`.

> **Atenção:** a chave de servidor ignora as regras de segurança por linha (RLS) e dá acesso total ao banco. Ela só pode existir no `.env` do servidor. Nunca use no navegador nem publique.
>
> Se usar a chave **anon** por engano, com RLS ativo (como no `schema.sql`) todas as consultas voltam vazias e o bot parecerá "sem dados".

## 7. Passo 4 — Preparar o projeto no computador

### 7.1 Obter o código

```bash
git clone https://github.com/SEU-USUARIO/sia-bot.git
cd sia-bot
```

Ou crie a pasta manualmente e copie os arquivos `.py` mantendo a estrutura da seção 8.

### 7.2 Ambiente virtual e dependências

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Se o PowerShell bloquear o script: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Dependências (`requirements.txt`):

| Pacote | Versão | Para quê |
|---|---|---|
| `python-telegram-bot` | 21.9 | Biblioteca do Telegram (assíncrona) |
| `httpx` | 0.27.* | Chamadas HTTP ao Groq e ao Supabase |
| `python-dotenv` | 1.0.1 | Carrega o `.env` |

### 7.3 Arquivo `.env`

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

Preencha com os valores dos passos anteriores:

```
TELEGRAM_TOKEN=123456789:AAExampleTokenGeradoPeloBotFather
GROQ_API_KEY=gsk_sua_chave
SUPABASE_URL=https://abcdefgh.supabase.co
SUPABASE_KEY=sua_chave_de_servidor
```

Regras do `.env`: sem aspas, sem espaços ao redor do `=`, sem linhas em branco no meio do valor. O arquivo está no `.gitignore`; confirme com `git status` que ele não aparece para commit.

---

## 8. Estrutura de pastas e arquivos

```
sia-bot/
├── main.py                 # ponto de entrada
├── config.py               # variáveis, constantes, logger
├── database.py             # acesso ao Supabase (REST)
├── states.py               # memória de conversa e fluxo de chamado
├── utils.py                # funções de texto
├── classifiers.py          # decide o tipo de cada mensagem
├── ai_engine.py            # prompt de sistema e chamada ao Groq
├── formatters.py           # monta o texto das respostas
├── keyboards.py            # botões inline e teclado fixo
├── handlers/
│   ├── __init__.py         # vazio; torna a pasta um pacote Python
│   ├── commands.py         # /start, /ajuda, /status, /buscar, /registro...
│   ├── callbacks.py        # cliques nos botões inline
│   └── messages.py         # texto livre, atalhos, pipeline, fluxo de chamado
├── sql/
│   ├── schema.sql
│   └── seed_example.sql
├── docs/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Pontos importantes:

- Os módulos da raiz (`config`, `database`...) são importados direto (`from config import log`). Por isso o bot **deve ser executado a partir da raiz** do projeto: `python main.py`.
- Os handlers ficam no pacote `handlers` e são importados como `from handlers.commands import ...`. Sem `handlers/__init__.py` o Python não encontra o pacote em alguns ambientes.
- `.env` fica na raiz, ao lado do `main.py`.

## 9. Explicação detalhada de cada módulo

### 9.1 `config.py`

Carrega o `.env` com `load_dotenv()` e expõe:

| Nome | Valor | Uso |
|---|---|---|
| `TELEGRAM_TOKEN`, `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY` | Lidos do ambiente | Credenciais |
| `MAX_HISTORY` | 8 | Quantos turnos (pergunta + resposta) lembrar por usuário |
| `GROQ_TIMEOUT` | 60.0 | Segundos até desistir da IA |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Modelo |
| `log` | Logger `SIA` | Formato `data | nível | nome | mensagem` |

Limitação: se uma variável faltar, o valor é `None` e o erro só aparece mais tarde. Uma validação na inicialização é recomendada.

### 9.2 `utils.py`

| Função | O que faz | Exemplo |
|---|---|---|
| `norm(txt)` | Minúsculas e sem acentos | `"Reservatório"` → `"reservatorio"` |
| `truncar(txt, n=4096)` | Corta no limite de uma mensagem do Telegram | |
| `extrair_termos(texto)` | Até 6 palavras úteis (3+ caracteres, sem stopwords) para buscar nos manuais | `"Como resetar a SSW07?"` → `["resetar","ssw07"]` |

`STOPWORDS` é a lista de palavras ignoradas ("como", "para", "qual"...). Ajuste conforme o idioma e o vocabulário do seu domínio.

### 9.3 `database.py`

Camada de dados. Dois níveis:

**Primitivas HTTP** (`sb_get`, `sb_post`, `sb_patch`, `sb_delete`): montam a URL `{SUPABASE_URL}/rest/v1/{tabela}?{filtro}`, enviam com os cabeçalhos `apikey` e `Authorization`, e capturam exceções. Em erro, `sb_get` devolve `[]` e as demais devolvem `False`, sempre com log.

**Funções de repositório** (`repo_*`), as únicas que o resto do código deve usar:

| Função | Faz |
|---|---|
| `repo_buscar_erro(codigo)` | Um erro por código |
| `repo_buscar_parametro(codigo)` | Um parâmetro por código |
| `repo_buscar_manuais(termos, limite)` | Trechos de manual que contenham os termos (AND de 2 termos; se falhar, tenta 1) |
| `repo_buscar_localizacao(texto)` | Procura em `descricao`, depois `sistema`, `localidade`, `endereco`; por fim por palavras soltas |
| `repo_listar_instalacoes()` | Lista completa para o comando `/locais` |
| `repo_registros_listar / por_id / criar / atualizar / deletar` | CRUD de chamados |
| `repo_historico_listar(n)` | Últimos atendimentos |
| `repo_erros_comuns(200)` | Conta os códigos de erro mais consultados e devolve o top 8 |
| `repo_registrar_atendimento(...)` | Grava o log de cada consulta |

O filtro `ilike.*termo*` do PostgREST faz busca parcial sem diferenciar maiúsculas de minúsculas.

### 9.4 `classifiers.py`

A função `classificar(texto)` devolve `(tipo, referência)`. Tipos possíveis:

| Tipo | Quando | Exemplo |
|---|---|---|
| `ERRO` | Letra E seguida de números | `E05`, "deu E71 aqui" |
| `PARAM` | Letra P seguida de 3+ números | `P401` |
| `RELATORIO` | Palavras como relatório, atendimento, chamado, histórico | "últimos registros" |
| `LOCAL` | Termo de local + intenção de busca, ou só o termo | "onde fica R1" |
| `LOCAL_TENTATIVA` | Texto curto (até 5 palavras) sem sinais técnicos; tenta o banco antes | "Poço Exemplo" |
| `PERGUNTA` | Todo o resto | "Como resetar o equipamento?" |

A ordem das regras importa: a primeira que casa vence. Detalhe em `ARQUITETURA.md`.

Distinção importante: `P` + 3 ou mais dígitos é parâmetro; `P` + 1 ou 2 dígitos é número de poço (`P01`, `P5A`).

### 9.5 `states.py`

Memória em RAM (dicionários Python):

- `_historico[uid]`: lista de mensagens `{"role", "content"}` por usuário, limitada a `MAX_HISTORY * 2` itens. `hist_add` insere; `hist_clear` apaga (também apaga o fluxo de chamado).
- `_crud[uid]`: estado do fluxo de chamado. Guarda o `passo` atual e os campos já respondidos.
- `_PASSOS_CRUD`: os 5 passos (título, local, equipamento, data/hora, descrição) com o texto de cada pergunta.
- `crud_iniciar(destino, operador, uid)`: inicia o fluxo, aceitando como origem um comando, uma mensagem ou um clique de botão.

**Consequência:** se o processo reiniciar, a memória some. O usuário só recomeça o fluxo; o que já foi gravado no banco permanece.

### 9.6 `ai_engine.py`

Contém o **prompt de sistema** (`_SYSTEM_BASE`), que define:

- Persona e especialidades
- Regras absolutas: usar só o contexto, responder "não encontrei" quando faltar, nunca inventar valores, não usar markdown
- Três formatos de resposta: `[ERRO]`, `[PARÂMETRO]`, `[PERGUNTA / MANUAL]`

`_montar_system(tipo, contexto)` acrescenta ao prompt o tipo da consulta e o rótulo do contexto ("DADOS DO ERRO", "TRECHOS DOS MANUAIS TÉCNICOS"...).

`chamar_ia(uid, pergunta, tipo, contexto)` envia `[system, histórico, pergunta]` ao Groq com `temperature 0.15`, `top_p 0.9` e `max_tokens 1200`. A temperatura baixa deixa a resposta previsível. Qualquer falha devolve uma mensagem fixa de indisponibilidade.

**Personalização:** é aqui que você troca persona, domínio e formato de saída.

### 9.7 `formatters.py`

Funções que só montam texto, sem lógica de negócio:

| Função | Saída |
|---|---|
| `_formatar_localizacoes` | Ficha de uma ou mais instalações (sistema, município, endereço, coordenadas, link do mapa) |
| `_formatar_lista_instalacoes` | Lista agrupada por tipo, com ícone por grupo |
| `_formatar_registro` | Ficha completa ou resumo de uma linha de um chamado |
| `_resumo_crud` | Resumo para confirmar o chamado antes de salvar |

Ícones de status: 🔴 aberto, 🟡 em andamento, 🟢 resolvido, ⚫ fechado.

### 9.8 `keyboards.py`

- Teclados **inline** (botões abaixo da mensagem): menu principal, menu SSW07, listas de erros e parâmetros, menus de chamados, confirmações.
- `KB_FIXO`: teclado permanente na parte inferior da tela, com 8 botões.
- `_ATALHOS`: dicionário que converte o texto de cada botão do teclado fixo em uma ação interna.

Todo botão inline carrega um `callback_data` no formato `ACAO|parametro|uid` (máximo 64 bytes).

### 9.9 `handlers/commands.py`

Um handler por comando. Todos recebem `(update, ctx)`. Os de relatório, status, erros e chamados mostram "⏳ ..." primeiro e depois editam a mesma mensagem com o resultado (`msg.edit_text`). `cmd_registro` lê o primeiro argumento para decidir o subcomando (`add`, `listar`, `ver`, `editar`, `remover`).

### 9.10 `handlers/callbacks.py`

- `safe_edit`: tenta editar a mensagem do botão; se falhar (mensagem antiga, texto igual), envia uma nova.
- `_limpar_md`: remove `*`, `#` e crases da resposta da IA.
- `handler_callback`: confirma o clique (`query.answer()`), separa `callback_data` por `|` e chama `_roteador` dentro de `try/except`.
- `_roteador`: cadeia de `if acao == "..."` com todas as ações (tabela completa em `REFERENCIA.md`).

### 9.11 `handlers/messages.py`

O módulo mais importante do fluxo de texto:

| Função | Papel |
|---|---|
| `handler_mensagem` | Entrada: (1) atalho do teclado fixo, (2) fluxo de chamado ativo, (3) classificação e pipeline |
| `_processar_atalho` | Executa a ação de um botão do teclado fixo |
| `crud_processar` | Grava a resposta do passo atual do chamado e avança; aceita "cancelar" |
| `pipeline_processar_mensagem` | Monta o contexto por tipo, chama a IA, limpa, formata e registra |

### 9.12 `main.py`

Cria a aplicação com `Application.builder().token(...)`, registra handlers nesta ordem (callbacks, comandos, texto livre) e chama `run_polling(drop_pending_updates=True)`. O parâmetro descarta mensagens acumuladas enquanto o bot estava desligado.

## 10. Passo 5 — Popular o banco com dados

O bot só é útil com dados. Cada tabela e sua fonte:

### 10.1 Erros e parâmetros

Fonte: tabelas do manual do fabricante. Para cada linha, preencha:

- `erros`: `codigo` (maiúsculo, ex.: `E05`), `nome`, `causa`, `severidade` (`critico`, `aviso` ou `info`)
- `parametros`: `codigo` (`P101`), `numero` (101), `nome`, `categoria`, `ajuste_fabrica`, `unidade`, `somente_leitura`, `desabilitado`

Formas de inserir: **Table Editor** do Supabase (linha a linha), **importação de CSV** (botão *Import data from CSV* na tabela) ou comandos `insert` no SQL Editor.

> Copie os valores do manual oficial. Não preencha de memória nem com texto gerado por IA, pois o bot trata esses dados como verdade.

### 10.2 Manuais em trechos (`manuais_pdf`)

1. Extraia o texto do PDF do manual.
2. Divida em trechos de 500 a 1500 caracteres, de preferência em limites de parágrafo.
3. Insira cada trecho em `content`, com a origem em `metadata` (ex.: `{"fonte":"manual.pdf","pagina":12}`).

Exemplo de script (`scripts/ingerir_manual.py`):

```python
import os, httpx
from dotenv import load_dotenv
from pypdf import PdfReader   # pip install pypdf

load_dotenv()
url = f"{os.environ['SUPABASE_URL']}/rest/v1/manuais_pdf"
headers = {
    "apikey": os.environ["SUPABASE_KEY"],
    "Authorization": f"Bearer {os.environ['SUPABASE_KEY']}",
    "Content-Type": "application/json",
}

reader = PdfReader("manual.pdf")
for n_pag, pagina in enumerate(reader.pages, 1):
    texto = (pagina.extract_text() or "").strip()
    for i in range(0, len(texto), 1000):
        trecho = texto[i:i + 1000]
        if trecho:
            httpx.post(url, headers=headers,
                       json={"content": trecho, "metadata": {"fonte": "manual.pdf", "pagina": n_pag}})
```

PDFs escaneados (imagem) não têm texto extraível; use OCR antes.

### 10.3 Instalações (`cco_localizacoes`)

Preencha `descricao` (nome), `sistema` (tipo), `localidade`, `endereco`, `latitude`, `longitude` e `google_maps`. Use um **padrão de nomes consistente** (nome base + sufixo, por exemplo `Poço Central P1`), porque a busca depende do texto do campo `descricao`. O campo `item` define a ordem da lista.

### 10.4 Tabelas preenchidas pelo bot

`historico_manutencao` e `registros_manuais` são preenchidas durante o uso; não precisam de carga inicial.

## 11. Passo 6 — Executar o bot

Com o ambiente virtual ativo, na raiz do projeto:

```bash
python main.py
```

Saída esperada: o banner e logs de inicialização do `python-telegram-bot`. O terminal fica ocupado enquanto o bot roda; `Ctrl+C` encerra.

Em seguida, no Telegram, procure o username do bot e envie `/start`.

**Regra de ouro: apenas uma instância por token.** Dois processos ativos ao mesmo tempo causam o erro `Conflict: terminated by other getUpdates request`.

## 12. Como usar o bot (roteiro de testes)

Execute na ordem para validar tudo (com os dados de exemplo):

| # | Ação | Resultado esperado |
|---|---|---|
| 1 | `/start` | Menu inline + teclado fixo |
| 2 | `/ajuda` | Guia com a lista de comandos |
| 3 | Enviar `E01` | Cabeçalho "DIAGNÓSTICO DE FALHA" e resposta estruturada |
| 4 | Enviar `P101` | Cabeçalho "FICHA TÉCNICA" |
| 5 | Enviar `Onde fica Reservatório Exemplo R1?` | Ficha de localização, sem IA |
| 6 | `/buscar Poço` | Lista de instalações encontradas |
| 7 | `/locais` | Lista agrupada por tipo |
| 8 | Pergunta livre sobre o manual cadastrado | Resposta ancorada no trecho |
| 9 | Pergunta sem relação com os manuais | "Não encontrei essa informação nos meus registros..." |
| 10 | `/registro add` e responder os 5 passos | Resumo e botão "Confirmar e salvar" |
| 11 | `/registro listar` → abrir um chamado → alterar status | Status atualizado |
| 12 | `/relatorio` e `/erros_comuns` | Histórico dos testes anteriores |
| 13 | `/status` | Contagens por tabela |
| 14 | `/limpar` | "Sessão reiniciada" |

Se o teste 10 (salvar) ou o 13 (`/status`) mostrar "Erro interno", aplique as correções 1 a 4 de `PROBLEMAS_CONHECIDOS.md`.

## 13. Implantação em servidor

Para o bot ficar online 24 horas, rode em uma máquina ligada (VPS, servidor interno, Raspberry Pi).

### 13.1 Linux com systemd (recomendado)

```bash
sudo mkdir -p /opt/sia-bot && sudo chown $USER /opt/sia-bot
git clone https://github.com/SEU-USUARIO/sia-bot.git /opt/sia-bot
cd /opt/sia-bot
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
nano .env && chmod 600 .env
```

Arquivo `/etc/systemd/system/sia-bot.service`:

```ini
[Unit]
Description=SIA Bot Telegram
After=network-online.target
Wants=network-online.target

[Service]
User=SEU_USUARIO
WorkingDirectory=/opt/sia-bot
ExecStart=/opt/sia-bot/.venv/bin/python main.py
Restart=always
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
MemoryMax=512M

[Install]
WantedBy=multi-user.target
```

Ativar e acompanhar:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now sia-bot
sudo systemctl status sia-bot
journalctl -u sia-bot -f
```

Atualizar versão: `git pull && sudo systemctl restart sia-bot`.

### 13.2 Docker (alternativa)

`Dockerfile`:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "main.py"]
```

```bash
docker build -t sia-bot .
docker run -d --name sia-bot --restart unless-stopped --env-file .env sia-bot
docker logs -f sia-bot
```

### 13.3 Antes de ir para produção

- [ ] Restringir o acesso por lista de IDs de usuário
- [ ] Corrigir os 4 erros que quebram funcionalidades
- [ ] `.env` com permissão restrita e fora do Git
- [ ] Apenas uma instância ativa
- [ ] Rotina para acompanhar logs

## 14. Solução de problemas

| Sintoma | Causa provável | Solução |
|---|---|---|
| `ModuleNotFoundError: handlers` | Executando fora da raiz ou sem `handlers/__init__.py` | `cd` para a raiz e crie o arquivo vazio |
| `ModuleNotFoundError: telegram` | Ambiente virtual inativo ou dependências não instaladas | Ativar o `.venv` e rodar `pip install -r requirements.txt` |
| `telegram.error.InvalidToken` ou `Unauthorized` | Token errado, com espaço ou revogado | Conferir `.env`; gerar novo token com `/revoke` |
| `Conflict: terminated by other getUpdates request` | Duas instâncias com o mesmo token | Encerrar a outra (outro terminal, servidor, container) |
| Bot não responde, sem erros | Processo parado ou sem internet | Ver logs e conexão |
| Listas vazias e `/status` com "FALHA" | Chave `anon` com RLS, URL errada ou tabela inexistente | Usar a chave de servidor; conferir URL e `schema.sql` |
| `SB GET ... HTTP 401` nos logs | `SUPABASE_KEY` inválida | Copiar novamente a chave |
| `SB GET ... HTTP 404` | Nome de tabela diferente do esquema | Conferir os nomes em `database.py` |
| "SIA temporariamente indisponível" | Groq com chave inválida (401), limite excedido (429) ou timeout | Ver `Groq HTTP ...` nos logs |
| "Não encontrei essa informação..." sempre | `manuais_pdf` vazia ou termos sem correspondência | Popular os manuais; testar termos que existam nos trechos |
| Localização não encontrada | Nome diferente do cadastrado | Buscar por parte do nome; padronizar `descricao` |
| "Erro interno. Tente novamente." em botão | Erro no `_roteador` (veja o log com o traceback) | Ver itens 1 a 4 de `PROBLEMAS_CONHECIDOS.md` |
| Resposta cortada | Limite de 4096 caracteres do Telegram | Reduzir `max_tokens` ou dividir a mensagem |
| Bot esquece o fluxo de chamado | Reinício do processo (estado em RAM) | Recomeçar o fluxo |

Dica de diagnóstico: o log mostra uma linha por mensagem (`uid`, `tipo`, `ref`) e uma por clique de botão (`CALLBACK`). Use-as para ver como o classificador interpretou cada entrada.

## 15. Segurança, manutenção e evolução

### Segurança

1. **Segredos** só no `.env`. Se algum vazar (commit, print, chat), revogue e gere outro: BotFather (`/revoke`), painel do Groq e painel do Supabase.
2. **Controle de acesso:** hoje qualquer usuário do Telegram pode usar o bot. Mínimo recomendado: no início de cada handler, comparar `update.effective_user.id` com uma lista permitida no `.env`.
3. **Busca no banco:** o texto do usuário vai à URL sem codificação; aplicar `urllib.parse.quote`.
4. **Dados sensíveis:** não registre dados pessoais no histórico; ele guarda perguntas e respostas.
5. **Backup:** use o export do Supabase para as tabelas de dados e de chamados.

### Manutenção

| Tarefa | Frequência | Como |
|---|---|---|
| Atualizar dados técnicos | Ao mudar o equipamento | Editar tabelas no Supabase |
| Conferir logs | Semanal | `journalctl` ou `docker logs` |
| Atualizar dependências | Mensal | `pip list --outdated`, testar e fixar versões |
| Revisar modelo de IA | Ao receber aviso de descontinuação | Alterar `GROQ_MODEL` |
| Backup | Mensal ou conforme criticidade | Export CSV/SQL |

### Evolução sugerida

1. Corrigir os erros conhecidos e adicionar testes do classificador.
2. Controle de acesso por lista de usuários, depois por cadastro com aprovação.
3. Script de ingestão de manuais versionado no repositório.
4. Centralizar textos de interface em constantes (`BOT_NAME`, `ORG_NAME`).
5. Persistência de estados (por exemplo, tabela no Supabase) para permitir mais de uma instância.
6. Backend HTTP (FastAPI) reaproveitando classificador, pipeline e repositório, caso queira outros canais além do Telegram.

## 16. Glossário

| Termo | Significado |
|---|---|
| BotFather | Bot oficial do Telegram para criar e configurar bots |
| Token | Senha do bot, gerada pelo BotFather |
| Polling | O bot consulta o Telegram periodicamente em busca de mensagens |
| Handler | Função que trata um tipo de evento (comando, texto, clique) |
| Callback | Clique em botão inline; chega ao bot como texto (`ACAO|param`) |
| Teclado inline / fixo | Botões sob a mensagem / botões permanentes no rodapé |
| Supabase | Plataforma com banco PostgreSQL e API REST automática |
| PostgREST | Camada que transforma tabelas em endpoints REST |
| RLS | Row Level Security: regras de acesso por linha no PostgreSQL |
| Groq | Provedor de inferência rápida de modelos de linguagem |
| LLM | Modelo de linguagem (aqui, LLaMA 3.3 70B) |
| Prompt de sistema | Instruções fixas que definem o comportamento da IA |
| Chunk | Trecho de texto de um manual armazenado como uma linha |
| Pipeline | Sequência: classificar, buscar dados, chamar IA, formatar, registrar |
| venv | Ambiente virtual Python isolado |
| systemd | Gerenciador de serviços do Linux |
