from collections import defaultdict

_ICONES_STATUS = {
    "aberto": "🔴",
    "em andamento": "🟡",
    "resolvido": "🟢",
    "fechado": "⚫",
}


def formatar_localizacoes(itens: list[dict]) -> str:
    if not itens:
        return "Nenhuma instalação encontrada."
    blocos = []
    for loc in itens:
        linhas = [f"📍 {loc.get('descricao', 'Sem nome')}"]
        if loc.get("sistema"):
            linhas.append(f"Sistema: {loc['sistema']}")
        if loc.get("localidade"):
            linhas.append(f"Localidade: {loc['localidade']}")
        if loc.get("endereco"):
            linhas.append(f"Endereço: {loc['endereco']}")
        if loc.get("latitude") and loc.get("longitude"):
            linhas.append(f"Coordenadas: {loc['latitude']}, {loc['longitude']}")
        if loc.get("google_maps"):
            linhas.append(f"Mapa: {loc['google_maps']}")
        blocos.append("\n".join(linhas))
    return "\n\n".join(blocos)


def formatar_lista_instalacoes(itens: list[dict]) -> str:
    if not itens:
        return "Nenhuma instalação cadastrada."
    grupos = defaultdict(list)
    for loc in itens:
        tipo = loc.get("sistema") or "Outros"
        grupos[tipo].append(loc.get("descricao", "Sem nome"))
    blocos = ["📋 INSTALAÇÕES CADASTRADAS"]
    for tipo, nomes in grupos.items():
        blocos.append(f"\n🔹 {tipo} ({len(nomes)})")
        for nome in nomes:
            blocos.append(f"  • {nome}")
    return "\n".join(blocos)


def formatar_registro(reg: dict, resumo: bool = False) -> str:
    icone = _ICONES_STATUS.get(reg.get("status", "aberto"), "⚪")
    if resumo:
        return f"{icone} #{reg['id']} — {reg.get('titulo', 'Sem título')} ({reg.get('status', 'aberto')})"
    return (
        f"{icone} CHAMADO #{reg['id']}\n"
        f"Status: {reg.get('status', 'aberto')}\n"
        f"Título: {reg.get('titulo', '-')}\n"
        f"Local: {reg.get('local', '-')}\n"
        f"Equipamento: {reg.get('equipamento', '-')}\n"
        f"Data/Hora: {reg.get('data_ocorrencia', '-')}\n"
        f"Operador: {reg.get('operador', '-')}\n"
        f"Descrição: {reg.get('descricao', '-')}"
    )


def resumo_crud(dados: dict) -> str:
    return (
        "📝 CONFIRME OS DADOS DO CHAMADO\n\n"
        f"Título: {dados.get('titulo', '-')}\n"
        f"Local: {dados.get('local', '-')}\n"
        f"Equipamento: {dados.get('equipamento', '-')}\n"
        f"Data/Hora: {dados.get('data_ocorrencia', '-')}\n"
        f"Descrição: {dados.get('descricao', '-')}"
    )
