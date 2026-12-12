# Banco de dados

O bot acessa o Supabase pela API REST (PostgREST) em `{SUPABASE_URL}/rest/v1/{tabela}`, com os cabeçalhos `apikey` e `Authorization: Bearer <chave>`. O esquema abaixo foi **reconstruído a partir do código**; o script completo está em [`sql/schema.sql`](../sql/schema.sql).

## Tabelas

| Tabela | Uso | Acesso |
|---|---|---|
| `erros` | Catálogo de erros | Leitura |
| `parametros` | Catálogo de parâmetros | Leitura |
| `manuais_pdf` | Trechos (chunks) dos manuais | Leitura |
| `cco_localizacoes` | Instalações e endereços | Leitura |
| `historico_manutencao` | Log de cada atendimento | Escrita e leitura |
| `registros_manuais` | Chamados abertos pelos operadores | CRUD |

> O nome `cco_localizacoes` vem do projeto original. Ao adaptar, você pode renomear para `localizacoes` (ajuste em `database.py`, `commands.py` e `callbacks.py`).

### erros

| Coluna | Tipo | Uso |
|---|---|---|
| `codigo` | text | Chave de busca, sempre em maiúsculas (`E05`) |
| `nome` | text | Título do erro |
| `causa` | text | Causa técnica enviada à IA |
| `severidade` | text | `critico`, `aviso` ou `info` |

### parametros

| Coluna | Tipo | Uso |
|---|---|---|
| `codigo` | text | `P101`, `P401`... |
| `numero` | integer | Ordenação das listas |
| `nome`, `categoria` | text | Exibição e contexto |
| `ajuste_fabrica`, `unidade` | text | Valor padrão e unidade (`N/A` se vazio) |
| `somente_leitura`, `desabilitado` | boolean | Viram observações no contexto da IA |

### manuais_pdf

| Coluna | Tipo | Uso |
|---|---|---|
| `content` | text | Trecho do manual, buscado com `ilike` |
| `metadata` | jsonb | Origem do trecho |

Ingestão não faz parte do código atual. Para popular: extraia o texto dos PDFs, divida em trechos de 500 a 1500 caracteres e insira uma linha por trecho.

### cco_localizacoes

| Coluna | Tipo | Uso |
|---|---|---|
| `item` | integer | Ordenação da lista completa |
| `descricao` | text | Nome da instalação (campo principal de busca) |
| `sistema` | text | Tipo, usado para agrupar na lista |
| `localidade`, `endereco` | text | Município e endereço |
| `latitude`, `longitude` | text | Coordenadas |
| `google_maps` | text | Link do mapa |

### historico_manutencao

| Coluna | Uso |
|---|---|
| `telegram_user_id` | ID do usuário como texto |
| `operador` | Username ou primeiro nome |
| `tipo_consulta` | `ERRO`, `PARAM`, `LOCAL`, `PERGUNTA`... |
| `codigo_referencia` | Até 50 caracteres |
| `pergunta` | Até 500 caracteres |
| `resposta` | Até 1000 caracteres |
| `data_hora` | UTC |

### registros_manuais

| Coluna | Uso |
|---|---|
| `id` | Número do chamado |
| `operador`, `titulo` (até 120), `local` (até 100), `equipamento` (até 100) | Dados informados |
| `data_ocorrencia` | Texto livre (até 80), não é timestamp |
| `descricao` | Até 2000 caracteres |
| `status` | `aberto`, `em andamento`, `resolvido`, `fechado` |
| `criado_em` | UTC |

## Funções de acesso (`database.py`)

| Função | Operação |
|---|---|
| `sb_get`, `sb_post`, `sb_patch`, `sb_delete` | Primitivas HTTP; erros viram `[]` ou `False` |
| `repo_buscar_erro(codigo)` | `erros?codigo=eq.E05` |
| `repo_buscar_parametro(codigo)` | `parametros?codigo=eq.P401` |
| `repo_buscar_manuais(termos, limite=4)` | `ilike` AND com 2 termos; fallback com 1 termo |
| `repo_buscar_localizacao(texto)` | Tenta `descricao`, `sistema`, `localidade`, `endereco`; depois por tokens (até 3) |
| `repo_listar_instalacoes()` | Lista ordenada por `item` |
| `repo_registros_listar / por_id / criar / atualizar / deletar` | CRUD de chamados |
| `repo_historico_listar(limite)` | Últimos atendimentos |
| `repo_erros_comuns(limite=200)` | Conta `codigo_referencia` dos últimos 200 atendimentos `ERRO`; devolve top 8 |
| `repo_registrar_atendimento(...)` | Insere em `historico_manutencao` |

## Consultas PostgREST montadas pelo código

| Objetivo | Query |
|---|---|
| Erro por código | `erros?codigo=eq.E05` |
| Lista de erros | `erros?order=codigo.asc&select=codigo,nome,severidade` |
| Lista de parâmetros | `parametros?order=numero.asc&select=codigo,numero,nome,categoria` |
| Manual (2 termos) | `manuais_pdf?content=ilike.*t1*&content=ilike.*t2*&limit=4&select=content,metadata` |
| Localização | `cco_localizacoes?descricao=ilike.*valor*&limit=15` |
| Chamados recentes | `registros_manuais?order=criado_em.desc&limit=15&select=...` |
| Ranking de erros | `historico_manutencao?tipo_consulta=eq.ERRO&order=data_hora.desc&limit=200&select=codigo_referencia,data_hora` |

## Segurança dos dados

- O bot usa uma chave com privilégio de servidor; mantenha-a só no `.env`.
- O `schema.sql` habilita RLS sem políticas públicas, bloqueando acesso direto com a chave anônima.
- Os termos digitados pelo usuário entram na URL sem codificação; veja `PROBLEMAS_CONHECIDOS.md`.
