#!/usr/bin/env python3
"""
BLP<GO — Bloomberg-Style Financial Terminal Dashboard
======================================================

Multi-agent real-time market data terminal for finance professionals
and laymen alike. Displays live prices, news, portfolio P&L, and
AI-powered plain-English market explanations.

╔══════════════════════════════════════════════════════════════════════╗
║              AGENT MAP  (6 agents)                                   ║
║                                                                      ║
║  ┌────────────────────────────────────────────────────────────────┐  ║
║  │              🎯 ORCHESTRATOR AGENT (1)                          │  ║
║  │   Master loop · dispatches tasks · aggregates results           │  ║
║  └──────┬──────────┬─────────────┬──────────────┬─────────────────┘  ║
║         │          │             │              │                    ║
║         ▼          ▼             ▼              ▼                    ║
║   ┌──────────┐ ┌────────┐ ┌──────────┐  ┌──────────────┐           ║
║   │ 📈 MARKET│ │📰 NEWS │ │ 💼 PORT- │  │ 🖥️ UI        │           ║
║   │   DATA   │ │        │ │  FOLIO   │  │  RENDERER    │           ║
║   │  (2)     │ │  (3)   │ │  (4)     │  │  (6)         │           ║
║   └──────────┘ └────────┘ └──────────┘  └──────────────┘           ║
║                                 │                                    ║
║                                 ▼                                    ║
║                     ┌───────────────────┐                            ║
║                     │  🔍 ANALYSIS (AI) │                            ║
║                     │      (5)          │                            ║
║                     └───────────────────┘                            ║
║                                                                      ║
║   Agent Count: ████████████ 6                                        ║
║   ├── Orchestrator ─────────── 1                                     ║
║   ├── Market Data  ─────────── 1  (yfinance API)                    ║
║   ├── News         ─────────── 1  (RSS feeds)                       ║
║   ├── Portfolio    ─────────── 1  (P&L calculations)                ║
║   ├── Analysis     ─────────── 1  (Claude AI — Anthropic)           ║
║   └── UI Renderer  ─────────── 1  (Rich terminal)                   ║
╚══════════════════════════════════════════════════════════════════════╝

Usage:
    python main.py

Optional:
    Set ANTHROPIC_API_KEY environment variable for AI-powered analysis.
    Edit config.py to customise your watchlist and portfolio holdings.
"""
import asyncio
import logging
import sys

# Configure logging (writes to file, not terminal — avoids corrupting the UI)
logging.basicConfig(
    filename="blp_terminal.log",
    level=logging.WARNING,
    format="%(asctime)s  %(levelname)s  %(name)s  %(message)s",
)

# Ensure the project root is in PYTHONPATH
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def check_dependencies():
    """Verify all required packages are installed."""
    missing = []
    for pkg in ("rich", "yfinance"):
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        print(
            f"\n[BLP<GO] Missing packages: {', '.join(missing)}\n"
            f"Install them with:  pip install {' '.join(missing)}\n"
        )
        sys.exit(1)


def main():
    check_dependencies()

    from agents.orchestrator import OrchestratorAgent

    print(
        "\033[1;36m"
        "\n  ╔══════════════════════════════════════════════╗"
        "\n  ║        B L O O M B E R G  T E R M I N A L   ║"
        "\n  ║                 BLP<GO                        ║"
        "\n  ║     Real-time Market Data + AI Analysis      ║"
        "\n  ╚══════════════════════════════════════════════╝"
        "\n\033[0m"
        "\n  Loading market data...  (Press Ctrl+C to exit)"
        "\n"
    )

    asyncio.run(OrchestratorAgent().run())


if __name__ == "__main__":
    main()
