import re
import unicodedata

STOPWORDS = {
    "como", "para", "qual", "quais", "onde", "quando", "porque", "por",
    "que", "com", "sem", "uma", "uns", "umas", "dos", "das", "nos", "nas",
    "pelo", "pela", "pelos", "pelas", "este", "esta", "isso", "isto",
    "aqui", "ali", "sobre", "fazer", "pode", "posso", "esta", "estao",
    "fica", "ficam", "tenho", "preciso", "saber", "meu", "minha",
}


def norm(txt: str) -> str:
    """Converte para minúsculas e remove acentos."""
    nfkd = unicodedata.normalize("NFKD", txt or "")
    sem_acento = "".join(c for c in nfkd if not unicodedata.combining(c))
    return sem_acento.lower().strip()


def truncar(txt: str, n: int = 4096) -> str:
    """Corta o texto no limite de caracteres de uma mensagem do Telegram."""
    if not txt or len(txt) <= n:
        return txt
    return txt[: n - 3] + "..."


def extrair_termos(texto: str) -> list[str]:
    """Extrai até 6 palavras úteis (3+ caracteres, sem stopwords) para busca em manuais."""
    palavras = re.findall(r"[a-z0-9]+", norm(texto))
    uteis = [p for p in palavras if len(p) >= 3 and p not in STOPWORDS]
    vistos = []
    for p in uteis:
        if p not in vistos:
            vistos.append(p)
    return vistos[:6]