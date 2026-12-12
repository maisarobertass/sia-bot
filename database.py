from collections import Counter
from urllib.parse import quote
import httpx

from config import SUPABASE_KEY, SUPABASE_URL, log
from utils import norm


def _headers() -> dict:
    key = SUPABASE_KEY or ""
    headers = {
        "apikey": key,
        "Content-Type": "application/json",
    }

    if key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {key}"
    return headers

async def sb_get(tabela: str, filtro: str = "") -> list[dict]:
    url = f"{SUPABASE_URL}/rest/v1/{tabela}?{filtro}" if filtro else f"{SUPABASE_URL}/rest/v1/{tabela}"
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(url, headers=_headers())
            if r.status_code != 200:
                log.error(f"SB GET {tabela} HTTP {r.status_code}: {r.text}")
                return []
            return r.json()
    except Exception as e:
        log.error(f"SB GET {tabela} erro: {e}")
        return []


async def sb_post(tabela: str, dados: dict) -> bool:
    url = f"{SUPABASE_URL}/rest/v1/{tabela}"
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(url, headers=_headers(), json=dados)
            if r.status_code not in (200, 201):
                log.error(f"SB POST {tabela} HTTP {r.status_code}: {r.text}")
                return False
            return True
    except Exception as e:
        log.error(f"SB POST {tabela} erro: {e}")
        return False


async def sb_patch(tabela: str, filtro: str, dados: dict) -> bool:
    url = f"{SUPABASE_URL}/rest/v1/{tabela}?{filtro}"
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.patch(url, headers=_headers(), json=dados)
            if r.status_code not in (200, 204):
                log.error(f"SB PATCH {tabela} HTTP {r.status_code}: {r.text}")
                return False
            return True
    except Exception as e:
        log.error(f"SB PATCH {tabela} erro: {e}")
        return False


async def sb_delete(tabela: str, filtro: str) -> bool:
    url = f"{SUPABASE_URL}/rest/v1/{tabela}?{filtro}"
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.delete(url, headers=_headers())
            if r.status_code not in (200, 204):
                log.error(f"SB DELETE {tabela} HTTP {r.status_code}: {r.text}")
                return False
            return True
    except Exception as e:
        log.error(f"SB DELETE {tabela} erro: {e}")
        return False


def _variacoes_codigo(codigo: str, prefixo: str, larguras: tuple[int, ...]) -> tuple[list[str], int | None]:
    """Gera variações com/sem zeros à esquerda (ex.: E1 -> E1, E01, E001)."""
    cod = codigo.upper().strip().replace("-", "")
    if not cod.startswith(prefixo) or not cod[len(prefixo):].isdigit():
        return ([cod] if cod else [], None)
    num = int(cod[len(prefixo):])
    candidatos = [cod]
    for largura in larguras:
        fmt = f"{prefixo}{num}" if largura == 0 else f"{prefixo}{num:0{largura}d}"
        if fmt not in candidatos:
            candidatos.append(fmt)
    return (candidatos, num)


def _escolher_melhor_match(rows: list[dict], candidatos: list[str]) -> dict | None:
    if not rows:
        return None
    por_codigo = {(r.get("codigo") or "").upper(): r for r in rows}
    for cand in candidatos:
        if cand in por_codigo:
            return por_codigo[cand]
    return rows[0]


async def repo_buscar_erro(codigo: str) -> dict | None:
    candidatos, num = _variacoes_codigo(codigo, "E", (0, 2, 3))
    if not candidatos:
        return None
    if num is not None:
        lista = ",".join(candidatos)
        res = await sb_get("erros", f"codigo=in.({lista})")
        return _escolher_melhor_match(res, candidatos)
    res = await sb_get("erros", f"codigo=eq.{quote(candidatos[0])}&limit=1")
    return res[0] if res else None


async def repo_listar_erros() -> list[dict]:
    return await sb_get("erros", "order=codigo.asc")


async def repo_buscar_parametro(codigo: str) -> dict | None:
    candidatos, num = _variacoes_codigo(codigo, "P", (0, 3, 4))
    if not candidatos:
        return None
    if num is not None:
        lista = ",".join(candidatos)
        res = await sb_get("parametros", f"codigo=in.({lista})")
        encontrado = _escolher_melhor_match(res, candidatos)
        if encontrado:
            return encontrado
        res_num = await sb_get("parametros", f"numero=eq.{num}&limit=1")
        return res_num[0] if res_num else None
    res = await sb_get("parametros", f"codigo=eq.{quote(candidatos[0])}&limit=1")
    return res[0] if res else None


async def repo_listar_parametros() -> list[dict]:
    return await sb_get("parametros", "order=numero.asc")


async def repo_buscar_manuais(termos: list[str], limite: int = 4) -> list[dict]:
    if not termos:
        return []
    if len(termos) >= 2:
        t1, t2 = quote(termos[0]), quote(termos[1])
        res = await sb_get("manuais_pdf", f"content=ilike.*{t1}*&content=ilike.*{t2}*&limit={limite}")
        if res:
            return res
    for t in termos:
        res = await sb_get("manuais_pdf", f"content=ilike.*{quote(t)}*&limit={limite}")
        if res:
            return res
    return []


async def repo_buscar_localizacao(texto: str) -> list[dict]:
    termo = texto.strip()
    if not termo:
        return []
    q = quote(termo)
    for campo in ("descricao", "sistema", "localidade", "endereco"):
        res = await sb_get("cco_localizacoes", f"{campo}=ilike.*{q}*&order=item.asc&limit=10")
        if res:
            return res
    for palavra in norm(termo).split():
        if len(palavra) >= 3:
            res = await sb_get("cco_localizacoes", f"descricao=ilike.*{quote(palavra)}*&order=item.asc&limit=10")
            if res:
                return res
    return []


async def repo_listar_instalacoes() -> list[dict]:
    return await sb_get("cco_localizacoes", "order=item.asc")


async def repo_registros_listar(limite: int = 10) -> list[dict]:
    return await sb_get("registros_manuais", f"order=criado_em.desc&limit={limite}")


async def repo_registros_por_id(reg_id: int) -> dict | None:
    res = await sb_get("registros_manuais", f"id=eq.{reg_id}&limit=1")
    return res[0] if res else None


async def repo_registros_criar(dados: dict) -> bool:
    return await sb_post("registros_manuais", dados)


async def repo_registros_atualizar(reg_id: int, dados: dict) -> bool:
    return await sb_patch("registros_manuais", f"id=eq.{reg_id}", dados)


async def repo_registros_deletar(reg_id: int) -> bool:
    return await sb_delete("registros_manuais", f"id=eq.{reg_id}")


async def repo_historico_listar(limite: int = 10) -> list[dict]:
    return await sb_get("historico_manutencao", f"order=data_hora.desc&limit={limite}")


async def repo_erros_comuns(limite_busca: int = 200) -> list[tuple[str, int]]:
    rows = await sb_get(
        "historico_manutencao",
        f"tipo_consulta=eq.ERRO&order=data_hora.desc&limit={limite_busca}&select=codigo_referencia",
    )
    contagem = Counter(r["codigo_referencia"] for r in rows if r.get("codigo_referencia"))
    return contagem.most_common(8)


async def repo_registrar_atendimento(
    uid: int,
    operador: str,
    tipo: str,
    ref: str,
    pergunta: str,
    resposta: str,
) -> bool:
    return await sb_post(
        "historico_manutencao",
        {
            "telegram_user_id": str(uid),
            "operador": operador,
            "tipo_consulta": tipo,
            "codigo_referencia": ref,
            "pergunta": pergunta,
            "resposta": resposta[:2000],
        },
    )
