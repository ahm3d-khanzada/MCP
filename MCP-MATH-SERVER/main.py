from __future__ import annotations
from fastmcp import FastMCP

mcp = FastMCP("arithmetic")


def _as_number(x):
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        return float(x.strip())
    raise TypeError(f"Expected number, got {type(x)}")


@mcp.tool()
def add(x: float, y: float) -> float:
    """Add two numbers."""
    return _as_number(x) + _as_number(y)


@mcp.tool()
def subtract(x: float, y: float) -> float:
    """Subtract two numbers."""
    return _as_number(x) - _as_number(y)


@mcp.tool()
def multiply(x: float, y: float) -> float:
    """Multiply two numbers."""
    return _as_number(x) * _as_number(y)


@mcp.tool()
def divide(x: float, y: float) -> float:
    """Divide two numbers."""
    denominator = _as_number(y)
    if denominator == 0:
        raise ValueError("Cannot divide by zero.")
    return _as_number(x) / denominator


@mcp.tool()
def power(x: float, y: float) -> float:
    """Raise x to the power of y."""
    return _as_number(x) ** _as_number(y)


if __name__ == "__main__":
    mcp.run()
