from zlib import crc32

from django import template

register = template.Library()

SPINE_TONES = 10
SPINE_HEIGHTS = ("h-a", "h-b", "h-c", "h-d")


def _stable_hash(value) -> int:
    return crc32(str(value).lower().encode())


@register.filter
def spine_tone(category: str) -> str:
    """Same category, same spine colour, so the shelf reads as grouped by subject."""
    return f"tone-{_stable_hash(category) % SPINE_TONES}"


@register.filter
def spine_height(book_id) -> str:
    return SPINE_HEIGHTS[_stable_hash(book_id) % len(SPINE_HEIGHTS)]


@register.filter
def index_number(value) -> str:
    return f"{int(value):02d}"
