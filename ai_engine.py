import httpx
from config import GROQ_API_KEY, GROQ_MODEL, GROQ_TIMEOUT, log
from states import hist_get

_SYSTEM_BASE = """Você é o SIA (Sistema Inteligente de Apoio), um assistente técnico operacional para equipes de campo e manutenção.

REGRAS ABSOLUTAS:
1. Use EXCLUSIVAMENTE as informações fornecidas no CONTEXTO abaixo.
2. Se o contexto não trouxer a informação necessária, responda exatamente: "Não encontrei essa informação nos meus registros."
3. Nunca invente códigos, valores, procedimentos ou especificações técnicas.
4. Responda em texto puro, sem usar markdown (não use asteriscos, hashtags, crases ou negrito).
5. Seja direto, claro e objetivo.

FORMATOS DE RESPOSTA:
- [ERRO]: informe Nome da Falha, Severidade, Causas Prováveis e Ações Recomendadas.
- [PARÂMETRO]: informe Nome, Categoria, Ajuste de Fábrica, Unidade e Observações.
- [PERGUNTA / MANUAL]: responda de forma direta com base nos trechos do manual.
"""


def _montar_system(tipo: str, contexto: str) -> str:
    rotulos = {
        "ERRO": "DADOS DO ERRO E MANUAIS",
        "PARAM": "DADOS DO PARÂMETRO E MANUAIS",
        "PERGUNTA": "TRECHOS DOS MANUAIS TÉCNICOS",
    }
    rotulo = rotulos.get(tipo, "CONTEXTO TÉCNICO")
    return f"{_SYSTEM_BASE}\n\nTIPO DA CONSULTA: [{tipo}]\n{rotulo}:\n{contexto}"


async def chamar_ia(uid: int, pergunta: str, tipo: str, contexto: str) -> str | None:
    if not GROQ_API_KEY:
        log.error("GROQ_API_KEY não configurada no .env")
        return None
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    mensagens = [
        {"role": "system", "content": _montar_system(tipo, contexto)},
        *hist_get(uid),
        {"role": "user", "content": pergunta},
    ]
    payload = {
        "model": GROQ_MODEL,
        "messages": mensagens,
        "temperature": 0.15,
        "top_p": 0.9,
        "max_tokens": 1200,
    }
    try:
        async with httpx.AsyncClient(timeout=GROQ_TIMEOUT) as client:
            r = await client.post(url, headers=headers, json=payload)
            if r.status_code != 200:
                log.error(f"Groq HTTP {r.status_code}: {r.text}")
                return None
            data = r.json()
            conteudo = data["choices"][0]["message"]["content"].strip()
            return conteudo or None
    except Exception as e:
        log.error(f"Groq erro: {e}")
        return None