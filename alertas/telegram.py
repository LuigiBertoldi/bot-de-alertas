"""Conversa com o Telegram. O token fica só em memória e nunca vai para o log."""

import requests


class Telegram:
    def __init__(self, token: str, chat: str, sessao=None):
        self._base = f"https://api.telegram.org/bot{token}"
        self.chat = str(chat)
        self._http = sessao or requests.Session()
        self._proximo = 0

    def _chamar(self, metodo: str, espera: float = 15, **dados):
        try:
            resposta = self._http.post(f"{self._base}/{metodo}", json=dados, timeout=espera)
            resposta.raise_for_status()
            return resposta.json()["result"]
        except requests.RequestException as erro:
            # a mensagem original traz o endereço com o token dentro
            raise ConnectionError(f"Telegram falhou em {metodo}: {type(erro).__name__}") from None

    def enviar(self, texto: str) -> None:
        self._chamar("sendMessage", chat_id=self.chat, text=texto[:4000])

    def perguntas(self) -> list[str]:
        """Mensagens novas, só do chat autorizado."""
        textos = []
        for item in self._chamar("getUpdates", offset=self._proximo, timeout=0):
            self._proximo = item["update_id"] + 1
            mensagem = item.get("message") or {}
            if str(mensagem.get("chat", {}).get("id")) == self.chat and mensagem.get("text"):
                textos.append(mensagem["text"].strip())
        return textos


class Terminal:
    """Troca o Telegram pelo terminal, para testar sem conta."""

    def enviar(self, texto: str) -> None:
        print(texto)

    def perguntas(self) -> list[str]:
        return []
