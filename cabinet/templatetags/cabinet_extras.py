from urllib.parse import urlparse
from django import template
register = template.Library()

@register.filter
def is_http_url(value):
    parsed = urlparse(str(value or ""))
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
