# Problemas conhecidos e melhorias

Lista obtida por leitura do código (engenharia reversa). Os itens 1 a 4 são erros que quebram funcionalidades e valem correção antes de publicar.

## Erros que quebram funcionalidades

| # | Arquivo | Problema | Efeito | Correção |
|---|---|---|---|---|
| 1 | `handlers/callbacks.py` | `datetime` e `timezone` são usados (`STATUS`, `REG_OK`) mas não importados | Botões Status e Confirmar chamado caem em "Erro interno" | `from datetime import datetime, timezone` |
| 2 | `handlers/commands.py` | `repo_buscar_erro` é usado em `cmd_erros_comuns` mas não importado | `/erros_comuns` falha com `NameError` quando há ranking | Adicionar `repo_buscar_erro` ao import de `database` |
| 3 | `handlers/callbacks.py` (`RELATORIO`) | `lines.append(...)` em vez de `linhas.append(...)` | Falha quando não há atendimentos | Trocar para `linhas` |
| 4 | `handlers/callbacks.py` (`REG_OK`) | Após salvar, exibe `kb_confirmar_chamado` (Confirmar/Recomeçar/Cancelar) | Usuário pode salvar de novo ou ficar sem navegação | Mostrar botões "Ver chamados" e "Menu principal" |

## Falhas de lógica

| # | Onde | Problema | Sugestão |
|---|---|---|---|
| 5 | `messages.handler_mensagem` + `ai_engine.chamar_ia` | A pergunta do usuário entra duas vezes no prompt: `hist_add` grava antes do pipeline e `chamar_ia` anexa de novo | Gravar o histórico só depois da resposta, ou não reanexar a pergunta |
| 6 | `messages.handler_mensagem` | O histórico guarda a resposta já formatada (cabeçalhos e separadores), não o texto da IA | Gravar `resposta_ia` |
| 7 | `classifiers` + pipeline | `RELATORIO` não tem contexto próprio: cai na busca de manuais, embora o prompt fale em "atendimentos recentes" | Montar o contexto com `repo_historico_listar` |
| 8 | `messages.handler_mensagem` | `classificar` roda duas vezes (no handler e no pipeline) | Classificar uma vez e passar `(tipo, ref)` |
| 9 | `/status` | "IA Groq" e "Supabase" aparecem sempre como `OK`; contagem limitada a 1000 | Testar de fato e usar `Prefer: count=exact` |
| 10 | `truncar` | Corta em 4096 sem respeitar linhas | Dividir em várias mensagens |
| 11 | `_limpar_md` | Remove qualquer `#` e `*` do texto, inclusive legítimos (ex.: "#2") | Remover só marcadores de cabeçalho no início da linha |
| 12 | `cmd_registro` | `ver`, `editar` e `remover` com argumento inválido retornam sem resposta | Enviar mensagem de uso |
| 13 | `database.sb_post/patch/delete` | Respostas não 2xx não são registradas no log | Logar status e corpo |

## Segurança

| # | Risco | Detalhe | Mitigação |
|---|---|---|---|
| S1 | Sem controle de acesso | Qualquer usuário do Telegram pode usar o bot e gerar chamadas pagas ao LLM | Lista `ALLOWED_USER_IDS` no `.env` e verificação em todos os handlers |
| S2 | Termos sem codificação em URL | O texto do usuário vai direto à query PostgREST (`ilike.*{texto}*`); caracteres como `&`, `,` e `)` alteram a consulta | `urllib.parse.quote` ou `params=` do `httpx` |
| S3 | `uid` no `callback_data` não é validado | Em grupos, outro usuário pode clicar nos botões de alguém | Comparar `uid` do callback com `effective_user.id` |
| S4 | Chave com privilégio de servidor | Dá acesso total ao banco | Manter só no servidor, com RLS ligado |
| S5 | Sem limite de uso | Mensagens em sequência geram custo | Rate limit por usuário |
| S6 | Prompt injection | Texto de manual ou do usuário vai ao prompt | Já mitigado em parte pela regra "somente contexto"; revisar ao ingerir manuais de terceiros |

## Qualidade e manutenção

- `config.py` não valida variáveis obrigatórias; falhe cedo se alguma for `None`.
- Textos de interface repetidos em vários arquivos; centralizar em um módulo.
- Não há testes. Comece pelo `classificar` (tabela de frases e tipos esperados) e por `extrair_termos`.
- Importações não usadas (`kb_ssw07_menu` em `commands.py`, `sys` em `keyboards.py` etc.).
- Estados em RAM impedem múltiplas instâncias e se perdem ao reiniciar.
- Handlers de comando repetem a lógica dos callbacks (relatório, status, erros comuns); extrair funções compartilhadas.
