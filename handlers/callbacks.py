import re
from telegram import Update
from telegram.ext import ContextTypes

from config import log
from database import (
    repo_historico_listar,
    repo_listar_erros,
    repo_listar_instalacoes,
    repo_listar_parametros,
    repo_registros_atualizar,
    repo_registros_criar,
    repo_registros_deletar,
    repo_registros_listar,
    sb_get,
)
from formatters import formatar_lista_instalacoes, formatar_registro
from states import crud_clear, crud_get, crud_iniciar
from utils import truncar


def limpar_md(texto: str) -> str:
    return re.sub(r"[*_`#]", "", texto or "").strip()


async def safe_edit(query, texto: str, reply_markup=None) -> None:
    try:
        await query.edit_message_text(truncar(texto), reply_markup=reply_markup)
    except Exception:
        await query.message.reply_text(truncar(texto), reply_markup=reply_markup)


async def handler_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    try:
        partes = (query.data or "").split("|")
        acao = partes[0]
        param = partes[1] if len(partes) > 1 else ""
        uid = query.from_user.id
        operador = query.from_user.full_name or str(uid)
        log.info(f"CALLBACK uid={uid} acao={acao} param={param}")
        await _roteador(query, acao, param, uid, operador)
    except Exception as e:
        log.exception(f"Erro no callback: {e}")
        await query.message.reply_text("Erro interno. Tente novamente.")


async def _roteador(query, acao: str, param: str, uid: int, operador: str) -> None:
    if acao == "LIST_ERROS":
        erros = await repo_listar_erros()
        txt = "\n".join(f"• {e['codigo']} — {e['nome']}" for e in erros[:30]) or "Nenhum erro cadastrado."
        await safe_edit(query, f"⚠️ ERROS CADASTRADOS:\n\n{txt}")

    elif acao == "LIST_PARAMS":
        params = await repo_listar_parametros()
        txt = "\n".join(f"• {p['codigo']} — {p['nome']}" for p in params[:30]) or "Nenhum parâmetro cadastrado."
        await safe_edit(query, f"⚙️ PARÂMETROS CADASTRADOS:\n\n{txt}")

    elif acao == "LOCAIS":
        itens = await repo_listar_instalacoes()
        await safe_edit(query, formatar_lista_instalacoes(itens))

    elif acao == "STATUS":
        tabelas = ["erros", "parametros", "manuais_pdf", "cco_localizacoes", "historico_manutencao", "registros_manuais"]
        linhas = ["🩺 STATUS DO SISTEMA — SIA\n"]
        for t in tabelas:
            rows = await sb_get(t, "select=id")
            linhas.append(f"• {t}: {len(rows)} registro(s)")
        await safe_edit(query, "\n".join(linhas))

    elif acao == "RELATORIO":
        hist = await repo_historico_listar(5)
        regs = await repo_registros_listar(5)
        linhas = ["📊 RELATÓRIO RECENTE — SIA\n", "Últimos atendimentos:"]
        linhas.extend(f"• [{h.get('tipo_consulta')}] {h.get('codigo_referencia') or h.get('pergunta', '')[:40]}" for h in hist)
        linhas.append("\nÚltimos chamados:")
        linhas.extend(formatar_registro(r, resumo=True) for r in regs)
        await safe_edit(query, "\n".join(linhas))

    elif acao == "CRUD_NEW":
        await crud_iniciar(query.message, operador, uid)

    elif acao == "CRUD_SAVE":
        estado = crud_get(uid)
        if not estado:
            await safe_edit(query, "Nenhum chamado em andamento.")
            return
        ok = await repo_registros_criar(estado["dados"])
        crud_clear(uid)
        await safe_edit(query, "✅ Chamado salvo com sucesso!" if ok else "❌ Erro ao salvar chamado.")

    elif acao == "CRUD_CANCEL":
        crud_clear(uid)
        await safe_edit(query, "Cadastro de chamado cancelado.")

    elif acao == "REG_ST":
        reg_id_str, novo_status = param.split(":", 1)
        ok = await repo_registros_atualizar(int(reg_id_str), {"status": novo_status})
        await safe_edit(query, f"✅ Chamado #{reg_id_str} atualizado para: {novo_status}" if ok else "❌ Erro ao atualizar.")

    elif acao == "REG_DEL":
        ok = await repo_registros_deletar(int(param))
        await safe_edit(query, f"🗑️ Chamado #{param} removido." if ok else "❌ Erro ao remover.")
        