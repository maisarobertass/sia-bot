from telegram import Update
from telegram.ext import ContextTypes

from database import (
    repo_erros_comuns,
    repo_historico_listar,
    repo_listar_erros,
    repo_listar_instalacoes,
    repo_listar_parametros,
    repo_buscar_localizacao,
    repo_registros_deletar,
    repo_registros_listar,
    repo_registros_por_id,
    sb_get,
)
from formatters import formatar_lista_instalacoes, formatar_localizacoes, formatar_registro
from keyboards import KB_FIXO, kb_acoes_chamado, kb_menu_principal
from states import crud_clear, crud_iniciar, hist_clear
from utils import truncar


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id
    nome = update.effective_user.first_name or "operador"
    texto = (
        f"Olá, {nome}! Eu sou o SIA (Sistema Inteligente de Apoio).\n\n"
        "Você pode digitar um código de erro (ex.: E01), um parâmetro (ex.: P101), "
        "o nome de uma instalação ou fazer uma pergunta técnica."
    )
    await update.message.reply_text(texto, reply_markup=KB_FIXO)
    await update.message.reply_text("Escolha uma opção rápida abaixo:", reply_markup=kb_menu_principal(uid))


async def cmd_ajuda(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    texto = (
        "📖 GUIA DE USO — SIA\n\n"
        "• Digite um código de erro (ex.: E01) para diagnóstico.\n"
        "• Digite um parâmetro (ex.: P101) para ficha técnica.\n"
        "• Pergunte 'Onde fica <local>?' para localização.\n"
        "• Faça perguntas livres sobre os manuais cadastrados.\n\n"
        "Comandos:\n"
        "/start — Menu principal\n"
        "/erros — Lista de erros\n"
        "/parametros — Lista de parâmetros\n"
        "/erros_comuns — Top 8 erros mais consultados\n"
        "/locais — Todas as instalações\n"
        "/buscar <nome> — Buscar instalação\n"
        "/registro [add|listar|ver N|remover N] — Chamados manuais\n"
        "/relatorio — Atendimentos recentes\n"
        "/status — Status das tabelas\n"
        "/limpar — Apagar histórico da conversa\n"
        "/cancelar — Cancelar fluxo ativo"
    )
    await update.message.reply_text(texto)


async def cmd_limpar(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    hist_clear(update.effective_user.id)
    await update.message.reply_text("Sessão reiniciada. Histórico de conversa apagado.")


async def cmd_cancelar(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    crud_clear(update.effective_user.id)
    await update.message.reply_text("Fluxo ativo cancelado.")


async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await update.message.reply_text("⏳ Verificando status do sistema...")
    tabelas = [
        "erros", "parametros", "manuais_pdf",
        "cco_localizacoes", "historico_manutencao", "registros_manuais",
    ]
    linhas = ["🩺 STATUS DO SISTEMA — SIA\n"]
    for t in tabelas:
        rows = await sb_get(t, "select=id")
        linhas.append(f"• {t}: {len(rows)} registro(s)")
    await msg.edit_text("\n".join(linhas))


async def cmd_erros(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await update.message.reply_text("⏳ Buscando lista de erros...")
    erros = await repo_listar_erros()
    if not erros:
        await msg.edit_text("Nenhum erro cadastrado.")
        return
    linhas = ["⚠️ ERROS CADASTRADOS (digite o código para diagnóstico):\n"]
    for e in erros[:30]:
        linhas.append(f"• {e['codigo']} — {e['nome']}")
    await msg.edit_text(truncar("\n".join(linhas)))


async def cmd_parametros(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await update.message.reply_text("⏳ Buscando parâmetros...")
    params = await repo_listar_parametros()
    if not params:
        await msg.edit_text("Nenhum parâmetro cadastrado.")
        return
    linhas = ["⚙️ PARÂMETROS CADASTRADOS (digite o código para detalhes):\n"]
    for p in params[:30]:
        linhas.append(f"• {p['codigo']} — {p['nome']}")
    await msg.edit_text(truncar("\n".join(linhas)))


async def cmd_erros_comuns(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await update.message.reply_text("⏳ Calculando ranking de erros...")
    top = await repo_erros_comuns()
    if not top:
        await msg.edit_text("Ainda não há histórico de consultas de erros.")
        return
    linhas = ["📊 ERROS MAIS CONSULTADOS\n"]
    for i, (cod, qtd) in enumerate(top, 1):
        linhas.append(f"{i}. {cod} — {qtd} consulta(s)")
    await msg.edit_text("\n".join(linhas))


async def cmd_locais(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await update.message.reply_text("⏳ Carregando instalações...")
    itens = await repo_listar_instalacoes()
    await msg.edit_text(truncar(formatar_lista_instalacoes(itens)))


async def cmd_buscar(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    termo = " ".join(ctx.args or []).strip()
    if not termo:
        await update.message.reply_text("Use: /buscar <nome da instalação>")
        return
    itens = await repo_buscar_localizacao(termo)
    await update.message.reply_text(truncar(formatar_localizacoes(itens)))


async def cmd_relatorio(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await update.message.reply_text("⏳ Gerando relatório...")
    hist = await repo_historico_listar(5)
    regs = await repo_registros_listar(5)
    linhas = ["📊 RELATÓRIO RECENTE — SIA\n", "Últimos atendimentos:"]
    if hist:
        for h in hist:
            linhas.append(f"• [{h.get('tipo_consulta')}] {h.get('codigo_referencia') or h.get('pergunta', '')[:40]}")
    else:
        linhas.append("• Nenhum atendimento registrado.")
    linhas.append("\nÚltimos chamados:")
    if regs:
        for r in regs:
            linhas.append(formatar_registro(r, resumo=True))
    else:
        linhas.append("• Nenhum chamado registrado.")
    await msg.edit_text(truncar("\n".join(linhas)))


async def cmd_registro(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id
    operador = update.effective_user.full_name or str(uid)
    args = ctx.args or []
    sub = args[0].lower() if args else "listar"

    if sub == "add":
        await crud_iniciar(update.message, operador, uid)
        return

    if sub == "listar":
        regs = await repo_registros_listar(10)
        if not regs:
            await update.message.reply_text("Nenhum chamado manual cadastrado.")
            return
        linhas = ["📋 CHAMADOS MANUAIS (use /registro ver <id>):\n"]
        linhas.extend(formatar_registro(r, resumo=True) for r in regs)
        await update.message.reply_text(truncar("\n".join(linhas)))
        return

    if sub in ("ver", "remover") and len(args) >= 2 and args[1].isdigit():
        reg_id = int(args[1])
        if sub == "ver":
            reg = await repo_registros_por_id(reg_id)
            if not reg:
                await update.message.reply_text(f"Chamado #{reg_id} não encontrado.")
                return
            await update.message.reply_text(
                formatar_registro(reg),
                reply_markup=kb_acoes_chamado(reg_id, uid),
            )
        else:
            ok = await repo_registros_deletar(reg_id)
            await update.message.reply_text(f"Chamado #{reg_id} removido." if ok else "Erro ao remover chamado.")
        return

    await update.message.reply_text("Uso: /registro [add | listar | ver <id> | remover <id>]")
    