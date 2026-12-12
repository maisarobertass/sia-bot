# Referência

## Comandos

| Comando | Handler | Descrição |
|---|---|---|
| `/start` | `cmd_start` | Limpa o histórico e mostra menu inline + teclado fixo |
| `/ajuda`, `/help` | `cmd_ajuda` | Guia de uso |
| `/limpar` | `cmd_limpar` | Apaga histórico e fluxo ativo |
| `/cancelar` | `cmd_cancelar` | Cancela o fluxo de chamado |
| `/status` | `cmd_status` | Conta registros em 5 tabelas |
| `/relatorio` | `cmd_relatorio` | 8 últimos atendimentos e 5 últimos chamados |
| `/erros` | `cmd_erros` | Lista de erros com botões de diagnóstico |
| `/parametros` | `cmd_parametros` | Lista de parâmetros por categoria |
| `/erros_comuns` | `cmd_erros_comuns` | Top 8 erros consultados |
| `/locais` | `cmd_locais` | Lista agrupada por sistema |
| `/buscar <nome>` | `cmd_buscar` | Busca de instalação |
| `/registro` | `cmd_registro` | Menu de chamados; subcomandos abaixo |

Subcomandos de `/registro`: `add`, `listar`, `ver <id>`, `editar <id>`, `remover <id>`.

## Teclado fixo e atalhos

| Texto do botão | Ação interna |
|---|---|
| 🔧 SSW07 | `SSW07_MENU` |
| 📍 Localizar | `LOCAL_MENU` |
| 📖 Manual técnico | `MANUAL_MENU` |
| 📋 Chamados | `REG_MENU` |
| 📊 Relatório | `RELATORIO` |
| 🖥 Status sistema | `STATUS` |
| 🗒 Lista de erros | `LISTA_ERROS` |
| 🗒 Lista de parâmetros | `LISTA_PARAMS` |

## Callbacks inline

Formato: `ACAO|param1|param2`. O último segmento costuma ser o `uid` do usuário.

| Ação | Parâmetros | Efeito |
|---|---|---|
| `INICIO` | uid | Menu principal |
| `SSW07_MENU` | uid | Submenu de diagnóstico |
| `DIAG_MENU` / `PARAM_MENU` | uid | Instruções de consulta |
| `LOCAL_MENU` / `MANUAL_MENU` | uid | Instruções de consulta |
| `LISTA_ERROS` / `LISTA_PARAMS` / `LISTA_LOCAL` | uid | Listas |
| `DIAG_ERRO` | código | Diagnóstico direto com IA |
| `DIAG_PARAM` | código | Ficha técnica com IA |
| `ERRC_TOP` | uid | Ranking de erros |
| `RELATORIO` / `STATUS` | uid | Relatório e status |
| `REG_MENU` | uid | Menu de chamados |
| `REG_ADD` | uid | Inicia fluxo de novo chamado |
| `REG_LISTAR` | uid | Lista os 15 mais recentes |
| `REG_VER` | id, uid | Detalhe do chamado |
| `REG_EDIT` | id, uid | Opções de status |
| `REG_STATUS` | id, status, uid | Atualiza status |
| `REG_DEL_CONF` | id, uid | Pede confirmação |
| `REG_DEL_OK` | id, uid | Remove |
| `REG_OK` | uid | Salva o chamado do fluxo |
| `REG_CANCEL` | uid | Cancela o fluxo |

Limite do Telegram: `callback_data` até 64 bytes.

## Fluxo de chamado

```mermaid
stateDiagram-v2
    [*] --> Titulo: REG_ADD
    Titulo --> Local
    Local --> Equipamento
    Equipamento --> Data
    Data --> Descricao
    Descricao --> Resumo
    Resumo --> Salvo: REG_OK
    Resumo --> Titulo: Recomeçar
    Resumo --> [*]: Cancelar
    Titulo --> [*]: /cancelar
    Local --> [*]: /cancelar
    Equipamento --> [*]: /cancelar
    Data --> [*]: /cancelar
    Descricao --> [*]: /cancelar
    Salvo --> [*]
```

Status de chamado: `aberto` 🔴, `em andamento` 🟡, `resolvido` 🟢, `fechado` ⚫.

## Funções principais

| Módulo | Função | Papel |
|---|---|---|
| `classifiers` | `classificar(texto)` | Retorna `(tipo, referência)` |
| `messages` | `pipeline_processar_mensagem` | Monta contexto, chama IA, formata |
| `messages` | `handler_mensagem` | Entrada de texto; atalhos, fluxo, pipeline |
| `callbacks` | `handler_callback` / `_roteador` | Despacho de botões |
| `callbacks` | `safe_edit` | Edita ou reenvia a mensagem |
| `ai_engine` | `chamar_ia(uid, pergunta, tipo, contexto)` | Chamada ao Groq |
| `states` | `hist_add`, `hist_clear`, `crud_iniciar` | Estados em RAM |
| `utils` | `norm`, `truncar`, `extrair_termos` | Utilitários |

## Variáveis de ambiente

| Variável | Obrigatória | Uso |
|---|---|---|
| `TELEGRAM_TOKEN` | Sim | Token do BotFather |
| `GROQ_API_KEY` | Sim | Chave da API de IA |
| `SUPABASE_URL` | Sim | URL do projeto |
| `SUPABASE_KEY` | Sim | Chave de servidor |

Constantes em `config.py`: `MAX_HISTORY=8`, `GROQ_TIMEOUT=60.0`, `GROQ_MODEL="llama-3.3-70b-versatile"`.
