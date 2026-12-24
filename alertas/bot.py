"""Junta tudo: lê as APIs, decide, avisa e responde."""

import argparse
import logging
import os
import time
import tomllib
from pathlib import Path

import requests

from .ia import responder
from .regras import Avisos, Regra, pegar
from .telegram import Telegram, Terminal

log = logging.getLogger("alertas")


class Bot:
    def __init__(self, regras, canal, http=None, ia=None):
        self.regras, self.canal, self.ia = regras, canal, ia
        self.http = http or requests.Session()
        self.avisos, self.valores = Avisos(), {}

    def verificar(self, agora: float) -> None:
        paginas: dict[str, object] = {}  # duas regras no mesmo endereço fazem um pedido só
        for regra in self.regras:
            try:
                if regra.url not in paginas:
                    resposta = self.http.get(regra.url, timeout=15)
                    resposta.raise_for_status()
                    paginas[regra.url] = resposta.json()
                valor = pegar(paginas[regra.url], regra.campo)
                texto = self.avisos.decidir(regra, valor, agora)
            except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as erro:
                self.valores[regra.nome] = "sem leitura"
                log.warning("%s sem leitura: %s", regra.nome, type(erro).__name__)
                continue
            self.valores[regra.nome] = valor
            if texto:
                self.canal.enviar(texto)

    def atender(self) -> None:
        for texto in self.canal.perguntas():
            if texto == "/status":
                linhas = [f"{'⚠️' if n in self.avisos.ativos else '✅'} {n}: {v}" for n, v in self.valores.items()]
                self.canal.enviar("\n".join(linhas) or "Ainda não li nada.")
            elif self.ia and not texto.startswith("/"):
                try:
                    self.canal.enviar(self.ia(texto, self.valores))
                except requests.RequestException as erro:
                    log.warning("IA sem resposta: %s", type(erro).__name__)
                    self.canal.enviar("Não consegui responder agora. Use /status.")
            else:
                self.canal.enviar("Use /status para ver os valores.")


def carregar(caminho: Path) -> tuple[int, list[Regra]]:
    dados = tomllib.loads(caminho.read_text(encoding="utf-8"))
    regras = [Regra(**r) for r in dados["regra"]]
    if len({r.nome for r in regras}) != len(regras):
        raise ValueError("Há duas regras com o mesmo nome")
    return max(10, dados.get("intervalo_seg", 60)), regras


def principal() -> None:
    p = argparse.ArgumentParser(description="Lê APIs e avisa no Telegram.")
    p.add_argument("--config", type=Path, default=Path("config.toml"))
    p.add_argument("--terminal", action="store_true", help="mostra os avisos aqui, sem Telegram")
    p.add_argument("--uma-vez", action="store_true", help="verifica uma vez e sai")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    intervalo, regras = carregar(a.config)
    canal = Terminal() if a.terminal else Telegram(os.environ["TELEGRAM_TOKEN"], os.environ["TELEGRAM_CHAT"])
    chave, modelo = os.getenv("ANTHROPIC_API_KEY"), os.getenv("MODELO_IA", "claude-haiku-5-5")
    ia = (lambda texto, valores: responder(texto, valores, chave, modelo)) if chave else None
    bot, proxima = Bot(regras, canal, ia=ia), 0.0
    while True:
        try:
            if time.monotonic() >= proxima:
                proxima = time.monotonic() + intervalo
                bot.verificar(time.time())
            bot.atender()
        except ConnectionError as erro:  # queda de internet não derruba o bot
            log.warning("%s", erro)
        if a.uma_vez:
            return
        time.sleep(3)


if __name__ == "__main__":
    principal()
