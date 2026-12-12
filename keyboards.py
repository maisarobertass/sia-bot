from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

KB_FIXO = ReplyKeyboardMarkup(
    [
        ["⚠️ Erros", "⚙️ Parâmetros"],
        ["📍 Locais", "📝 Novo Chamado"],
        ["📋 Chamados", "📊 Relatório"],
        ["🩺 Status", "❓ Ajuda"],
    ],
    resize_keyboard=True,
)

ATALHOS = {
    "⚠️ Erros": "erros",
    "⚙️ Parâmetros": "parametros",
    "📍 Locais": "locais",
    "📝 Novo Chamado": "novo_chamado",
    "📋 Chamados": "listar_chamados",
    "📊 Relatório": "relatorio",
    "🩺 Status": "status",
    "❓ Ajuda": "ajuda",
}


def kb_menu_principal(uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("⚠️ Listar Erros", callback_data=f"LIST_ERROS|0|{uid}"),
            InlineKeyboardButton("⚙️ Parâmetros", callback_data=f"LIST_PARAMS|0|{uid}"),
        ],
        [
            InlineKeyboardButton("📍 Instalações", callback_data=f"LOCAIS|0|{uid}"),
            InlineKeyboardButton("📝 Novo Chamado", callback_data=f"CRUD_NEW|0|{uid}"),
        ],
        [
            InlineKeyboardButton("📊 Relatório", callback_data=f"RELATORIO|0|{uid}"),
            InlineKeyboardButton("🩺 Status", callback_data=f"STATUS|0|{uid}"),
        ],
    ])


def kb_confirmar_crud(uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Confirmar e salvar", callback_data=f"CRUD_SAVE|0|{uid}"),
            InlineKeyboardButton("❌ Cancelar", callback_data=f"CRUD_CANCEL|0|{uid}"),
        ]
    ])


def kb_acoes_chamado(reg_id: int, uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🟡 Em andamento", callback_data=f"REG_ST|{reg_id}:em andamento|{uid}"),
            InlineKeyboardButton("🟢 Resolvido", callback_data=f"REG_ST|{reg_id}:resolvido|{uid}"),
        ],
        [
            InlineKeyboardButton("⚫ Fechar", callback_data=f"REG_ST|{reg_id}:fechado|{uid}"),
            InlineKeyboardButton("🗑️ Remover", callback_data=f"REG_DEL|{reg_id}|{uid}"),
        ],
    ])
