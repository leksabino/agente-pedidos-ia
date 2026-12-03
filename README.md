# Agente de Pedidos IA

Agente de atendimento para pedidos de uma lanchonete. O Gemini entende a mensagem e decide qual ferramenta usar (Tool Calling). O nosso código executa a ferramenta, aplica as travas de segurança (guardrails) e, se o Gemini falhar, um plano B (fallback) com regras simples continua atendendo.

## Como funciona

1. O cliente manda uma mensagem (`POST /chat`).
2. O Gemini recebe a mensagem e a lista de ferramentas disponíveis: `listar_cardapio`, `adicionar_item`, `ver_carrinho` e `confirmar_pedido`.
3. Se o modelo pedir uma ferramenta, o nosso código executa e devolve o resultado para ele.
4. O modelo escreve a resposta final para o cliente.
5. Se não houver chave, a internet falhar ou o modelo responder algo estranho, o fallback responde no lugar.

## Guardrails (rodam no nosso código, não dependem do modelo)

- O prato precisa existir no cardápio (que fica no banco).
- Quantidade de 1 a 10.
- O pedido só é confirmado se o cliente escreveu exatamente `SIM` na mensagem atual. Mesmo que o modelo peça para confirmar, a ferramenta recusa sem o SIM.
- Pedido vazio não pode ser confirmado.
- Mensagem de 1 a 500 caracteres.

## Banco de dados (SQLite)

Tabelas `cardapio`, `pedidos` e `itens`. Cada cliente tem um pedido "aberto" (o carrinho) e, ao confirmar, ele vira "confirmado" com o total gravado.

## Como rodar

    python -m venv venv
    pip install -r requirements.txt
    copy .env.example .env      (no Linux/Mac: cp .env.example .env)
    # coloque sua GEMINI_API_KEY no arquivo .env
    uvicorn app.main:app --reload

Abra http://127.0.0.1:8000/docs. Sem a chave, o agente roda só com o fallback.

Para testar no terminal: `python demo_chat.py` (mostra se a resposta veio do `gemini` ou do `fallback`).

## Testes

    python -m pytest -v

Os testes usam um banco temporário e um "Gemini falso", então rodam sem internet e sem chave. Eles cobrem os guardrails, o carrinho por cliente, o fallback e o Tool Calling (incluindo o caso do modelo tentar confirmar o pedido sem o SIM).

## Limitações

- O histórico da conversa fica na memória (some ao reiniciar a API).
- O cardápio é fixo (vem de `CARDAPIO_INICIAL`).
- Não há autenticação nem pagamento de verdade.
- O modelo padrão é `gemini-3.5-flash-lite`. Se não estiver disponível na sua conta, defina `GEMINI_MODEL` no `.env`.

## Stack

Python, FastAPI, Pydantic, SQLite, pytest, Gemini (google-genai)
