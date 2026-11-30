# Fábrica de Chipá — production & inventory system with voice input and demand forecasting

A Django app for a small chipá (Paraguayan/Argentine cheese bread) factory: raw materials, recipes, production
orders, finished-goods lots, branches and delivery routes, plus three applied-ML features:

- **Voice data entry.** Operators dictate commands such as *"descontá 250 gramos de sal"*. The transcript is turned
  into a structured command (action, product, quantity, unit) by an **LLM with structured outputs** (OpenAI or
  Claude, configurable), with a
  **rule-based parser as fallback**. Both are measured on a labelled evaluation set.
- **Demand forecasting.** Holt-Winters (statsmodels) on daily demand, with **rolling-origin backtesting** and MAPE
  compared against a seasonal-naive baseline, shown next to every forecast.
- **Delivery routing.** Exhaustive search over stop orders (fine for a handful of branches) with Haversine
  distances, exported as a Google Maps route.

It started as my BSc thesis prototype (Artificial Intelligence & Robotics, Universidad Siglo 21) and was later
cleaned up for this portfolio. **All data is synthetic**; this is not a production deployment.

![Dashboard](docs/screenshots/dashboard.png)

## Architecture

```mermaid
flowchart LR
    subgraph Browser
        UI[Django templates + Bootstrap]
        WS[Web Speech API<br/>speech-to-text]
    end
    subgraph Django
        V[Views]
        VP[utils.voice_llm<br/>LLM extraction]
        RP[utils.voice_parser<br/>rule-based fallback]
        FC[ia.forecasting<br/>Holt-Winters + backtest]
        PS[produccion.services<br/>atomic order confirmation]
    end
    DB[(MySQL)]
    LLM[[OpenAI or Claude API<br/>structured outputs]]

    WS -- transcript --> V
    UI --> V
    V --> VP
    VP -- schema-validated JSON --> LLM
    VP -. on any failure .-> RP
    V --> FC
    V --> PS
    V --> DB
    FC --> DB
    PS --> DB
```

| Area | Implementation |
|---|---|
| Web | Django 5.2, server-rendered templates, Bootstrap 5, Chart.js |
| Database | MySQL 8.4 in Docker (SQLite for quick local runs and tests) |
| Voice | Browser Web Speech API for speech-to-text; OpenAI (Responses API) or Claude (Messages API) with Pydantic structured outputs for extraction; rule-based parser as fallback. A server-side Google Cloud Speech-to-Text endpoint is also available. |
| Forecasting | `statsmodels` ExponentialSmoothing (additive trend and weekly seasonality), rolling-origin backtest |
| Ops | Docker Compose, gunicorn + WhiteNoise, GitHub Actions (ruff, pytest, migration check, eval) |

## Run it

### With Docker (recommended)

```bash
cp .env.example .env      # then set SECRET_KEY, MYSQL_PASSWORD, MYSQL_ROOT_PASSWORD, DEMO_ADMIN_PASSWORD
docker compose up --build
```

Open http://localhost:8000 and sign in with `DEMO_ADMIN_USERNAME` / `DEMO_ADMIN_PASSWORD` from your `.env`.
On start the container runs migrations and `python manage.py seed`, which loads the synthetic demo data
(8 branches, raw materials, a product with its recipe, production orders and forecasts).

