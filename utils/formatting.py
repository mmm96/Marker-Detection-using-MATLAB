"""
Number and color formatting helpers for the terminal UI.
"""
from config import COLOR_UP, COLOR_DOWN, COLOR_NEUTRAL


def color_for_change(value: float) -> str:
    """Return Rich color markup string based on positive/negative value."""
    if value > 0:
        return COLOR_UP
    elif value < 0:
        return COLOR_DOWN
    return COLOR_NEUTRAL


def fmt_price(value: float, decimals: int = 2) -> str:
    """Format a price with dollar sign and thousand separators."""
    return f"${value:,.{decimals}f}"


def fmt_change(value: float) -> str:
    """Format an absolute price change with sign and 2 decimal places."""
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:,.2f}"


def fmt_pct(value: float) -> str:
    """Format a percentage change with sign and 2 decimal places."""
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.2f}%"


def fmt_large(value: float) -> str:
    """Format large numbers into human-readable K/M/B/T."""
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1e12:
        return f"{sign}{abs_val/1e12:.2f}T"
    if abs_val >= 1e9:
        return f"{sign}{abs_val/1e9:.2f}B"
    if abs_val >= 1e6:
        return f"{sign}{abs_val/1e6:.2f}M"
    if abs_val >= 1e3:
        return f"{sign}{abs_val/1e3:.1f}K"
    return f"{sign}{abs_val:.2f}"


def arrow(pct_change: float) -> str:
    """Unicode directional arrow for price movement."""
    if pct_change > 0:
        return "▲"
    elif pct_change < 0:
        return "▼"
    return "─"
