import asyncio
from telegram import Update
from telegram.ext import ContextTypes

from ai_engine import chamar_ia
from classifiers import classificar
from config import log
from database import (
    repo_buscar_erro,
    repo_buscar_localizacao,
    repo_buscar_manuais,
    repo_buscar_parametro,
    repo_registrar_atendimento,
)
from formatters import formatar_fallback_tecnico, formatar_localizacoes, resumo_crud
from handlers.callbacks import limpar_md
from handlers.commands import (
    cmd_ajuda,
    cmd_erros,
    cmd_locais,
    cmd_parametros,
    cmd_registro,
    cmd_relatorio,
    cmd_status,
)
from keyboards import ATALHOS, kb_confirmar_crud
from states import _PASSOS_CRUD, crud_clear, crud_get, crud_iniciar, hist_add
from utils import extrair_termos, truncar


async def handler_mensagem(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    texto = (update.message.text or "").strip()
    if not texto:
        return
    uid = update.effective_user.id
    operador = update.effective_user.full_name or str(uid)

    if texto in ATALHOS:
        await _processar_atalho(update, ctx, ATALHOS[texto], uid, operador)
        return

    if crud_get(uid) is not None:
        await crud_processar(update, texto, uid)
        return

    await pipeline_processar_mensagem(update, texto, uid, operador)


async def _processar_atalho(update: Update, ctx: ContextTypes.DEFAULT_TYPE, acao: str, uid: int, operador: str) -> None:
    mapa = {
        "erros": cmd_erros,
        "parametros": cmd_parametros,
        "locais": cmd_locais,
        "listar_chamados": cmd_registro,
        "relatorio": cmd_relatorio,
        "status": cmd_status,
        "ajuda": cmd_ajuda,
    }
    if acao == "novo_chamado":
        await crud_iniciar(update.message, operador, uid)
    elif acao in mapa:
        await mapa[acao](update, ctx)


async def crud_processar(update: Update, texto: str, uid: int) -> None:
    if texto.lower() == "cancelar":
        crud_clear(uid)
        await update.message.reply_text("Cadastro de chamado cancelado.")
        return

    estado = crud_get(uid)
    passo = estado["passo"]
    campo, _ = _PASSOS_CRUD[passo]
    estado["dados"][campo] = texto
    estado["passo"] += 1

    if estado["passo"] < len(_PASSOS_CRUD):
        _, proxima_pergunta = _PASSOS_CRUD[estado["passo"]]
        await update.message.reply_text(proxima_pergunta)
    else:
        await update.message.reply_text(
            resumo_crud(estado["dados"]),
            reply_markup=kb_confirmar_crud(uid),
        )


async def pipeline_processar_mensagem(update: Update, texto: str, uid: int, operador: str) -> None:
    tipo, ref = classificar(texto)
    log.info(f"MSG uid={uid} tipo={tipo} ref={ref}")

    if tipo == "RELATORIO":
        await cmd_relatorio(update, None)
        return

    if tipo in ("LOCAL", "LOCAL_TENTATIVA"):
        locs = await repo_buscar_localizacao(ref)
        if locs:
            resp = formatar_localizacoes(locs)
            await update.message.reply_text(truncar(resp))
            asyncio.create_task(repo_registrar_atendimento(uid, operador, "LOCAL", ref, texto, resp))
            return
        if tipo == "LOCAL":
            await update.message.reply_text("Não encontrei nenhuma instalação com esse nome.")
            return
        tipo = "PERGUNTA"

    contexto_partes = []
    cabecalho = "📘 RESPOSTA TÉCNICA — SIA"
    erro = None
    param = None
    manuais = []

    if tipo == "ERRO":
        ref_orig = ref
        erro = await repo_buscar_erro(ref)
        if erro:
            ref = erro["codigo"]
            contexto_partes.append(f"ERRO {erro['codigo']}: {erro['nome']} | Severidade: {erro.get('severidade')} | Causa: {erro.get('causa')}")
        cabecalho = f"⚠️ DIAGNÓSTICO DE FALHA — {ref}"
        manuais = await repo_buscar_manuais([ref])
        if not manuais and ref_orig != ref:
            manuais = await repo_buscar_manuais([ref_orig])
        contexto_partes.extend(m["content"] for m in manuais)

    elif tipo == "PARAM":
        ref_orig = ref
        param = await repo_buscar_parametro(ref)
        if param:
            ref = param["codigo"]
            contexto_partes.append(
                f"PARÂMETRO {param['codigo']}: {param['nome']} | Categoria: {param.get('categoria')} | "
                f"Ajuste de fábrica: {param.get('ajuste_fabrica')} {param.get('unidade') or ''} | "
                f"Somente leitura: {param.get('somente_leitura')}"
            )
        cabecalho = f"⚙️ FICHA TÉCNICA — {ref}"
        manuais = await repo_buscar_manuais([ref])
        if not manuais and ref_orig != ref:
            manuais = await repo_buscar_manuais([ref_orig])
        contexto_partes.extend(m["content"] for m in manuais)

    else:
        termos = extrair_termos(texto)
        manuais = await repo_buscar_manuais(termos)
        contexto_partes.extend(m["content"] for m in manuais)

    if not contexto_partes:
        resp = "Não encontrei essa informação nos meus registros."
        await update.message.reply_text(resp)
        return

    msg = await update.message.reply_text("⏳ Consultando base técnica...")
    resposta_ia = await chamar_ia(uid, texto, tipo, "\n\n".join(contexto_partes))
    if resposta_ia:
        resposta_limpa = limpar_md(resposta_ia)
    else:
        resposta_limpa = (
            formatar_fallback_tecnico(erro=erro, param=param, manuais=manuais)
            or "SIA temporariamente indisponível. Tente novamente em instantes."
        )
    final = truncar(f"{cabecalho}\n\n{resposta_limpa}")

    hist_add(uid, "user", texto)
    hist_add(uid, "assistant", resposta_limpa)

    await msg.edit_text(final)
    asyncio.create_task(repo_registrar_atendimento(uid, operador, tipo, ref, texto, resposta_limpa))
    