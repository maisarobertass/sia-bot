# Adaptação para outro domínio e remoção de dados de origem

O código foi escrito para um contexto operacional específico. Este guia lista o que trocar para publicar uma versão neutra ou reaproveitar o projeto em outra área.

## 1. Checklist de anonimização antes de publicar

Marque cada item antes do primeiro `git push`.

- [ ] Nenhum `.env`, token, chave ou JSON de credencial no repositório (`git log -p | grep -i key` para conferir o histórico)
- [ ] Nenhum export de tabela real (localizações, chamados, histórico de atendimentos)
- [ ] Nenhum nome de pessoa, matrícula, telefone ou username de Telegram
- [ ] Nenhuma URL real do Supabase
- [ ] Textos da interface sem nome da empresa e sem nomes de instalações reais

## 2. Textos a trocar no código

| Arquivo | Conteúdo específico | Substituir por |
|---|---|---|
| `ai_engine.py` | Persona "assistente técnica oficial da <empresa>", lista de especialidades, "Contate o CCO" | Texto neutro, por exemplo "assistente técnica de suporte operacional" e "Contate o responsável técnico" |
| `main.py` | Banner de versão com nome da empresa | Nome do projeto |
| `commands.py` | Títulos de `/start`, `/ajuda`, `/status`, `/relatorio`; exemplos de `/buscar`; texto de `/locais` | Nome do projeto e exemplos fictícios |
| `handlers/callbacks.py` | Títulos de `INICIO`, `STATUS`, `RELATORIO`; exemplos em `LOCAL_MENU` e `DIAG_MENU` | Idem |
| `handlers/messages.py` | Exemplos em `LOCAL_MENU`; título "LOCALIZAÇÃO — CCO" | Idem |
| `formatters.py` | Títulos "LOCALIZAÇÃO CCO", "INSTALAÇÕES MONITORADAS — CCO" | Títulos genéricos |
| `states.py` | Exemplos dos passos do chamado | Exemplos fictícios (`Reservatório R1`, `Bomba 01`) |
| `classifiers.py` | Termos como `cco`, siglas de instalação e vocabulário técnico | Siglas e termos do seu domínio |

Para localizar tudo de uma vez:

```bash
grep -rn -i -E "nome-da-empresa|cco|seus-bairros|suas-siglas" --include=*.py .
```

Dica: ao anonimizar, substitua os textos por constantes em `config.py` (`BOT_NAME`, `ORG_NAME`, `CONTACT_LABEL`) para trocar tudo em um lugar.

## 3. Trocar o domínio técnico

| O que muda | Onde |
|---|---|
| Equipamento (ex.: outro inversor ou CLP) | Conteúdo das tabelas `erros` e `parametros`; prompt `_SYSTEM_BASE` |
| Padrão dos códigos | Regex `_RE_ERRO` e `_RE_PARAM` em `classifiers.py` |
| Tipos de instalação | `icons` em `formatters._formatar_lista_instalacoes` e regex `_RE_LOCAL` |
| Formato de resposta | Seções `[ERRO]`, `[PARÂMETRO]`, `[PERGUNTA / MANUAL]` no prompt |
| Rótulos dos menus | `keyboards.py` e `_ATALHOS` |

## 4. Trocar de provedor de IA

`ai_engine.chamar_ia` usa o formato de chat compatível com OpenAI. Para outro provedor compatível, troque a URL, o modelo (`GROQ_MODEL`) e a chave. Para provedores com formato diferente, adapte o corpo da requisição e a leitura de `choices[0].message.content`.

## 5. Trocar de banco

Todo acesso a dados passa por `database.py`. Para usar outro banco, reimplemente as funções `repo_*` mantendo as assinaturas; os demais módulos não precisam mudar.

## 6. Dados de teste seguros

Use `sql/seed_example.sql` (valores fictícios). Para demonstrações, nunca copie dados reais; gere nomes inventados com um padrão consistente (nome base + sufixo) para que a busca por tokens funcione.
