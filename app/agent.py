# app/agent.py - cérebro do agente: Gemini decide qual ferramenta chamar (Tool Calling).
# Se o Gemini não estiver disponível (sem chave ou erro), usa o fallback com regras simples.

import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from app import tools
from app.fallback import responder_sem_ia
from app.guardrails import e_confirmacao

load_dotenv()

MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_VOLTAS = 4  # quantas vezes o modelo pode pedir ferramentas antes de desistirmos
MAX_MENSAGENS_HISTORICO = 10

INSTRUCOES = """Você é o atendente de uma lanchonete. Fale em português, de forma curta e simpática.
Regras:
- Use SEMPRE as ferramentas para consultar o cardápio, montar e ver o pedido. Nunca invente prato ou preço.
- Só adicione itens que existem no cardápio, com o nome exato.
- Para fechar o pedido, o cliente precisa escrever SIM. Se ele não escreveu, peça para digitar SIM.
- Se o assunto não for o pedido, diga educadamente que só ajuda com pedidos."""

# Memória curta da conversa de cada cliente (só texto, sem as chamadas de ferramenta)
historico = {}

_cliente_gemini = None
_cliente_criado = False


def _obter_cliente():
    # Cria o cliente do Gemini uma vez. Sem chave, devolve None (usa fallback).
    global _cliente_gemini, _cliente_criado
    if not _cliente_criado:
        _cliente_criado = True
        chave = os.getenv("GEMINI_API_KEY")
        if chave:
            _cliente_gemini = genai.Client(api_key=chave)
        else:
            print("Sem GEMINI_API_KEY, usando fallback")
    return _cliente_gemini


def _declaracoes():
    # Descreve pra o modelo quais ferramentas existem e quais parâmetros elas recebem
    return [
        types.FunctionDeclaration(
            name="listar_cardapio",
            description="Mostra os pratos e os preços do cardápio.",
        ),
        types.FunctionDeclaration(
            name="adicionar_item",
            description="Adiciona um prato do cardápio ao pedido do cliente.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "nome": types.Schema(
                        type=types.Type.STRING,
                        description="Nome exato do prato, como aparece no cardápio",
                    ),
                    "quantidade": types.Schema(
                        type=types.Type.INTEGER,
                        description="Quantidade, de 1 a 10",
                    ),
                },
                required=["nome", "quantidade"],
            ),
        ),
        types.FunctionDeclaration(
            name="ver_carrinho",
            description="Mostra os itens e o total do pedido atual.",
        ),
        types.FunctionDeclaration(
            name="confirmar_pedido",
            description="Fecha o pedido. Só funciona se o cliente escreveu SIM na mensagem atual.",
        ),
    ]


def chamar_modelo(conteudos):
    # Única função que fala com a internet. Os testes trocam ela por uma versão falsa.
    return _obter_cliente().models.generate_content(
        model=MODELO,
        contents=conteudos,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCOES,
            tools=[types.Tool(function_declarations=_declaracoes())],
            # Desliga a execução automática: quem executa as ferramentas é o NOSSO código
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        ),
    )


def executar_ferramenta(nome: str, argumentos: dict, cliente: str, mensagem: str):
    # O modelo só PEDE a ferramenta. Aqui é o nosso código que decide executar.
    if nome == "listar_cardapio":
        return tools.listar_cardapio()
    if nome == "adicionar_item":
        quantidade = argumentos.get("quantidade", 1)
        try:
            quantidade = int(quantidade)
        except (TypeError, ValueError):
            return {"erro": "Quantidade inválida."}
        return tools.adicionar_item(cliente, str(argumentos.get("nome", "")), quantidade)
    if nome == "ver_carrinho":
        return tools.ver_carrinho(cliente)
    if nome == "confirmar_pedido":
        # A confirmação vem do que o CLIENTE escreveu, nunca do que o modelo diz.
        return tools.confirmar_pedido(cliente, e_confirmacao(mensagem))
    return {"erro": f"Ferramenta desconhecida: {nome}"}


def _conversar_com_gemini(mensagem: str, cliente: str) -> str:
    anteriores = historico.get(cliente, [])
    conteudos = anteriores + [types.Content(role="user", parts=[types.Part(text=mensagem)])]

    for _ in range(MAX_VOLTAS):
        resposta = chamar_modelo(conteudos)
        chamadas = resposta.function_calls

        # Sem pedido de ferramenta = o modelo já tem a resposta final
        if not chamadas:
            texto = resposta.text
            if not texto:
                raise RuntimeError("Gemini devolveu resposta vazia")
            historico[cliente] = (
                anteriores
                + [
                    types.Content(role="user", parts=[types.Part(text=mensagem)]),
                    types.Content(role="model", parts=[types.Part(text=texto)]),
                ]
            )[-MAX_MENSAGENS_HISTORICO:]
            return texto

        # Guarda o pedido do modelo e devolve o resultado de cada ferramenta
        conteudos.append(resposta.candidates[0].content)
        partes = []
        for chamada in chamadas:
            resultado = executar_ferramenta(
                chamada.name, dict(chamada.args or {}), cliente, mensagem
            )
            partes.append(
                types.Part.from_function_response(
                    name=chamada.name, response={"resultado": resultado}
                )
            )
        conteudos.append(types.Content(role="user", parts=partes))

    raise RuntimeError("O modelo pediu ferramentas demais")


def processar_mensagem(mensagem: str, cliente: str = "Cliente"):
    if _obter_cliente() is None:
        return {"resposta": responder_sem_ia(mensagem, cliente), "modo": "fallback"}
    try:
        return {"resposta": _conversar_com_gemini(mensagem, cliente), "modo": "gemini"}
    except Exception as erro:
        # Qualquer falha (internet, cota, resposta estranha) cai no plano B
        print(f"Gemini falhou ({erro}), usando fallback")
        return {"resposta": responder_sem_ia(mensagem, cliente), "modo": "fallback"}
