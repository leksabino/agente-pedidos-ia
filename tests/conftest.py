# tests/conftest.py - prepara um banco temporário limpo para cada teste

import pytest

from app import agent, database


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", str(tmp_path / "teste.db"))
    database.criar_tabelas()
    agent.historico.clear()
