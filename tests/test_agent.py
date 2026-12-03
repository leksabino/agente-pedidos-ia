# tests/test_agent.py - testa o Tool Calling com um "Gemini falso" (sem internet e sem chave)

from types import SimpleNamespace

from app import agent
from app.tools import ver_carrinho


def pedido_de_ferramenta(nome, argumentos=None):
    # Simula o Gemini respondendo "quero chamar esta ferramenta"
    chamada = SimpleNamespace(name=nome, args=argumentos or {})
    return SimpleNamespace(
        function_calls=[chamada],
        text=None,
        candidates=[SimpleNamespace(content="conteudo-do-modelo")],
    )


def resposta_final(texto):
    return SimpleNamespace(function_calls=None, text=texto, candidates=[])


def usar_gemini_falso(monkeypatch, respostas):
    fila = list(respostas)
    monkeypatch.setattr(agent, "_obter_cliente", lambda: object())
    monkeypatch.setattr(agent, "chamar_modelo", lambda conteudos: fila.pop(0))


def test_gemini_chama_ferramenta_e_depois_responde(monkeypatch):
    usar_gemini_falso(monkeypatch, [
        pedido_de_ferramenta("adicionar_item", {"nome": "Pizza Margherita", "quantidade": 2}),
        resposta_final("Adicionei 2 pizzas!"),
    ])
    resultado = agent.processar_mensagem("quero 2 pizzas", "Ana")
    assert resultado == {"resposta": "Adicionei 2 pizzas!", "modo": "gemini"}
    assert ver_carrinho("Ana")["itens"][0]["qtd"] == 2


def test_modelo_nao_consegue_confirmar_sem_o_cliente_dizer_sim(monkeypatch):
    agent.executar_ferramenta("adicionar_item", {"nome": "Refrigerante", "quantidade": 1}, "Ana", "")
    usar_gemini_falso(monkeypatch, [
        pedido_de_ferramenta("confirmar_pedido"),
        resposta_final("Preciso que você digite SIM."),
    ])
    agent.processar_mensagem("pode fechar", "Ana")
    # O modelo pediu pra confirmar, mas o cliente não escreveu SIM: pedido continua aberto
    assert len(ver_carrinho("Ana")["itens"]) == 1


def test_modelo_confirma_quando_o_cliente_escreve_sim(monkeypatch):
    agent.executar_ferramenta("adicionar_item", {"nome": "Refrigerante", "quantidade": 1}, "Ana", "")
    usar_gemini_falso(monkeypatch, [
        pedido_de_ferramenta("confirmar_pedido"),
        resposta_final("Pedido confirmado!"),
    ])
    agent.processar_mensagem("SIM", "Ana")
    assert ver_carrinho("Ana")["itens"] == []


def test_guardrail_vale_mesmo_quando_o_modelo_pede_quantidade_absurda(monkeypatch):
    usar_gemini_falso(monkeypatch, [
        pedido_de_ferramenta("adicionar_item", {"nome": "Pizza Margherita", "quantidade": 99}),
        resposta_final("Só posso adicionar de 1 a 10."),
    ])
    agent.processar_mensagem("99 pizzas", "Ana")
    assert ver_carrinho("Ana")["itens"] == []


def test_ferramenta_desconhecida_devolve_erro():
    resultado = agent.executar_ferramenta("apagar_tudo", {}, "Ana", "oi")
    assert "erro" in resultado


def test_se_o_gemini_falhar_usa_o_fallback(monkeypatch):
    def quebrado(conteudos):
        raise ConnectionError("sem internet")

    monkeypatch.setattr(agent, "_obter_cliente", lambda: object())
    monkeypatch.setattr(agent, "chamar_modelo", quebrado)
    resultado = agent.processar_mensagem("cardapio", "Ana")
    assert resultado["modo"] == "fallback"
    assert "Pizza Margherita" in resultado["resposta"]


def test_sem_chave_usa_o_fallback(monkeypatch):
    monkeypatch.setattr(agent, "_obter_cliente", lambda: None)
    assert agent.processar_mensagem("cardapio", "Ana")["modo"] == "fallback"
