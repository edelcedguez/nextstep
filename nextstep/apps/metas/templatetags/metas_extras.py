# apps/metas/templatetags/metas_extras.py
from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Obtener un valor de un diccionario por su clave"""
    if dictionary is None:
        return 0
    return dictionary.get(key, 0)

@register.filter
def multiply(value, arg):
    """Multiplica un valor por un argumento"""
    try:
        return int(value) * int(arg)
    except (ValueError, TypeError):
        return 0