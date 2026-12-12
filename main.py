from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters

from config import TELEGRAM_TOKEN, log
from handlers.callbacks import handler_callback
from handlers.commands import (
    cmd_ajuda,
    cmd_buscar,
    cmd_cancelar,
    cmd_erros,
    cmd_erros_comuns,
    cmd_limpar,
    cmd_locais,
    cmd_parametros,
    cmd_registro,
    cmd_relatorio,
    cmd_start,
    cmd_status,
)
from handlers.messages import handler_mensagem


def main() -> None:
    if not TELEGRAM_TOKEN:
        log.error("TELEGRAM_TOKEN não configurado no .env")
        return

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CallbackQueryHandler(handler_callback))

    comandos = [
        ("start", cmd_start),
        ("ajuda", cmd_ajuda),
        ("limpar", cmd_limpar),
        ("cancelar", cmd_cancelar),
        ("status", cmd_status),
        ("relatorio", cmd_relatorio),
        ("erros", cmd_erros),
        ("parametros", cmd_parametros),
        ("erros_comuns", cmd_erros_comuns),
        ("locais", cmd_locais),
        ("buscar", cmd_buscar),
        ("registro", cmd_registro),
    ]
    for nome, func in comandos:
        app.add_handler(CommandHandler(nome, func))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handler_mensagem))

    log.info("SIA iniciado em modo polling...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
    