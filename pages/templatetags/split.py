from django import template

register = template.Library()


@register.filter(name="split")
def split(value, delimiter):
    """
    Разделяет строку по разделителю и возвращает список.
    """
    if isinstance(value, str) and delimiter:
        return value.split(delimiter)
    return []
