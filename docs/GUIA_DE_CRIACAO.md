# Guia de criação do projeto do zero

Roteiro na ordem em que o projeto foi construído, útil para recriar ou entender cada decisão.

## Etapa 0 — Pré-requisitos

| Item | Como obter |
|---|---|
| Python 3.11 ou superior | python.org |
| Conta no Telegram | Para falar com o BotFather |
| Conta no Groq | console.groq.com, crie uma API key |
| Conta no Supabase | supabase.com, crie um projeto |

## Etapa 1 — Criar o bot no Telegram

1. No Telegram, abra o **@BotFather** e envie `/newbot`.
2. Escolha nome e username. Guarde o token (vai para `TELEGRAM_TOKEN`).
3. Opcional: `/setcommands` com a lista abaixo para aparecer o menu de comandos.

```
start - Menu principal
ajuda - Guia de uso
limpar - Apagar histórico
cancelar - Cancelar fluxo ativo
status - Status do sistema
relatorio - Relatório de atendimentos
erros - Lista de erros
parametros - Lista de parâmetros
erros_comuns - Erros mais frequentes
locais - Instalações
buscar - Buscar instalação
registro - Chamados manuais
```

## Etapa 2 — Preparar o banco (Supabase)

1. No painel do projeto, abra **SQL Editor**.
2. Execute `sql/schema.sql`.
3. Opcional: execute `sql/seed_example.sql` para dados fictícios.
4. Em **Project Settings → API**, copie a URL e a chave de serviço (`service_role`) para `SUPABASE_URL` e `SUPABASE_KEY`.

## Etapa 3 — Ambiente local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # preencha as variáveis
```

## Etapa 4 — Construção por camadas

Ordem recomendada, cada passo testável isoladamente:

| # | Arquivo | O que implementar | Como testar |
|---|---|---|---|
| 1 | `config.py` | `load_dotenv`, variáveis, constantes (`MAX_HISTORY=8`, `GROQ_TIMEOUT=60`, modelo) e logger `SIA` | `python -c "import config"` |
| 2 | `utils.py` | `norm` (minúsculas e sem acentos), `truncar` (4096), `extrair_termos` (até 6 palavras úteis, sem stopwords) | Chamar com frases de exemplo |
| 3 | `database.py` | `sb_get/post/patch/delete` e funções `repo_*` | Consultar `erros` e imprimir |
| 4 | `classifiers.py` | Regex de erro, parâmetro, local, relatório, problema e ação técnica; função `classificar` | Tabela de frases e tipos esperados |
| 5 | `states.py` | `_historico`, `hist_add`, `hist_clear`, `_crud`, `_PASSOS_CRUD`, `crud_iniciar` | Chamar `hist_add` em loop |
| 6 | `ai_engine.py` | `_SYSTEM_BASE`, `_montar_system`, `chamar_ia` | Chamar com contexto fictício |
| 7 | `formatters.py` | Formatadores de localização, lista, registro e resumo de chamado | Imprimir com dicionários de exemplo |
| 8 | `keyboards.py` | Menus inline, teclado fixo `KB_FIXO` e mapa `_ATALHOS` | Revisar callbacks |
| 9 | `handlers/commands.py` | Um handler por comando | `/start` e `/ajuda` |
| 10 | `handlers/callbacks.py` | `safe_edit`, `_limpar_md`, `handler_callback`, `_roteador` | Clicar cada botão |
| 11 | `handlers/messages.py` | Pipeline, atalhos, fluxo de chamado e `handler_mensagem` | Enviar `E01`, `P101`, `R1` |
| 12 | `main.py` | Registrar handlers na ordem correta e iniciar polling | `python main.py` |

Crie também `handlers/__init__.py` (vazio) para a pasta ser um pacote.

## Etapa 5 — Popular os dados

| Tabela | Fonte |
|---|---|
| `erros`, `parametros` | Tabelas do manual do fabricante |
| `manuais_pdf` | Texto do manual dividido em trechos de 500 a 1500 caracteres |
| `cco_localizacoes` | Lista de instalações; siga um padrão de nomes (nome base + sufixo) para a busca funcionar |

Trecho de exemplo para ingestão simples de um PDF:

```python
# scripts/ingerir_manual.py (exemplo; requer: pip install pypdf)
import httpx, os
from pypdf import PdfReader
from dotenv import load_dotenv
load_dotenv()

url = f"{os.environ['SUPABASE_URL']}/rest/v1/manuais_pdf"
headers = {"apikey": os.environ["SUPABASE_KEY"],
           "Authorization": f"Bearer {os.environ['SUPABASE_KEY']}",
           "Content-Type": "application/json"}

texto = "\n".join(p.extract_text() or "" for p in PdfReader("manual.pdf").pages)
chunks = [texto[i:i+1000] for i in range(0, len(texto), 1000)]
for n, c in enumerate(chunks):
    httpx.post(url, headers=headers, json={"content": c, "metadata": {"fonte": "manual.pdf", "chunk": n}})
```

## Etapa 6 — Executar e verificar

```bash
python main.py
```

Checklist de aceitação:

- [ ] `/start` mostra o menu e o teclado fixo
- [ ] `E01` devolve diagnóstico com cabeçalho "DIAGNÓSTICO DE FALHA"
- [ ] `P101` devolve ficha técnica
- [ ] `Onde fica Reservatório Exemplo R1?` responde sem IA
- [ ] `/registro add` conduz os 5 passos e salva
- [ ] `/status` lista contagens sem "FALHA"

## Etapa 7 — Implantação (opcional)

Exemplo de serviço systemd:

```ini
[Unit]
Description=SIA Bot
After=network-online.target

[Service]
WorkingDirectory=/opt/sia-bot
ExecStart=/opt/sia-bot/.venv/bin/python main.py
Restart=always
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

Rode **uma única instância**, pois os estados ficam em RAM.
