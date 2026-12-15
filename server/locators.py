from playwright.async_api import Page, Locator


def one(page: Page, sel: dict) -> Locator:
    by = sel.get("by", "css")
    if by == "css":
        return page.locator(sel["value"])
    if by == "xpath":
        return page.locator(f"xpath={sel['value']}")
    if by == "text":
        return page.get_by_text(sel["value"], exact=sel.get("exact", False))
    if by == "role":
        return page.get_by_role(sel["role"], name=sel.get("name"))
    if by == "label":
        return page.get_by_label(sel["value"])
    if by == "placeholder":
        return page.get_by_placeholder(sel["value"])
    if by == "testid":
        return page.get_by_test_id(sel["value"])
    raise ValueError(f"Unknown selector type: {by}")


def as_list(sel) -> list:
    return sel if isinstance(sel, list) else [sel]


async def resolve_any(page: Page, sel, timeout=None) -> Locator:
    """Selector list-er prothom je-ta pawa jay seta return kore."""
    options = as_list(sel)
    per_try = timeout if timeout is not None else (5000 if len(options) > 1 else None)
    last = None
    for s in options:
        loc = one(page, s).first
        try:
            await loc.wait_for(state="attached", timeout=per_try)
            return loc
        except Exception as e:
            last = e
    raise last


async def exists(page: Page, sel) -> bool:
    for s in as_list(sel):
        if await one(page, s).count() > 0:
            return True
    return False
