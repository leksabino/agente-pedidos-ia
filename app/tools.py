# app/tools.py - ferramentas que o agente pode chamar

from app import database as db
from app.guardrails import checar_item_e_quantidade


def listar_cardapio():
    return db.listar_cardapio()


def adicionar_item(cliente: str, nome: str, quantidade: int):
    pode, msg = checar_item_e_quantidade(nome, quantidade)
    if not pode:
        return {"erro": msg}
    item = db.buscar_item(nome)  # o guardrail já garantiu que existe
    pedido_id = db.pedido_aberto(cliente, criar=True)
    db.adicionar_item_ao_pedido(pedido_id, item["nome"], item["preco"], quantidade)
    return {"sucesso": f"{quantidade}x {item['nome']} adicionado"}


def ver_carrinho(cliente: str):
    pedido_id = db.pedido_aberto(cliente)
    itens = db.itens_do_pedido(pedido_id) if pedido_id else []
    total = sum(item["preco"] * item["qtd"] for item in itens)
    return {
        "itens": itens,
        "total": round(total, 2),
        "total_formatado": db.formatar_preco(total),
    }


def confirmar_pedido(cliente: str, confirmacao_explicita: bool):
    # Trava 1: sem SIM, não confirma
    if not confirmacao_explicita:
        return {"erro": "Preciso da sua confirmação explícita. Digite SIM para confirmar."}
    # Trava 2: carrinho vazio não confirma
    carrinho = ver_carrinho(cliente)
    if not carrinho["itens"]:
        return {"erro": "Carrinho vazio."}
    db.fechar_pedido(db.pedido_aberto(cliente), carrinho["total"])
    return {
        "sucesso": f"Pedido confirmado para {cliente}",
        "total": carrinho["total_formatado"],
    }
