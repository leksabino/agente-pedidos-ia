# tests/test_tools.py - garante que guardrails e ferramentas não quebram

from app.guardrails import checar_item_e_quantidade, e_confirmacao
from app.tools import adicionar_item, ver_carrinho, confirmar_pedido


def test_guardrail_bloqueia_item_fora_do_cardapio():
    pode, _ = checar_item_e_quantidade("Sushi", 1)
    assert pode is False


def test_guardrail_bloqueia_quantidade_alta_e_zero():
    assert checar_item_e_quantidade("Pizza Margherita", 99)[0] is False
    assert checar_item_e_quantidade("Pizza Margherita", 0)[0] is False


def test_guardrail_aceita_item_e_quantidade_validos():
    assert checar_item_e_quantidade("pizza margherita", 2)[0] is True


def test_e_confirmacao_so_aceita_sim():
    assert e_confirmacao(" SIM ") is True
    assert e_confirmacao("quero confirmar") is False


def test_adicionar_item_calcula_total():
    adicionar_item("Ana", "Pizza Margherita", 2)
    assert ver_carrinho("Ana")["total_formatado"] == "R$ 91.80"


def test_mesmo_prato_duas_vezes_soma_a_quantidade():
    adicionar_item("Ana", "Refrigerante", 1)
    adicionar_item("Ana", "Refrigerante", 2)
    itens = ver_carrinho("Ana")["itens"]
    assert len(itens) == 1
    assert itens[0]["qtd"] == 3


def test_carrinhos_de_clientes_diferentes_sao_separados():
    adicionar_item("Ana", "Refrigerante", 1)
    assert ver_carrinho("Bruno")["itens"] == []


def test_confirmar_sem_sim_nao_fecha_o_pedido():
    adicionar_item("Ana", "Refrigerante", 1)
    resultado = confirmar_pedido("Ana", False)
    assert "erro" in resultado
    assert len(ver_carrinho("Ana")["itens"]) == 1


def test_confirmar_com_carrinho_vazio_da_erro():
    assert confirmar_pedido("Ana", True) == {"erro": "Carrinho vazio."}


def test_confirmar_com_sim_fecha_e_limpa_o_carrinho():
    adicionar_item("Ana", "Batata Frita", 1)
    resultado = confirmar_pedido("Ana", True)
    assert resultado["total"] == "R$ 18.00"
    assert ver_carrinho("Ana")["itens"] == []
