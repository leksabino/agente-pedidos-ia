# app/main.py - API FastAPI, porta de entrada do agente

from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.agent import processar_mensagem
from app.database import criar_tabelas


@asynccontextmanager
async def lifespan(app: FastAPI):
    criar_tabelas()  # cria o banco quando a API sobe
    yield


app = FastAPI(title="Agente de Pedidos IA", lifespan=lifespan)


class Mensagem(BaseModel):
    # Limites de tamanho também são uma trava de segurança
    mensagem: str = Field(min_length=1, max_length=500)
    cliente: str = Field(default="Cliente", min_length=1, max_length=50)


@app.get("/")
def home():
    return {"status": "Agente online"}


@app.post("/chat")
def chat(dados: Mensagem):
    return processar_mensagem(dados.mensagem, dados.cliente)
