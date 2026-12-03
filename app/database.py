# app/database.py - banco SQLite do agente (cardápio, pedidos e itens)

import os
import sqlite3
from contextlib import contextmanager

# Arquivo do banco. Os testes trocam esse valor por um arquivo temporário.
DB = os.getenv("PEDIDOS_DB", "pedidos.db")

CARDAPIO_INICIAL = [
    (1, "Pizza Margherita", 45.90),
    (2, "Hambúrguer Artesanal", 32.50),
    (3, "Refrigerante", 7.00),
    (4, "Batata Frita", 18.00),
]


@contextmanager
def conexao():
    # Abre o banco, salva (commit) no final e sempre fecha
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row  # permite ler a coluna pelo nome
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def criar_tabelas():
    with conexao() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cardapio (
                id INTEGER PRIMARY KEY,
                nome TEXT NOT NULL UNIQUE,
                preco REAL NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pedidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'aberto',
                total REAL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS itens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pedido_id INTEGER NOT NULL REFERENCES pedidos(id),
                nome TEXT NOT NULL,
                preco REAL NOT NULL,
                qtd INTEGER NOT NULL
            )
        """)
        # Põe o cardápio inicial só se o item ainda não existir
        conn.executemany(
            "INSERT OR IGNORE INTO cardapio (id, nome, preco) VALUES (?, ?, ?)",
            CARDAPIO_INICIAL,
        )


def formatar_preco(preco: float) -> str:
    # :.2f = sempre 2 casas depois da vírgula
    return f"R$ {preco:.2f}"


def listar_cardapio():
    with conexao() as conn:
        linhas = conn.execute("SELECT id, nome, preco FROM cardapio ORDER BY id").fetchall()
    return [dict(linha) for linha in linhas]


def buscar_item(nome: str):
    # Compara em minúsculas no Python (o LOWER do SQLite não trata acentos)
    for item in listar_cardapio():
        if item["nome"].lower() == nome.strip().lower():
            return item
    return None


def pedido_aberto(cliente: str, criar: bool = False):
    # Cada cliente tem no máximo um pedido "aberto" (o carrinho dele)
    with conexao() as conn:
        linha = conn.execute(
            "SELECT id FROM pedidos WHERE cliente = ? AND status = 'aberto'", (cliente,)
        ).fetchone()
        if linha:
            return linha["id"]
        if not criar:
            return None
        cursor = conn.execute("INSERT INTO pedidos (cliente) VALUES (?)", (cliente,))
        return cursor.lastrowid


def adicionar_item_ao_pedido(pedido_id: int, nome: str, preco: float, qtd: int):
    with conexao() as conn:
        conn.execute(
            "INSERT INTO itens (pedido_id, nome, preco, qtd) VALUES (?, ?, ?, ?)",
            (pedido_id, nome, preco, qtd),
        )


def itens_do_pedido(pedido_id: int):
    # GROUP BY soma a quantidade quando o mesmo prato foi pedido mais de uma vez
    with conexao() as conn:
        linhas = conn.execute(
            """
            SELECT nome, preco, SUM(qtd) AS qtd
            FROM itens
            WHERE pedido_id = ?
            GROUP BY nome, preco
            ORDER BY MIN(id)
            """,
            (pedido_id,),
        ).fetchall()
    return [dict(linha) for linha in linhas]


def fechar_pedido(pedido_id: int, total: float):
    with conexao() as conn:
        conn.execute(
            "UPDATE pedidos SET status = 'confirmado', total = ? WHERE id = ?",
            (total, pedido_id),
        )
