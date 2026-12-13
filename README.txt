V3 INSTALLATION
Upload index.html, worker.py, config.json, data/state.json and .github/workflows/monitor.yml to the root of your GitHub repository, preserving folders.

PAIR SELECTION: Edit config.json symbols, e.g. ["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT"]. Use valid Binance Spot symbols.
ACTIVE STRATEGY: EMA Crossover, RSI Mean Reversion, MACD Momentum, or Donchian Breakout.

TELEGRAM: Create a bot with @BotFather, start a private chat, then GitHub repo > Settings > Secrets and variables > Actions. Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID. Never publish the token or put it in code.

RUN: Commit to main. GitHub > Actions > Professional Paper Monitor > Run workflow. Enable Pages: Settings > Pages > Deploy from a branch > main > /(root). Open the Pages URL after the first successful run.

BACKTEST: 1H, up to 500 candles per pair, next candle open entry, ATR 1.5 stop, 2R target, estimated fee, stop-first assumption if SL and TP touch in same candle. Simplified model: spread, slippage, funding, liquidity and execution are not fully modelled.

LIMITS: Scheduled GitHub Actions may be delayed or paused and are not guaranteed 24/7. Dashboard updates when opened/refreshed. Public Binance data only. No account/API key or real order function. Paper simulation only.
