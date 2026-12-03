# app/fallback.py - plano B: responde com regras simples quando o Gemini não está disponível

import re
import unicodedata

from app import tools
from app import database as db
from app.guardrails import e_confirmacao


def sem_acento(texto: str) -> str:
    # "hambúrguer" -> "hamburguer", pra comparar sem se preocupar com acento
    normal = unicodedata.normalize("NFD", texto)
    return "".join(c for c in normal if unicodedata.category(c) != "Mn")


def formatar_cardapio() -> str:
    linhas = ["Cardápio:"]
    for item in tools.listar_cardapio():
        linhas.append(f"{item['id']}. {item['nome']} - {db.formatar_preco(item['preco'])}")
    return "\n".join(linhas)


def formatar_carrinho(cliente: str) -> str:
    carrinho = tools.ver_carrinho(cliente)
    if not carrinho["itens"]:
        return "Carrinho vazio."
    linhas = ["Seu pedido:"]
    for item in carrinho["itens"]:
        subtotal = item["preco"] * item["qtd"]
        linhas.append(f"{item['qtd']}x {item['nome']} - {db.formatar_preco(subtotal)}")
    linhas.append(f"Total: {carrinho['total_formatado']}")
    return "\n".join(linhas)


def _adicionar_e_mostrar(cliente: str, nome: str, qtd: int) -> str:
    resultado = tools.adicionar_item(cliente, nome, qtd)
    if "erro" in resultado:
        return resultado["erro"]
    return f"{resultado['sucesso']}\n{formatar_carrinho(cliente)}"


def responder_sem_ia(mensagem: str, cliente: str = "Cliente") -> str:
    texto = sem_acento(mensagem.lower().strip()).replace("marguerita", "margherita")
    cardapio = tools.listar_cardapio()

    # Número do item (1 a 4)
    for item in cardapio:
        if texto == str(item["id"]):
            return _adicionar_e_mostrar(cliente, item["nome"], 1)

    if "cardapio" in texto or "menu" in texto:
        return formatar_cardapio()

    # Quero pagar / confirmar = pede o SIM, não confirma direto
    if any(p in texto for p in ("pagar", "confirmar", "fechar", "finalizar")):
        return "Pra confirmar, digite SIM. Sem SIM eu não fecho o pedido, é uma trava de segurança."

    if e_confirmacao(texto):
        resultado = tools.confirmar_pedido(cliente, True)
        if "erro" in resultado:
            return resultado["erro"]
        return f"{resultado['sucesso']}. Total: {resultado['total']}"

    # Quantidade no começo: "2 batata" ou "99 pizzas"
    qtd = 1
    texto_busca = texto
    achou = re.match(r"(\d+)\s*(.*)", texto)
    if achou and int(achou.group(1)) != 0:
        qtd = int(achou.group(1))
        texto_busca = achou.group(2)

    # Procura o prato por qualquer palavra do nome ("pizza", "batata", "margherita"...)
    for item in cardapio:
        palavras = sem_acento(item["nome"].lower()).split()
        if any(p in texto_busca for p in palavras):
            return _adicionar_e_mostrar(cliente, item["nome"], qtd)

    return "Desculpe, não entendi. Digite o número (1 a 4), o nome do prato ou SIM."
