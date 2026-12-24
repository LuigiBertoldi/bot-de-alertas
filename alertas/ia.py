"""Resposta com IA, opcional. Sem chave configurada, o bot funciona sem esta parte."""

import requests

INSTRUCAO = (
    "Você responde sobre os alertas de um monitor. Use só os valores recebidos. "
    "Se eles não bastarem, diga que não sabe. Responda em português, em até três frases."
)


def responder(pergunta: str, valores: dict, chave: str, modelo: str, http=requests) -> str:
    resposta = http.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": chave, "anthropic-version": "2023-06-01"},
        json={
            "model": modelo,
            "max_tokens": 300,
            "system": INSTRUCAO,
            "messages": [{"role": "user", "content": f"Valores agora: {valores}\n\nPergunta: {pergunta}"}],
        },
        timeout=30,
    )
    resposta.raise_for_status()
    return "".join(b["text"] for b in resposta.json()["content"] if b["type"] == "text")
