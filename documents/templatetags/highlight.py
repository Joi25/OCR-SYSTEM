from django import template
from django.utils.safestring import mark_safe
import re

register = template.Library()

@register.filter
def highlight(text, term):
    if not term:
        return text
    # Find all case-insensitive matches of the search term
    pattern = re.compile(re.escape(term), re.IGNORECASE)
    highlighted_text = pattern.sub(lambda m: f"<mark>{m.group(0)}</mark>", text)
    # Mark the string as safe so Django renders <mark> as HTML
    return mark_safe(highlighted_text)
