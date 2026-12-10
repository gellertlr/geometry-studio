"""Number formatting and parsing. South African papers use a decimal comma."""

DEFAULT_SEPARATOR = ","


def format_number(value: float, decimals: int = 1, separator: str = DEFAULT_SEPARATOR) -> str:
    """Format with at most `decimals` places, dropping trailing zeros: 7.50 -> "7,5"."""
    text = f"{value:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text == "-0":
        text = "0"
    return text.replace(".", separator)


def format_length(
    millimetres: float, separator: str = DEFAULT_SEPARATOR, whole: bool = False
) -> str:
    """A measured length as it is written on a diagram, in centimetres."""
    return f"{format_number(millimetres / 10, 0 if whole else 1, separator)} cm"


def format_angle(degrees: float, separator: str = DEFAULT_SEPARATOR, whole: bool = False) -> str:
    """A measured angle as it is written on a diagram."""
    return f"{format_number(degrees, 0 if whole else 1, separator)}°"


def parse_number(text: str) -> float:
    """Read a number written with either a decimal comma or a decimal point."""
    return float(text.strip().replace(",", "."))
