# tests/test_fallback.py - o plano B (sem Gemini) entende os comandos básicos

from app.fallback import responder_sem_ia
from app.tools import ver_carrinho


def test_cardapio():
    assert "Pizza Margherita" in responder_sem_ia("cardapio")


def test_numero_do_item_adiciona_um():
    resposta = responder_sem_ia("4", "Ana")
    assert "Batata Frita" in resposta


def test_quantidade_e_nome():
    responder_sem_ia("2 batata", "Ana")
    assert ver_carrinho("Ana")["itens"][0]["qtd"] == 2


def test_apelido_sem_acento_e_erro_de_digitacao():
    responder_sem_ia("hamburguer", "Ana")
    responder_sem_ia("marguerita", "Ana")
    nomes = [i["nome"] for i in ver_carrinho("Ana")["itens"]]
    assert "Hambúrguer Artesanal" in nomes
    assert "Pizza Margherita" in nomes


def test_quantidade_absurda_e_bloqueada():
    resposta = responder_sem_ia("99 pizzas", "Ana")
    assert "entre 1 e 10" in resposta
    assert ver_carrinho("Ana")["itens"] == []


def test_pagar_pede_sim_e_nao_confirma():
    responder_sem_ia("1", "Ana")
    assert "SIM" in responder_sem_ia("quero pagar", "Ana")
    assert len(ver_carrinho("Ana")["itens"]) == 1


def test_sim_confirma():
    responder_sem_ia("3", "Ana")
    assert "Pedido confirmado" in responder_sem_ia("sim", "Ana")