### Without Docker

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env      # set SECRET_KEY; remove DATABASE_URL to use SQLite
python manage.py migrate
python manage.py seed
python manage.py runserver
```

`mysqlclient` needs the MySQL client headers on Linux (`default-libmysqlclient-dev pkg-config`).

### Turn on LLM extraction

Set `VOICE_LLM_ENABLED=true`, choose `VOICE_LLM_PROVIDER` (`openai` or `anthropic`) and set the matching
`OPENAI_API_KEY` or `ANTHROPIC_API_KEY` in `.env`. Default models are `gpt-5-mini` and `claude-opus-5-5`;
`VOICE_LLM_MODEL` overrides them. Without a key, or if the call fails, the rule-based parser answers and the
response says so (`"fuente": "reglas"`).

## Voice command extraction

The browser transcribes speech; the server receives text like *"entraron dos kilos y medio de manteca"* and must
return:

```json
{"accion": "ingreso", "producto": "Manteca", "cantidad": 2.5, "unidad": "kg"}
```

**LLM path** (`utils/voice_llm.py`). The transcript and the current catalog of products and raw materials go to
the configured provider with a Pydantic schema as the output format (`responses.parse` on OpenAI,
`messages.parse` on Claude), so the response is validated before it is used. The product must be a catalog name; if
the model returns something else it is mapped to the closest entry or dropped.

**Rule-based path** (`utils/voice_parser.py`). Verb stems for the action, a unit alias table, Spanish number words
and fractions ("medio", "treinta y cinco"), and fuzzy matching against the catalog. It runs offline and is the
fallback for any LLM error.

### Evaluation

`eval/voice_commands.jsonl` has 40 synthetic commands with the expected fields: voseo ("agregá"), numbers as words,
fractions, missing action or unit, out-of-catalog products and speech-recognition errors ("queso para guay").
`eval/run_voice_eval.py` reports per-field accuracy and exact match (all four fields right).

| Extractor | Action | Product | Quantity | Unit | Exact match |
|---|---|---|---|---|---|
| Rule-based parser | 95% | 92.5% | 97.5% | 100% | **87.5%** (35/40) |
| LLM (OpenAI) | — | — | — | — | not measured yet |

The rule-based errors are verbs outside its list ("llegaron", "hicimos"), "queso" followed by extra words, and
"dos kilos y medio". The LLM row will be filled in after running `python eval/run_voice_eval.py --llm`, which
needs an API key.

Caveat: the parser and the evaluation set were written by the same person, so this set is not independent and the
rule-based score is likely optimistic. A fairer test would use commands dictated by real operators.

```bash
python eval/run_voice_eval.py            # rule-based parser
python eval/run_voice_eval.py --llm      # plus the LLM (VOICE_LLM_PROVIDER and its API key)
```

## Demand forecasting

`ia/forecasting.py` fits an additive Holt-Winters model (trend + weekly seasonality, parameters estimated by
maximum likelihood) on 90 days of synthetic daily demand per product. Each forecast is backtested with a rolling
origin: four non-overlapping windows of the same horizon, each scored on data the model did not see. The forecast
page shows the model's MAPE next to a seasonal-naive baseline (same weekday last week).

On the demo data: 7-day horizon, MAPE 3.3% vs 3.9% for the baseline; 14-day horizon, 3.8% vs 5.9%.
These numbers come from a synthetic series with a known weekly pattern, so they show the evaluation method works,
not how the model would do on real sales.

![Forecast](docs/screenshots/forecast.png)

## Delivery routing

The operator picks the branches to visit; the app finds the shortest visiting order from the factory (exhaustive
search, Haversine distances) and opens it as a multi-stop Google Maps route.

![Logistics](docs/screenshots/logistics.png)

## Technical decisions

- **LLM for extraction, rules as the floor.** The voice flow must work without network or credits, so every LLM
  failure (timeout, refusal, invalid output) falls back to the deterministic parser, and the UI is told which one
  answered.
- **Structured outputs instead of prompt-and-parse.** The schema is enforced by the API and validated by Pydantic;
  catalog names are checked again on the server.
- **Backtesting next to every forecast.** A forecast without an error estimate is hard to trust; the baseline shows
  whether the model adds anything over "same as last week".
- **Production confirmation is transactional.** Confirming an order locks the row, checks stock for every recipe
  item, consumes raw materials, creates the lot and the finished-goods movement in one transaction, and rejects a
  second confirmation.
- **Domain names stay in Spanish.** Models, URLs and UI are in Spanish because the users are; new modules and all
  documentation are in English.

## Project layout

```
core/            branches, dashboard, seed command
materias_primas/ raw materials and stock movements
productos/       finished goods, lots and FEFO dispatch (first expired, first out)
produccion/      recipes (BOM), production orders, atomic confirmation
ia/              forecasting (statsmodels), forecast views, voice endpoints
logistica/       route optimisation and Google Maps export
utils/           voice parser (rules) and LLM extractor
eval/            voice extraction dataset and evaluation script
tests/           pytest suite
```

## Tests

```bash
pytest          # 41 tests: parser, LLM fallback (fake client), forecasting, production, views
ruff check .
```

## License

No license yet: all rights reserved. Contact me if you want to reuse it.
