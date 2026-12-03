# tests/test_api.py - testa a API pelo FastAPI TestClient

from fastapi.testclient import TestClient

from app import agent
from app.main import app


def test_home():
    with TestClient(app) as client:
        assert client.get("/").json() == {"status": "Agente online"}


def test_chat_sem_gemini_usa_fallback(monkeypatch):
    monkeypatch.setattr(agent, "_obter_cliente", lambda: None)
    with TestClient(app) as client:
        resposta = client.post("/chat", json={"mensagem": "cardapio", "cliente": "Ana"})
    assert resposta.status_code == 200
    assert resposta.json()["modo"] == "fallback"


def test_chat_rejeita_mensagem_vazia_ou_gigante():
    with TestClient(app) as client:
        assert client.post("/chat", json={"mensagem": ""}).status_code == 422
        assert client.post("/chat", json={"mensagem": "a" * 501}).status_code == 422
