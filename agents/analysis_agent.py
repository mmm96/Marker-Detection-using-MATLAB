"""
Agent 5 — Analysis Agent
Uses Claude API (tool-use pattern) to generate plain-English market summaries
for laymen. Implements a cache to avoid expensive repeated LLM calls.

Architecture inspired by yorkeccak/finance (tool-based AI architecture):
Claude uses defined tools to query market data and news, then synthesizes
a layman-friendly summary via structured output.
"""
import time
import logging
from typing import Optional

import anthropic

from config import ANTHROPIC_API_KEY, ANALYSIS_CACHE_TTL, ANALYSIS_MODEL
from models import MarketSnapshot, Portfolio

log = logging.getLogger(__name__)


# ── Tool definitions (yorkeccak/finance style tool-based pattern) ──────────
ANALYSIS_TOOLS = [
    {
        "name": "get_market_summary",
        "description": (
            "Get a structured summary of current market conditions including "
            "index performance, top movers, and overall market sentiment."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "focus_area": {
                    "type": "string",
                    "enum": ["overall", "tech", "energy", "financials", "all"],
                    "description": "Which market sector to focus the summary on.",
                }
            },
            "required": ["focus_area"],
        },
    },
    {
        "name": "get_portfolio_health",
        "description": "Get a plain-English assessment of portfolio performance and risk.",
        "input_schema": {
            "type": "object",
            "properties": {
                "include_advice": {
                    "type": "boolean",
                    "description": "Whether to include simple actionable layman advice.",
                }
            },
            "required": ["include_advice"],
        },
    },
]


