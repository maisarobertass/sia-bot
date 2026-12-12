from config import MAX_HISTORY

_historico: dict[int, list[dict]] = {}
_crud: dict[int, dict] = {}

_PASSOS_CRUD = [
    ("titulo", "1/5 — Informe o título do chamado:"),
    ("local", "2/5 — Informe o local / instalação:"),
    ("equipamento", "3/5 — Informe o equipamento envolvido:"),
    ("data_ocorrencia", "4/5 — Informe a data e hora da ocorrência:"),
    ("descricao", "5/5 — Descreva o problema ou serviço realizado:"),
]


def hist_get(uid: int) -> list[dict]:
    return _historico.get(uid, [])


def hist_add(uid: int, role: str, content: str) -> None:
    lista = _historico.setdefault(uid, [])
    lista.append({"role": role, "content": content})
    limite = MAX_HISTORY * 2
    if len(lista) > limite:
        _historico[uid] = lista[-limite:]


def hist_clear(uid: int) -> None:
    _historico.pop(uid, None)
    _crud.pop(uid, None)


def crud_get(uid: int) -> dict | None:
    return _crud.get(uid)


def crud_clear(uid: int) -> None:
    _crud.pop(uid, None)


async def crud_iniciar(destino, operador: str, uid: int) -> None:
    """Inicia o fluxo guiado de 5 passos para registro de chamado manual."""
    _crud[uid] = {
        "passo": 0,
        "dados": {"operador": operador},
    }
    _, pergunta = _PASSOS_CRUD[0]
    texto = (
        "Novo registro de chamado (digite 'cancelar' a qualquer momento).\n\n"
        f"{pergunta}"
    )
    await destino.reply_text(texto)