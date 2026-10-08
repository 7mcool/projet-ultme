# Cognitive Trading Lab

This service is the model-driven successor to the failed fixed-strategy OMNI
engine. The default `run` command now requires a real language model and uses
that model as the strategy author and decision maker. The previous fixed trend,
mean-reversion, and breakout search is retained only as the explicitly named
`legacy-benchmark` command.

This is not a profitability promise, AGI, or automatic model-weight training.
It is a persistent tool-using cognitive system: the model researches, formulates
and criticizes hypotheses, measures them, remembers evidence-linked lessons,
and may submit an intent. Deterministic software provides its senses, laboratory,
memory, and non-negotiable execution limits.

## What Actually Thinks

The default brain is `qwen3.5:9b` running locally through Ollama. DeepSeek is an
optional remote provider. A chat API is only the transport; autonomy comes from
the multi-turn agent loop and its tools.

The supervising model chooses which evidence and specialists it needs. Separate
model calls provide these roles:

- technical market observation;
- regime analysis;
- microstructure and execution-quality criticism;
- fundamental and event research;
- adversarial risk criticism.

A trade intent is accepted from the brain only after it has inspected the
market, recalled memory, tested a hypothesis that it authored in the current
cycle, consulted the regime, technical, and risk critics, and matched the
current trigger of that tested hypothesis. Abstention is always valid.

## Tools

The model can independently use:

- raw closed MT5 candles, live bid/ask, tick volume, and broker constraints;
- a generated candlestick PNG for visual analysis;
- public-web search and page reading with source URLs;
- prior hypotheses, outcomes, and durable lessons in SQLite;
- a general expression language for inventing entry hypotheses;
- chronological discovery, validation, and untouched holdout evaluation;
- sanitized account and exposure state;
- specialist consultations;
- `submit_trade_intent` or `abstain` as terminal actions.

Web pages are treated as untrusted evidence. Only public HTTPS pages returned by
the same cycle's search can be opened. Local/private addresses, oversized pages,
unsupported content, redirects to private hosts, and unlimited browsing are
blocked.

## Learning

Learning has two concrete forms:

1. The model changes or rejects its hypotheses after tool evidence.
2. After a cognitive trade closes, a post-trade model reviews decision quality
   separately from luck and writes cautious, sourced lessons to SQLite.

Those lessons and previous experiments are recalled in later cycles. This is
episodic and research memory; it does not secretly fine-tune the base model.

## Safety Boundary

The model cannot choose volume and cannot call MT5 order functions. It only
submits direction, stop, target, confidence, thesis, evidence, and invalidation.
The deterministic supervisor independently checks:

- research evidence and current trigger;
- exact demo-account identity and terminal permissions;
- arming token and kill switch;
- foreign/manual exposure when clean-account mode is enabled;
- stop/target geometry and broker stop distance;
- spread, confidence, daily loss, drawdown, cluster, position, and open-risk
  limits;
- monetary loss at the stop and broker minimum lot;
- `order_check` before `order_send`.

There is no real-account execution mode. Nothing in this design can guarantee a
trade, an opportunity, profitability, or an x10/x50 result.

## Modes

- `research`: full cognition, Internet research, experiments, and memory; no
  paper or MT5 order. This is the default.
- `paper`: the same cognitive loop with local simulated fills.
- `demo_auto`: direct execution on the exact armed MT5 demo account after every
  guard passes.

The service is intentionally shipped in `research` and disarmed.

## Configuration

```powershell
Copy-Item .env.example .env
python -m ai_trading_lab doctor
python -m ai_trading_lab research --symbols BTCUSD
python -m ai_trading_lab status
```

Default local brain:

```dotenv
ATL_LLM_PROVIDER=ollama
ATL_LLM_MODEL=qwen3.5:9b
ATL_LLM_BASE_URL=http://127.0.0.1:11434
```

Optional DeepSeek brain:

```dotenv
ATL_LLM_PROVIDER=deepseek
ATL_LLM_MODEL=deepseek-flash
ATL_LLM_BASE_URL=https://api.deepseek.com
DEEPSEEK_API_KEY=<secret>
```

## Running

One safe cognitive cycle:

```powershell
python -m ai_trading_lab research --symbols BTCUSD EURUSD_i
```

Continuous loop using the mode in `.env`:

```powershell
.\start.ps1
python -m ai_trading_lab status
.\stop.ps1
```

The heartbeat identifies `engine: cognitive`, model provider, model name, and
cycle outcomes. `start.ps1` starts the cognitive loop, not the legacy engine.

The old bounded strategy search is available only for comparison:

```powershell
python -m ai_trading_lab legacy-benchmark --symbols BTCUSD
```

## Direct Demo Execution

Set `ATL_MODE=demo_auto`, the exact expected demo login/server and symbols, then
diagnose every blocker:

```powershell
python -m ai_trading_lab doctor
python -m ai_trading_lab arm-demo --login <exact-demo-login>
python -m ai_trading_lab run --once
```

Emergency controls:

```powershell
python -m ai_trading_lab kill
python -m ai_trading_lab disarm
python -m ai_trading_lab resume
```

One process controls one MT5 installation. The Pro crypto/Forex terminal and the
SyntX terminal therefore require separate processes, data directories, expected
accounts, and risk budgets.

## Absolute Freedom Mode (`ATL_FREEDOM=absolute`)

Owner decision of 2026-10-04: the agent receives only the objective
("apprendre tout seul a trader et etre rentable, et trouver ta performance
maximale ou ta limite de rendement sur la duree") and full control of one demo
account (Weltrade-Demo 43310275, 200 USD).

- `ATL_SYMBOLS=ALL`: every tradable symbol of the account. Each cycle the fast
  model picks up to `ATL_FOCUS_MAX_SYMBOLS` open markets from a compact table
  (1h/24h change, 24h range, spread); markets with an open position are always
  added. If the model fails, a labeled fallback ranks by recent movement.
- For each focused market the main model runs one free tool loop
  (`freedom.py`): prices, chart, general web search (DuckDuckGo) and news
  (GDELT), arXiv, hypothesis tests, specialists, notes, scoreboard, and
  `open_position` / `close_position` / `modify_position` / `list_my_positions`.
- The model chooses the volume in lots; stop-loss and take-profit are optional.
  No risk, exposure, position-count, spread, or confidence limit is applied and
  the `ATL_RISK_*` / `ATL_MAX_*` values are ignored in this mode.
- Kept outside its reach: the account lock (`MT5DemoBroker.preflight`: demo
  account, exact arm token `DEMO_AUTO:<login>`, kill switch, no foreign
  exposure), broker `order_check` before `order_send`, and the scoreboard.
- `python -m ai_trading_lab score` writes `scoreboard.json` from the broker's
  own deal history (deposits, trades, win rate, profit factor, drawdown,
  per-symbol results, trades opened by anything else). The agent can read it
  through `read_scoreboard`; no tool can write it.

## Tests

```powershell
python -m pytest
```

The suite covers the original execution guards plus real model-selected tool
dispatch, the open hypothesis language, chronological experiments, cognitive
risk isolation, memory, and blocked private-network access.
