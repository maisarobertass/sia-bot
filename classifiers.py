import re
from utils import norm

_RE_ERRO = re.compile(r"\be-?(\d{1,3})\b", re.IGNORECASE)
_RE_PARAM = re.compile(r"\bp-?(\d{3,4})\b", re.IGNORECASE)

_TERMOS_RELATORIO = ("relatorio", "historico", "atendimentos", "ultimos registros", "chamados")
_TERMOS_LOCAL_INTENCAO = ("onde fica", "localizacao", "endereco", "mapa", "coordenadas", "como chegar")
_TERMOS_LOCAL_TIPO = ("reservatorio", "poco", "estacao", "eee", "eta", "booster", "elevatoria")
_SINAIS_TECNICOS = ("como", "por que", "porque", "reset", "resetar", "falha", "erro", "parametro", "manual", "ligar", "desligar", "?")


def classificar(texto: str) -> tuple[str, str]:
    """Retorna (tipo, referencia) para direcionar o pipeline."""
    t_norm = norm(texto)

    m_erro = _RE_ERRO.search(t_norm)
    if m_erro:
        return ("ERRO", f"E{m_erro.group(1)}")

    m_param = _RE_PARAM.search(t_norm)
    if m_param:
        return ("PARAM", f"P{m_param.group(1)}")

    if any(p in t_norm for p in _TERMOS_RELATORIO):
        return ("RELATORIO", "")

    if any(p in t_norm for p in _TERMOS_LOCAL_INTENCAO) or any(p in t_norm for p in _TERMOS_LOCAL_TIPO):
        termo_limpo = t_norm
        for p in _TERMOS_LOCAL_INTENCAO:
            termo_limpo = termo_limpo.replace(p, "")
        termo_limpo = re.sub(r"[?.,!]", "", termo_limpo).strip()
        return ("LOCAL", termo_limpo or texto.strip())

    palavras = t_norm.split()
    if len(palavras) <= 5 and not any(s in t_norm for s in _SINAIS_TECNICOS):
        return ("LOCAL_TENTATIVA", texto.strip())

    return ("PERGUNTA", "")
