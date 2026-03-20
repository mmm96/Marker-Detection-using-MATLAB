"""
Agent 6 — UI Renderer
Builds and updates the Bloomberg-style Rich terminal layout.
All display logic lives here; no data-fetching, pure presentation.

Layout (mimics LAUNCHPAD<GO):
┌─────────────────────────────────────────────────────────────────────┐
│  BLOOMBERG TERMINAL  |  BLP<GO  |  <timestamp>  |  [Q]uit           │
├──────────────────┬──────────────────┬────────────────────────────────┤
│  MARKET OVERVIEW │  TOP MOVERS / FX │  NEWS FEED                     │
├──────────────────┴──────────────────┴────────────────────────────────┤
│  MY PORTFOLIO                                                         │
├─────────────────────────────────────────────────────────────────────┤
│  💡 WHAT DOES THIS MEAN FOR ME?  (AI Analysis)                       │
└─────────────────────────────────────────────────────────────────────┘
"""
from datetime import datetime, timezone
from typing import Optional

from rich import box
from rich.columns import Columns
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from config import (
    TERMINAL_TITLE, COLOR_UP, COLOR_DOWN, COLOR_NEUTRAL,
    COLOR_ACCENT, COLOR_DIM,
)
from models import MarketSnapshot, Portfolio, NewsItem
from utils.formatting import fmt_price, fmt_change, fmt_pct, fmt_large, arrow, color_for_change


# ── Layman glossary tooltips ──────────────────────────────────────────────
GLOSSARY = {
    "P&L":   "P&L (Profit & Loss — how much you've made or lost)",
    "VIX":   "VIX (Fear Index — higher = more uncertainty in markets)",
    "YTD":   "YTD (Year-to-Date — since January 1st)",
    "bps":   "bps (basis points — 1 bps = 0.01%)",
    "NAV":   "NAV (Net Asset Value — total worth of your holdings)",
}


def _style(value: float, text: str) -> Text:
    """Rich Text object with green/red/yellow coloring."""
    t = Text(text)
    t.stylize(color_for_change(value))
    return t


