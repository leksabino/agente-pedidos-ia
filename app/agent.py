# app/agent.py - versão provisória: por enquanto só usa o fallback (o Gemini entra no próximo passo)

from app.fallback import responder_sem_ia

historico = {}  # memória da conversa; será usada quando o Gemini entrar


def processar_mensagem(mensagem: str, cliente: str = "Cliente"):
    return {"resposta": responder_sem_ia(mensagem, cliente), "modo": "fallback"}