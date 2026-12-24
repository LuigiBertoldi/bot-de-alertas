from pathlib import Path

import pytest
import requests

from alertas.bot import Bot, carregar
from alertas.ia import responder
from alertas.regras import Avisos, Regra, pegar
from alertas.telegram import Telegram

R = Regra("Fila", "https://exemplo.test/a", "fila.0.tamanho", ">", 10, lembrar_min=30)


class Resposta:
    def __init__(self, dados, status=200):
        self._dados, self.status_code = dados, status

    def json(self):
        return self._dados

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError("erro em https://api.telegram.org/botSEGREDO/x")


class Http:
    def __init__(self, *respostas):
        self.respostas, self.pedidos = list(respostas), []

    def get(self, url, **k):
        self.pedidos.append((url, k))
        return self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]

    post = get


class Canal:
    def __init__(self, *perguntas):
        self.enviados, self._perguntas = [], list(perguntas)

    def enviar(self, texto):
        self.enviados.append(texto)

    def perguntas(self):
        return self._perguntas


def fila(n):
    return Resposta({"fila": [{"tamanho": n}]})


def test_avisa_lembra_e_normaliza():
    a = Avisos()
    assert a.decidir(R, 5, 0) is None
    assert a.decidir(R, 11, 0) == "⚠️ Fila: 11"
    assert a.decidir(R, 12, 60) is None
    assert a.decidir(R, 12, 1800) == "⏰ Fila continua: 12"
    assert a.decidir(R, 3, 1900) == "✅ Fila normalizou: 3"
    assert a.ativos == []


def test_le_campo_dentro_de_lista():
    assert pegar({"a": [{"b": 7}]}, "a.0.b") == 7


def test_duas_regras_no_mesmo_endereco_fazem_um_pedido():
    http = Http(fila(20))
    outra = Regra("Fila cheia", R.url, R.campo, ">", 100)
    Bot([R, outra], Canal(), http).verificar(0)
    assert len(http.pedidos) == 1


def test_api_fora_do_ar_nao_para_as_outras_regras():
    outra = Regra("Outra", "https://exemplo.test/b", "fila.0.tamanho", ">", 10)
    canal = Canal()
    bot = Bot([R, outra], canal, Http(Resposta({}, 500), fila(50)))
    bot.verificar(0)
    assert bot.valores == {"Fila": "sem leitura", "Outra": 50}
    assert canal.enviados == ["⚠️ Outra: 50"]


def test_status_e_pergunta():
    canal = Canal("/status", "como está?")
    bot = Bot([R], canal, Http(fila(2)), ia=lambda p, v: f"{p} {v['Fila']}")
    bot.verificar(0)
    bot.atender()
    assert canal.enviados == ["✅ Fila: 2", "como está? 2"]


def test_token_nao_aparece_no_erro():
    with pytest.raises(ConnectionError) as erro:
        Telegram("SEGREDO", "1", Http(Resposta({}, 401))).enviar("oi")
    assert "SEGREDO" not in str(erro.value)


def test_ignora_outros_chats():
    msgs = [
        {"update_id": 1, "message": {"chat": {"id": 1}, "text": "/status"}},
        {"update_id": 2, "message": {"chat": {"id": 99}, "text": "/status"}},
    ]
    assert Telegram("x", "1", Http(Resposta({"result": msgs}))).perguntas() == ["/status"]


def test_ia_recebe_so_os_valores():
    http = Http(Resposta({"content": [{"type": "text", "text": "Normal."}]}))
    assert responder("e aí?", {"Fila": 2}, "chave", "modelo", http) == "Normal."
    assert "{'Fila': 2}" in http.pedidos[0][1]["json"]["messages"][0]["content"]


def test_exemplo_de_config_e_valido():
    intervalo, regras = carregar(Path(__file__).parent.parent / "config.exemplo.toml")
    assert intervalo == 60 and len(regras) == 2


def test_recusa_endereco_sem_https():
    with pytest.raises(ValueError):
        Regra("x", "http://exemplo.test", "a", ">", 1)
