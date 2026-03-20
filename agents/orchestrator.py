"""
Agent 1 — Orchestrator Agent
Master coordinator for the Bloomberg Terminal dashboard.
Runs the main refresh loop, dispatches tasks to all specialist agents,
aggregates results, and triggers the UI renderer.

Agent Map:
                        ┌─────────────────────────┐
                        │   OrchestratorAgent (1)  │
                        └────┬───┬───┬───┬────┬───┘
                             │   │   │   │    │
               ┌─────────────┘   │   │   │    └──────────────────┐
               ▼                 ▼   │   ▼                        ▼
   MarketDataAgent (2)   NewsAgent(3)│ PortfolioAgent (4)   UIRenderer (6)
                                     ▼
                             AnalysisAgent (5)
"""
import asyncio
import logging
import signal
import sys
import time
from datetime import datetime, timezone

from agents.market_data_agent import MarketDataAgent
from agents.news_agent import NewsAgent
from agents.portfolio_agent import PortfolioAgent
from agents.analysis_agent import AnalysisAgent
from agents.ui_renderer import UIRenderer
from config import REFRESH_INTERVAL

log = logging.getLogger(__name__)


class OrchestratorAgent:
    """
    Agent 1 — Orchestrator
    Responsibilities:
    - Start/stop the UI live display
    - Dispatch to MarketData, News, Portfolio, and Analysis agents
    - Aggregate state into a single DashboardState
    - Trigger UI re-render every REFRESH_INTERVAL seconds
    - Handle graceful shutdown on Ctrl+C
    """

    def __init__(self):
        self._market  = MarketDataAgent()
        self._news    = NewsAgent()
        self._portfolio = PortfolioAgent()
        self._analysis  = AnalysisAgent()
        self._ui        = UIRenderer()
        self._running   = False

    # ── Main entry ────────────────────────────────────────────────────────
    async def run(self):
        """Async main loop. Called by main.py via asyncio.run()."""
        self._running = True

        # Graceful shutdown on SIGINT / SIGTERM
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, self._shutdown)
            except (NotImplementedError, RuntimeError):
                # Windows doesn't support add_signal_handler
                pass

        live = self._ui.start()

        try:
            with live:
                # Initial load (force=True to bypass cache on startup)
                await self._refresh_cycle(force=True)

                while self._running:
                    await asyncio.sleep(REFRESH_INTERVAL)
                    if self._running:
                        await self._refresh_cycle()
        except KeyboardInterrupt:
            pass
        finally:
            self._ui.stop()
            self._print_goodbye()

    # ── Refresh cycle ─────────────────────────────────────────────────────
    async def _refresh_cycle(self, force: bool = False):
        """
        One full data→analysis→render cycle.
        Runs IO-bound fetches in executor threads to avoid blocking the event loop.
        """
        loop = asyncio.get_running_loop()

        # Step 1 & 2: Fetch market data + news concurrently
        snapshot_task = loop.run_in_executor(None, lambda: self._market.fetch(force=force))
        news_task     = loop.run_in_executor(None, lambda: self._news.fetch(force=force))

        snapshot, news = await asyncio.gather(snapshot_task, news_task)

        # Step 3: Portfolio (needs market prices from snapshot)
        portfolio = await loop.run_in_executor(
            None, lambda: self._portfolio.calculate(snapshot)
        )

        # Step 4: AI analysis (needs market + portfolio)
        analysis = await loop.run_in_executor(
            None, lambda: self._analysis.explain(snapshot, portfolio, force=force)
        )

        # Step 5: Render
        self._ui.render(snapshot, portfolio, news, analysis)

        log.debug(
            "Refresh cycle complete at %s — %d quotes, %d news items",
            datetime.now(timezone.utc).strftime("%H:%M:%S"),
            len(snapshot.watchlist),
            len(news),
        )

    def _shutdown(self):
        """Signal handler — stops the main loop cleanly."""
        self._running = False

    @staticmethod
    def _print_goodbye():
        print(
            "\n\033[1;36m  BLP<GO — Bloomberg Terminal closed. "
            "Market data courtesy of Yahoo Finance. "
            "AI analysis by Claude (Anthropic).\033[0m\n"
        )
