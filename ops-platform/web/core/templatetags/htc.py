from django import template

register = template.Library()


@register.filter
def vnd(x):
    """1234567 -> '1.234.567' (kiểu Việt Nam)."""
    try:
        return f"{int(x or 0):,}".replace(",", ".")
    except (TypeError, ValueError):
        return x
