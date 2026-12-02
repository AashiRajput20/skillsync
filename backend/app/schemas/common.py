def clean_str_list(values: list[str]) -> list[str]:
    """Trim whitespace, drop empty items, remove case-insensitive duplicates."""
    seen: set[str] = set()
    cleaned: list[str] = []
    for value in values:
        item = value.strip()
        if item and item.lower() not in seen:
            seen.add(item.lower())
            cleaned.append(item)
    return cleaned