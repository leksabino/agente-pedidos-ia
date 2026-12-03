# demo_chat.py - só pra testar no terminal digitando (não é a API oficial)
# Pra usar a API: uvicorn app.main:app --reload

from app.agent import processar_mensagem
from app.database import criar_tabelas

criar_tabelas()

print("=== Agente de Pedidos IA - Demo no Terminal ===")
print("Digite 'sair' para parar")
print("Você pode digitar: cardapio, 1 a 4, 'batata frita', 'quero 2 pizzas', SIM para confirmar")
print("-------------------------------------------")

while True:
    mensagem = input("\nVocê: ").strip()
    if mensagem == "":
        print("Agente: Digite alguma coisa, ex: cardapio")
        continue
    if mensagem.lower() == "sair":
        print("Agente: Tchau! Obrigado pelo pedido.")
        break
    resultado = processar_mensagem(mensagem, "Alexssander")
    print(f"Agente ({resultado['modo']}): {resultado['resposta']}")
