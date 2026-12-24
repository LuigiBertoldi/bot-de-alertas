"""Decide quando avisar. Não fala com a internet, então dá para testar tudo."""

import operator
from dataclasses import dataclass

COMPARAR = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le, "==": operator.eq, "!=": operator.ne}


@dataclass(frozen=True)
class Regra:
    nome: str
    url: str
    campo: str
    comparar: str
    limite: object
    lembrar_min: int = 60

    def __post_init__(self):
        if self.comparar not in COMPARAR:
            raise ValueError(f"{self.nome}: comparação '{self.comparar}' não existe")
        if not self.url.startswith("https://"):
            raise ValueError(f"{self.nome}: use um endereço https")


def pegar(dados, campo: str):
    """Lê um campo dentro do JSON. Ex.: 'fila.0.tamanho'."""
    for parte in campo.split("."):
        dados = dados[int(parte)] if isinstance(dados, list) else dados[parte]
    return dados


class Avisos:
    """Avisa quando começa, lembra de tempos em tempos e avisa quando normaliza."""

    def __init__(self):
        self._ultimo: dict[str, float] = {}

    def decidir(self, regra: Regra, valor, agora: float) -> str | None:
        disparou = COMPARAR[regra.comparar](valor, regra.limite)
        ultimo = self._ultimo.get(regra.nome)
        if disparou and ultimo is None:
            self._ultimo[regra.nome] = agora
            return f"⚠️ {regra.nome}: {valor}"
        if disparou and agora - ultimo >= regra.lembrar_min * 60:
            self._ultimo[regra.nome] = agora
            return f"⏰ {regra.nome} continua: {valor}"
        if not disparou and ultimo is not None:
            del self._ultimo[regra.nome]
            return f"✅ {regra.nome} normalizou: {valor}"
        return None

    @property
    def ativos(self) -> list[str]:
        return sorted(self._ultimo)
