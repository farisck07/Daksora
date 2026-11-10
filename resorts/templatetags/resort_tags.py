from django import template

register = template.Library()

@register.filter
def star_range(value):
    """Return range for star rating display."""
    try:
        return range(1, int(float(value)) + 1)
    except (ValueError, TypeError):
        return range(0)

@register.filter
def empty_stars(value):
    try:
        return range(int(float(value)) + 1, 6)
    except (ValueError, TypeError):
        return range(1, 6)

@register.filter
def currency_inr(value):
    try:
        return f'₹{float(value):,.0f}'
    except (ValueError, TypeError):
        return value

@register.filter
def multiply(value, arg):
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.simple_tag
def category_icon(category):
    icons = {
        'luxury': 'fas fa-crown',
        'premium': 'fas fa-gem',
        'budget': 'fas fa-tag',
        'eco': 'fas fa-leaf',
        'heritage': 'fas fa-landmark',
        'wellness': 'fas fa-spa',
        'adventure': 'fas fa-mountain',
    }
    return icons.get(category, 'fas fa-hotel')
