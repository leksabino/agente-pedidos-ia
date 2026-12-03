# app/guardrails.py - travas de segurança (rodam no nosso código, não no modelo)

from app import database as db

QTD_MINIMA = 1
QTD_MAXIMA = 10


def item_existe(nome: str) -> bool:
    return db.buscar_item(nome) is not None


def quantidade_valida(qtd) -> bool:
    return isinstance(qtd, int) and QTD_MINIMA <= qtd <= QTD_MAXIMA


def e_confirmacao(texto: str) -> bool:
    # Só vale se o cliente escreveu exatamente SIM
    return texto.strip().lower() == "sim"


def checar_item_e_quantidade(nome: str, qtd):
    if not item_existe(nome):
        return False, f"Desculpe, '{nome}' não está no cardápio."
    if not quantidade_valida(qtd):
        return False, f"Quantidade precisa ser entre {QTD_MINIMA} e {QTD_MAXIMA}."
    return True, "OK"
