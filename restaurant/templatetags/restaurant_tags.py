from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def turkish_lira(value):
    """Format a numeric value with Turkish separators and the lira symbol."""
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return value
    formatted = f'{amount:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')
    return f'{formatted} ₺'
