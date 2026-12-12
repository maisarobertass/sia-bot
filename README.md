# SIA — Sistema Inteligente de Apoio

Bot de Telegram para suporte técnico operacional. O operador digita um código de erro, um parâmetro, o nome de uma instalação ou uma pergunta livre, e o bot responde com dados cadastrados no banco, usando um LLM apenas para **redigir** a resposta, nunca para inventá-la.

> Esta é a versão genérica e simplificada do projeto. O domínio de exemplo é o de soft-starters (WEG SSW07), mas toda a base técnica (erros, parâmetros, manuais, localizações) é configurável e vive no seu próprio banco.

## Principais funcionalidades

| Módulo                   | O que faz                                                                                                         |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| Diagnóstico de erros     | Digite `E05`: o bot busca o erro na tabela `erros`, anexa trechos de manuais e pede à IA uma resposta estruturada |
| Consulta de parâmetros   | Digite `P401`: ficha técnica com categoria, ajuste de fábrica, unidade e flags                                    |
| Pergunta livre           | Busca textual em `manuais_pdf` e resposta ancorada nesses trechos                                                 |
| Localização              | Busca de instalações por nome, sistema, localidade ou endereço, **sem IA**                                        |
| Chamados manuais         | Fluxo guiado de 5 passos com confirmação, listagem, alteração de status e remoção                                 |
| Relatório e estatísticas | Últimos atendimentos, últimos chamados, ranking dos 8 erros mais consultados                                      |
| Status do sistema        | Contagem de registros por tabela                                                                                  |

## Princípios de projeto

1. **Dado primeiro, IA depois.** O pipeline consulta o banco e só então chama o modelo com esse contexto.
2. **Sem contexto, sem resposta inventada.** O prompt de sistema obriga a responder que não encontrou a informação.
3. **Localização sem IA.** Endereços e coordenadas vêm direto do banco.
4. **Resposta em texto puro.** O Telegram recebe texto sem markdown (há um limpador pós-IA).
5. **Simples de rodar.** Python assíncrono, polling, sem servidor web e sem URL pública.

## Arquitetura em uma imagem

```mermaid
flowchart LR
    U[Operador no Telegram] --> H[handlers]
    H --> C[classifiers.py]
    C --> P[pipeline em messages.py]
    P --> DB[(Supabase REST)]
    P --> AI[ai_engine.py - Groq]
    AI --> P
    P --> H --> U
```

Detalhes em [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md).

## Stack

| Função       | Tecnologia                                                            |
| ------------ | --------------------------------------------------------------------- |
| Linguagem    | Python 3.11+ (asyncio)                                                |
| Telegram     | python-telegram-bot 21.9 (polling)                                    |
| IA           | Groq API, modelo `llama-3.3-70b-versatile`, chamadas HTTP com `httpx` |
| Banco        | Supabase (PostgreSQL via PostgREST)                                   |
| Configuração | python-dotenv                                                         |

## Desenvolvimento assistido por IA

Este projeto foi desenvolvido com o apoio de ferramentas de Inteligência Artificial generativa como acelerador na estruturação do código, refatoração e documentação técnica. A definição da arquitetura, modelagem do banco de dados no Supabase, configuração das integrações (Telegram Bot API e Groq), revisão do código e validação funcional em ambiente real foram conduzidas e validadas manualmente durante todo o processo.

## Início rápido

```bash
git clone https://github.com/SEU-USUARIO/sia-bot.git
cd sia-bot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # preencha as 4 variáveis
# no Supabase: execute sql/schema.sql e, se quiser, sql/seed_example.sql

python main.py
```

Passo a passo completo, incluindo criação do bot, da chave Groq e do projeto Supabase, em [`docs/GUIA_DE_CRIACAO.md`](docs/GUIA_DE_CRIACAO.md).

## Estrutura do repositório

```
sia-bot/
├── main.py            # ponto de entrada: registra handlers e inicia o polling
├── config.py          # variáveis de ambiente, constantes e logger
├── database.py        # cliente REST do Supabase + funções repo_*
├── states.py          # estados em RAM (histórico da IA e fluxo de chamado)
├── utils.py           # normalização de texto, truncagem, extração de termos
├── classifiers.py     # classificador de intenção por regex
├── ai_engine.py       # prompt de sistema e chamada ao Groq
├── formatters.py      # formatação das respostas (localização, chamado, listas)
├── keyboards.py       # teclados inline e teclado fixo
├── handlers/
│   ├── __init__.py
│   ├── commands.py    # /start, /ajuda, /status, /buscar, /registro ...
│   ├── callbacks.py   # roteador único dos botões inline
│   └── messages.py    # texto livre, atalhos, pipeline e fluxo de chamado
├── sql/
│   ├── schema.sql         # esquema das tabelas
│   └── seed_example.sql   # dados fictícios de exemplo
└── docs/
```

## Comandos do bot

| Comando                                               | Função                                     |
| ----------------------------------------------------- | ------------------------------------------ |
| `/start`                                              | Menu principal                             |
| `/ajuda`                                              | Guia de uso                                |
| `/limpar`                                             | Apaga o histórico da conversa              |
| `/cancelar`                                           | Cancela o fluxo ativo                      |
| `/status`                                             | Contagem de registros e saúde geral        |
| `/relatorio`                                          | Atendimentos e chamados recentes           |
| `/erros` · `/parametros`                              | Listas navegáveis com botão de diagnóstico |
| `/erros_comuns`                                       | Top 8 erros mais consultados               |
| `/locais` · `/buscar <nome>`                          | Lista e busca de instalações               |
| `/registro [add\|listar\|ver N\|editar N\|remover N]` | Gestão de chamados                         |

Referência completa em [`docs/REFERENCIA.md`](docs/REFERENCIA.md).

## Documentação

| Documento                                                  | Conteúdo                                                                                      |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| [**DOCUMENTACAO_COMPLETA**](docs/DOCUMENTACAO_COMPLETA.md) | Manual único: BotFather, Groq, Supabase, execução, testes, implantação e solução de problemas |
| [ARQUITETURA](docs/ARQUITETURA.md)                         | Camadas, fluxo de mensagem, classificador, estados                                            |
| [BANCO_DE_DADOS](docs/BANCO_DE_DADOS.md)                   | Tabelas, colunas e consultas PostgREST                                                        |
| [GUIA_DE_CRIACAO](docs/GUIA_DE_CRIACAO.md)                 | Como montar o projeto do zero                                                                 |
| [REFERENCIA](docs/REFERENCIA.md)                           | Comandos, callbacks, atalhos e módulos                                                        |
| [ADAPTACAO](docs/ADAPTACAO.md)                             | Como trocar de domínio e remover dados de origem                                              |
| [PROBLEMAS_CONHECIDOS](docs/PROBLEMAS_CONHECIDOS.md)       | Bugs e melhorias identificados por engenharia reversa                                         |

## Segurança: leia antes de publicar

- Nunca suba `.env`, chaves ou dados reais de instalações.
- A versão atual **não tem controle de acesso**: qualquer usuário do Telegram que achar o bot pode usá-lo. Veja a melhoria sugerida em `PROBLEMAS_CONHECIDOS.md`.
- Mantenha as chaves do Supabase apenas no servidor.

## Roadmap sugerido

- [ ] Lista de usuários autorizados
- [ ] Codificar termos de busca antes de enviá-los ao PostgREST
- [ ] Testes automatizados do classificador
- [ ] Persistência de estados (para mais de uma instância)
- [ ] Script de ingestão de manuais em PDF

## Licença

Defina a licença do repositório (por exemplo MIT) e adicione o arquivo `LICENSE`.
