# Bot de alertas

Lê APIs de tempos em tempos e avisa no Telegram quando um valor passa do limite. Também responde `/status` e, se você quiser, perguntas com IA.

```
⚠️ Calor em Blumenau: 34.1
⏰ Calor em Blumenau continua: 34.6
✅ Calor em Blumenau normalizou: 31.8
```

As regras ficam em um arquivo, sem mexer no código:

```toml
[[regra]]
nome = "Calor em Blumenau"
url = "https://api.open-meteo.com/v1/forecast?latitude=-26.92&longitude=-49.07&current=temperature_2m"
campo = "current.temperature_2m"
comparar = ">="
limite = 33
```

## Como funciona

```mermaid
flowchart LR
  R["Regras<br>config.toml"] --> B["Bot"]
  P["APIs"] -->|a cada intervalo| B
  B --> D{"Passou do limite?"}
  D -->|começou| M["Avisa"]
  D -->|continua| L["Lembra depois de 60 min"]
  D -->|voltou ao normal| N["Avisa que normalizou"]
  M & L & N --> G["Telegram"]
  G -->|"/status ou pergunta"| B
```

## Decisões

| Decisão | Motivo |
| --- | --- |
| Avisa quando começa, lembra e avisa quando normaliza | Quem recebe sabe se ainda precisa agir |
| Uma API fora do ar não para as outras | O bot roda sozinho o dia todo |
| O token nunca aparece no erro nem no log | O endereço do Telegram leva o token dentro |
| Só responde ao chat autorizado | Qualquer pessoa pode achar um bot no Telegram |
| A IA recebe só os valores e a pergunta | Ela não tem acesso a mais nada |
| Duas regras no mesmo endereço fazem um pedido só | Respeita o limite da API |

## Testar sem conta no Telegram

```sh
pip install -r requirements.txt
cp config.exemplo.toml config.toml
python -m alertas.bot --terminal --uma-vez
```

Se nenhum limite for passado, ele não mostra aviso. Baixe o `limite` para ver um.

## Usar no Telegram

Defina `TELEGRAM_TOKEN` e `TELEGRAM_CHAT` como variáveis de ambiente e rode `python -m alertas.bot`. Para as respostas com IA, defina também `ANTHROPIC_API_KEY`. Ela é paga e o bot funciona sem ela.

Precisa de Python 3.11 ou mais novo.

## Testes

```sh
python -m pytest
```

## In English

A Python bot that polls JSON APIs, sends Telegram alerts when a value crosses a limit, and answers `/status` and optional AI questions. Rules live in a TOML file.

Feito com apoio do Claude.