class UIRenderer:
    """
    Agent 6 — UI Renderer
    Responsibilities: compose Rich layout, update live display.
    """

    def __init__(self):
        self._console = Console()
        self._live: Optional[Live] = None

    def start(self) -> Live:
        """Create and start the Live display context. Call once at startup."""
        layout = self._make_skeleton()
        self._live = Live(
            layout,
            console=self._console,
            refresh_per_second=1,
            screen=True,
        )
        self._live.start()
        return self._live

    def stop(self):
        if self._live:
            self._live.stop()

    # ── Tool: render ──────────────────────────────────────────────────────
    def render(
        self,
        snapshot: MarketSnapshot,
        portfolio: Portfolio,
        news: list[NewsItem],
        analysis: str,
    ):
        """
        Main tool exposed to the Orchestrator.
        Rebuilds the full layout from fresh data and pushes it to the Live display.
        """
        if not self._live:
            return

        layout = self._build_layout(snapshot, portfolio, news, analysis)
        self._live.update(layout)

    # ── Layout skeleton ───────────────────────────────────────────────────
    @staticmethod
    def _make_skeleton() -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="top_row", size=18),
            Layout(name="portfolio", size=12),
            Layout(name="analysis", size=6),
            Layout(name="footer", size=1),
        )
        layout["top_row"].split_row(
            Layout(name="market_overview"),
            Layout(name="movers_fx"),
            Layout(name="news"),
        )
        return layout

    # ── Full layout build ─────────────────────────────────────────────────
    def _build_layout(
        self,
        snapshot: MarketSnapshot,
        portfolio: Portfolio,
        news: list[NewsItem],
        analysis: str,
    ) -> Layout:
        layout = self._make_skeleton()

        ts = snapshot.timestamp.astimezone().strftime("%d-%b-%Y  %H:%M:%S %Z")
        status = "LIVE" if snapshot.is_market_open else "CLOSED"
        status_color = "green" if snapshot.is_market_open else "red"

        layout["header"].update(
            Panel(
                Text.assemble(
                    (f"  {TERMINAL_TITLE}", "bold bright_white"),
                    "    |    ",
                    (ts, "dim white"),
                    "    |    Market: ",
                    (status, status_color),
                    "    |    [dim]Press Ctrl+C to exit[/dim]",
                ),
                style="on grey11",
                border_style="bright_cyan",
                box=box.HORIZONTALS,
            )
        )

        layout["market_overview"].update(self._panel_market_overview(snapshot))
        layout["movers_fx"].update(self._panel_movers_fx(snapshot))
        layout["news"].update(self._panel_news(news))
        layout["portfolio"].update(self._panel_portfolio(portfolio))
        layout["analysis"].update(self._panel_analysis(analysis))
        layout["footer"].update(
            Text(
                "  🟢 = Price Up   🔴 = Price Down   ⚪ = Unchanged   "
                "| P&L = Profit & Loss  | All prices in USD",
                style=COLOR_DIM,
            )
        )

        return layout

    # ── Panel: Market Overview ─────────────────────────────────────────────
    @staticmethod
    def _panel_market_overview(snapshot: MarketSnapshot) -> Panel:
        table = Table(
            show_header=False,
            box=None,
            padding=(0, 1),
            expand=True,
        )
        table.add_column("name", style="bold white", no_wrap=True)
        table.add_column("value", justify="right")
        table.add_column("chg", justify="right")

        # Indices
        for idx in snapshot.indices:
            color = color_for_change(idx.pct_change)
            ar = arrow(idx.pct_change)
            table.add_row(
                idx.name,
                f"[{color}]{idx.value:>10,.1f}[/{color}]",
                f"[{color}]{ar}{abs(idx.pct_change):.2f}%[/{color}]",
            )

        table.add_row("", "", "")

        # Commodities
        for c in snapshot.commodities:
            color = color_for_change(c.pct_change)
            ar = arrow(c.pct_change)
            table.add_row(
                c.name,
                f"[{color}]${c.price:>10,.2f}[/{color}]",
                f"[{color}]{ar}{abs(c.pct_change):.2f}%[/{color}]",
            )

        # Crypto
        for cr in snapshot.crypto:
            color = color_for_change(cr.pct_change)
            ar = arrow(cr.pct_change)
            table.add_row(
                cr.symbol,
                f"[{color}]${cr.price:>10,.0f}[/{color}]",
                f"[{color}]{ar}{abs(cr.pct_change):.2f}%[/{color}]",
            )

        return Panel(
            table,
            title="[bold bright_cyan]MARKET OVERVIEW[/bold bright_cyan]",
            border_style="grey50",
            box=box.SIMPLE_HEAD,
        )

    # ── Panel: Top Movers + FX ────────────────────────────────────────────
    @staticmethod
    def _panel_movers_fx(snapshot: MarketSnapshot) -> Panel:
        content = Table(show_header=False, box=None, padding=(0, 1), expand=True)
        content.add_column("sec", style="bold white", no_wrap=True)
        content.add_column("val", justify="right")
        content.add_column("chg", justify="right")

        # Top movers (by absolute % change)
        movers = sorted(snapshot.watchlist, key=lambda q: abs(q.pct_change), reverse=True)[:6]
        content.add_row("[bold bright_cyan]TOP MOVERS[/bold bright_cyan]", "", "")
        for q in movers:
            color = color_for_change(q.pct_change)
            ar = arrow(q.pct_change)
            content.add_row(
                q.symbol,
                f"[{color}]${q.price:>8,.2f}[/{color}]",
                f"[{color}]{ar}{abs(q.pct_change):.2f}%[/{color}]",
            )

        content.add_row("", "", "")
        content.add_row("[bold bright_cyan]FX RATES[/bold bright_cyan]", "", "")
        for fx in snapshot.fx_rates:
            color = color_for_change(fx.pct_change)
            ar = arrow(fx.pct_change)
            content.add_row(
                fx.pair,
                f"[{color}]{fx.rate:.4f}[/{color}]",
                f"[{color}]{ar}{abs(fx.pct_change):.2f}%[/{color}]",
            )

        return Panel(
            content,
            title="[bold bright_cyan]EQUITIES & FX[/bold bright_cyan]",
            border_style="grey50",
            box=box.SIMPLE_HEAD,
        )

    # ── Panel: News Feed ─────────────────────────────────────────────────
    @staticmethod
    def _panel_news(news: list[NewsItem]) -> Panel:
        lines = Text()
        if not news:
            lines.append("  Loading news...", style=COLOR_DIM)
        else:
            for item in news:
                # Headline
                lines.append(f"  {item.short_headline()}\n", style="bold white")
                # Source + time
                pub_str = ""
                if item.published:
                    try:
                        pub_str = item.published.astimezone().strftime("%H:%M")
                    except Exception:
                        pass
                src_line = f"  [{item.source}"
                if pub_str:
                    src_line += f"  {pub_str}"
                src_line += "]\n"
                lines.append(src_line, style=COLOR_DIM)
                # Layman summary (if available)
                if item.layman_summary:
                    lines.append(f"  ► {item.layman_summary[:80]}\n", style="dim italic")
                lines.append("\n")

        return Panel(
            lines,
            title="[bold bright_cyan]NEWS FEED[/bold bright_cyan]",
            border_style="grey50",
            box=box.SIMPLE_HEAD,
        )

    # ── Panel: Portfolio ──────────────────────────────────────────────────
    @staticmethod
    def _panel_portfolio(portfolio: Portfolio) -> Panel:
        table = Table(
            box=box.SIMPLE_HEAD,
            show_header=True,
            header_style="bold bright_cyan",
            expand=True,
            padding=(0, 1),
        )
        table.add_column("Symbol",       style="bold white",  width=8)
        table.add_column("Shares",       justify="right",     width=8)
        table.add_column("Avg Cost",     justify="right",     width=10)
        table.add_column("Price",        justify="right",     width=10)
        table.add_column("Mkt Value",    justify="right",     width=12)
        table.add_column("P&L ($ / %)",  justify="right",     width=18)
        table.add_column("Feel",         justify="center",    width=6)

        for p in portfolio.positions:
            color = color_for_change(p.pnl)
            pnl_str = f"[{color}]{fmt_change(p.pnl)} / {fmt_pct(p.pct_return)}[/{color}]"

            table.add_row(
                p.symbol,
                f"{p.shares:,.0f}",
                fmt_price(p.avg_cost),
                fmt_price(p.current_price) if p.current_price else "[dim]—[/dim]",
                fmt_price(p.market_value) if p.current_price else "[dim]—[/dim]",
                pnl_str,
                p.sentiment,
            )

        # Totals row
        if portfolio.positions:
            total_color = color_for_change(portfolio.total_pnl)
            table.add_row(
                "[bold]TOTAL[/bold]",
                "",
                "",
                "",
                f"[bold]{fmt_price(portfolio.total_value)}[/bold]",
                f"[{total_color}][bold]{fmt_change(portfolio.total_pnl)} / "
                f"{fmt_pct(portfolio.total_pct_return)}[/bold][/{total_color}]",
                portfolio.overall_sentiment.split()[0],
            )

        title = (
            "[bold bright_cyan]MY PORTFOLIO[/bold bright_cyan]  "
            "[dim](P&L = Profit & Loss — how much you've made or lost)[/dim]"
        )
        return Panel(table, title=title, border_style="grey50", box=box.SIMPLE_HEAD)

    # ── Panel: AI Analysis ────────────────────────────────────────────────
    @staticmethod
    def _panel_analysis(analysis: str) -> Panel:
        text = Text()
        text.append("  💡  ", style="bold yellow")
        text.append(analysis, style="white")

        title = (
            "[bold bright_cyan]WHAT DOES THIS MEAN FOR ME?[/bold bright_cyan]  "
            "[dim](AI-powered plain-English summary)[/dim]"
        )
        return Panel(text, title=title, border_style="yellow", box=box.SIMPLE_HEAD)