class AnalysisAgent:
    """
    Agent 5 — Analysis (AI)
    Responsibilities: call Claude API with market context + portfolio data,
    return a 2-3 sentence plain-English explanation for laymen.
    Falls back to a template string if API key is missing or call fails.
    """

    def __init__(self):
        self._cache: str = ""
        self._cache_ts: float = 0.0
        self._client: Optional[anthropic.Anthropic] = None

        if ANTHROPIC_API_KEY:
            self._client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        else:
            log.warning(
                "ANTHROPIC_API_KEY not set — AnalysisAgent will use template fallback."
            )

    # ── Tool: explain_market ───────────────────────────────────────────────
    def explain(
        self,
        snapshot: MarketSnapshot,
        portfolio: Portfolio,
        force: bool = False,
    ) -> str:
        """
        Main tool exposed to the Orchestrator.
        Returns a layman-friendly market + portfolio explanation.
        Caches result for ANALYSIS_CACHE_TTL seconds.
        """
        now = time.time()
        if not force and self._cache and (now - self._cache_ts) < ANALYSIS_CACHE_TTL:
            return self._cache

        result = self._generate_explanation(snapshot, portfolio)
        self._cache = result
        self._cache_ts = now
        return result

    # ── Internal ───────────────────────────────────────────────────────────
    def _generate_explanation(
        self, snapshot: MarketSnapshot, portfolio: Portfolio
    ) -> str:
        if not self._client:
            return self._template_fallback(snapshot, portfolio)

        # Build context payload for Claude
        market_ctx = self._build_market_context(snapshot)
        portfolio_ctx = self._build_portfolio_context(portfolio)
        tool_results = self._build_tool_results(snapshot, portfolio)

        system_prompt = (
            "You are a friendly financial guide for people who are NOT finance experts. "
            "Your job is to explain what's happening in the markets in simple, everyday language "
            "— like you're talking to a friend who has never studied finance. "
            "Avoid jargon. When you must use a financial term, immediately explain it in parentheses. "
            "Keep your response to 2-4 clear sentences. Be encouraging and balanced in tone."
        )

        messages = [
            {
                "role": "user",
                "content": (
                    f"Here is today's market data:\n{market_ctx}\n\n"
                    f"And here is my portfolio:\n{portfolio_ctx}\n\n"
                    "Please give me a simple plain-English summary of what's happening "
                    "and what it means for my investments. No financial jargon please."
                ),
            },
            # Pre-populate tool results inline (tool-based pattern from yorkeccak/finance)
            {
                "role": "assistant",
                "content": tool_results,
            },
            {
                "role": "user",
                "content": "Great, now give me the plain-English summary based on that data.",
            },
        ]

        try:
            response = self._client.messages.create(
                model=ANALYSIS_MODEL,
                max_tokens=512,
                system=system_prompt,
                messages=messages,
            )
            text_blocks = [b.text for b in response.content if b.type == "text"]
            return " ".join(text_blocks).strip() or self._template_fallback(
                snapshot, portfolio
            )

        except anthropic.AuthenticationError:
            log.error("Invalid Anthropic API key.")
            return self._template_fallback(snapshot, portfolio)
        except anthropic.RateLimitError:
            log.warning("Anthropic rate limit hit — using fallback.")
            return self._template_fallback(snapshot, portfolio)
        except Exception as exc:
            log.error("AnalysisAgent error: %s", exc)
            return self._template_fallback(snapshot, portfolio)

    # ── Context builders ───────────────────────────────────────────────────
    @staticmethod
    def _build_market_context(snapshot: MarketSnapshot) -> str:
        lines = []
        for idx in snapshot.indices:
            direction = "up" if idx.pct_change > 0 else "down"
            lines.append(f"- {idx.name}: {idx.value:,.1f} ({direction} {abs(idx.pct_change):.1f}%)")
        top_movers = sorted(snapshot.watchlist, key=lambda q: abs(q.pct_change), reverse=True)[:3]
        for q in top_movers:
            direction = "▲" if q.pct_change > 0 else "▼"
            lines.append(f"- {q.symbol}: ${q.price:.2f} {direction}{abs(q.pct_change):.1f}%")
        return "\n".join(lines) if lines else "Market data unavailable."

    @staticmethod
    def _build_portfolio_context(portfolio: Portfolio) -> str:
        if not portfolio.positions:
            return "No portfolio positions configured."
        lines = []
        for p in portfolio.positions:
            direction = "up" if p.pct_return > 0 else "down"
            lines.append(
                f"- {p.symbol}: {direction} {abs(p.pct_return):.1f}% "
                f"(P&L: ${p.pnl:+,.0f})"
            )
        lines.append(
            f"Total portfolio: ${portfolio.total_value:,.0f} "
            f"({portfolio.total_pct_return:+.1f}%)"
        )
        return "\n".join(lines)

    @staticmethod
    def _build_tool_results(snapshot: MarketSnapshot, portfolio: Portfolio) -> str:
        """
        Simulate tool call results inline — mirrors the yorkeccak/finance
        tool-based architecture where AI uses structured tool responses.
        """
        best = max(snapshot.watchlist, key=lambda q: q.pct_change, default=None)
        worst = min(snapshot.watchlist, key=lambda q: q.pct_change, default=None)
        sp500 = next((i for i in snapshot.indices if "500" in i.name), None)
        sentiment = "bullish (optimistic)" if (sp500 and sp500.pct_change > 0) else "bearish (cautious)"

        market_tool_result = (
            f"Market summary: Overall sentiment is {sentiment}. "
            f"Best performer: {best.symbol if best else 'N/A'} "
            f"({best.pct_change:+.1f}% if best else ''), "
            f"Worst: {worst.symbol if worst else 'N/A'} "
            f"({worst.pct_change:+.1f}% if worst else '')."
        )
        portfolio_tool_result = (
            f"Portfolio health: Total return {portfolio.total_pct_return:+.1f}%, "
            f"overall status: {portfolio.overall_sentiment}."
        )

        return f"[Tool: get_market_summary] {market_tool_result}\n[Tool: get_portfolio_health] {portfolio_tool_result}"

    # ── Template fallback (no API key needed) ─────────────────────────────
    @staticmethod
    def _template_fallback(snapshot: MarketSnapshot, portfolio: Portfolio) -> str:
        """Rule-based plain-English summary used when Claude API is unavailable."""
        sp500 = next((i for i in snapshot.indices if "500" in i.name), None)
        if sp500:
            if sp500.pct_change > 1:
                market_str = "The stock market is having a great day — most stocks are rising."
            elif sp500.pct_change > 0:
                market_str = "The stock market is up slightly today — a modest gain overall."
            elif sp500.pct_change > -1:
                market_str = "The stock market is slightly down today — minor losses across the board."
            else:
                market_str = "The stock market is having a rough day — most stocks are falling."
        else:
            market_str = "Market data is loading — check back shortly."

        if portfolio.positions:
            r = portfolio.total_pct_return
            if r > 10:
                port_str = f"Your portfolio is doing very well, up {r:.1f}% overall."
            elif r > 0:
                port_str = f"Your portfolio is up {r:.1f}% — you're in positive territory."
            elif r > -5:
                port_str = f"Your portfolio is down slightly ({r:.1f}%) — within normal daily swings."
            else:
                port_str = f"Your portfolio is down {abs(r):.1f}% — consider reviewing your holdings."
        else:
            port_str = "Add your holdings in config.py to see personalized portfolio analysis."

        return f"{market_str} {port_str} Set ANTHROPIC_API_KEY for AI-powered detailed analysis."
