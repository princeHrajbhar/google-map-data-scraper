import asyncio
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import quote

from playwright.async_api import Error as PlaywrightError, async_playwright

MISSING = "na"
DETAIL_FIELDS = (
    "name",
    "rating",
    "direction",
    "address",
    "opening_time",
    "phone",
    "coordinate",
    "website",
)
ProgressCallback = Callable[[str, float, str], None]


def output_paths(query: str, data_dir: Path) -> tuple[Path, Path]:
    slug = re.sub(r"[^a-z0-9]+", "_", query.lower()).strip("_") or "maps_search"
    return data_dir / f"{slug}.json", data_dir / f"{slug}_selected.json"


def _write_json_atomic(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(path.name + ".tmp")
    temporary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary_path.replace(path)


def _emit(
    callback: ProgressCallback | None,
    stage: str,
    fraction: float,
    message: str,
) -> None:
    if callback:
        callback(stage, min(max(fraction, 0.0), 1.0), message)


def _empty_detail(name: str = MISSING) -> dict[str, str]:
    record = {field: MISSING for field in DETAIL_FIELDS}
    record["name"] = name or MISSING
    return record


def _coordinates_from_url(url: str) -> str:
    match = re.search(r"!3d(-?\d+(?:\.\d+)?)!4d(-?\d+(?:\.\d+)?)", url)
    return f"{match.group(1)}, {match.group(2)}" if match else MISSING


async def _read_first_text(page, selectors: tuple[str, ...]) -> str:
    for selector in selectors:
        locator = page.locator(selector).first
        try:
            if await locator.count():
                value = (await locator.inner_text(timeout=2500)).strip()
                if value:
                    return value
        except PlaywrightError:
            continue
    return MISSING


async def _read_first_attribute(page, selectors: tuple[str, ...], attribute: str) -> str:
    for selector in selectors:
        locator = page.locator(selector).first
        try:
            if await locator.count():
                value = await locator.get_attribute(attribute, timeout=2500)
                if value and value.strip():
                    return value.strip()
        except PlaywrightError:
            continue
    return MISSING


async def scrape_search_results(
    query: str,
    max_results: int,
    data_dir: Path,
    on_progress: ProgressCallback | None = None,
) -> tuple[list[dict[str, str]], Path]:
    if not query.strip():
        raise ValueError("Enter a search keyword.")
    if max_results < 1:
        raise ValueError("Maximum results must be at least one.")

    results_path, _ = output_paths(query, data_dir)
    search_url = f"https://www.google.com/maps/search/{quote(query.strip())}"
    results: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
            feed = page.locator('div[role="feed"]').first
            await feed.wait_for(state="visible", timeout=30000)

            no_new_rounds = 0
            while len(results) < max_results and no_new_rounds < 3:
                previous_count = len(results)
                cards = feed.locator('div[role="article"]')
                for index in range(await cards.count()):
                    card = cards.nth(index)
                    link = card.locator('a[href*="/maps/place/"]').first
                    if not await link.count():
                        continue
                    url = await link.get_attribute("href")
                    if not url or url in seen_urls:
                        continue
                    name = (await link.get_attribute("aria-label") or "").strip()
                    if not name:
                        name = (await link.inner_text()).strip().splitlines()[0]
                    if not name:
                        continue

                    seen_urls.add(url)
                    results.append({"name": name, "url": url})
                    _emit(
                        on_progress,
                        "search",
                        0.35 * min(len(results) / max_results, 0.98),
                        f"Found {len(results)} places; searching up to {max_results}.",
                    )
                    if len(results) >= max_results:
                        break

                if len(results) == previous_count:
                    no_new_rounds += 1
                else:
                    no_new_rounds = 0

                if len(results) < max_results and no_new_rounds < 3:
                    await feed.evaluate("element => { element.scrollTop = element.scrollHeight; }")
                    await page.wait_for_timeout(900)
        finally:
            await browser.close()

    if not results:
        raise RuntimeError("Google Maps returned no place cards for this search.")

    payload = {
        "query": query.strip(),
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "result_count": len(results),
        "results": results,
    }
    _write_json_atomic(results_path, payload)
    _emit(on_progress, "search", 0.35, f"Search complete: {len(results)} places.")
    return results, results_path


async def _scrape_one_detail(
    context,
    source: dict[str, str],
) -> tuple[dict[str, str], str | None]:
    url = source["url"]
    name_hint = source.get("name", MISSING)
    record = _empty_detail(name_hint)
    page = await context.new_page()
    last_error: str | None = None

    try:
        for attempt in range(1, 4):
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=45000)
                main = page.locator('div[role="main"]').first
                await main.wait_for(state="visible", timeout=20000)

                name = await _read_first_text(
                    page,
                    ('div[role="main"] h1.DUwDvf', 'div[role="main"] h1'),
                )
                rating_label = await _read_first_attribute(
                    page,
                    (
                        'div[role="main"] .F7nice [role="img"][aria-label*="stars"]',
                        'div[role="main"] [role="img"][aria-label*="stars"]',
                    ),
                    "aria-label",
                )
                rating_text = await _read_first_text(
                    page,
                    ('div[role="main"] .F7nice [aria-hidden="true"]',),
                )
                address = await _read_first_text(
                    page,
                    (
                        'div[role="main"] [data-item-id="address"] .Io6YTe',
                        'div[role="main"] button[aria-label^="Address:"] .Io6YTe',
                        'div[role="main"] .AeaXub .Io6YTe',
                    ),
                )
                phone = await _read_first_text(
                    page,
                    (
                        'div[role="main"] [data-item-id^="phone:tel:"] .Io6YTe',
                        'div[role="main"] button[aria-label^="Phone:"] .Io6YTe',
                        'div[role="main"] a[href^="tel:"]',
                    ),
                )
                if phone == MISSING:
                    phone_values = await page.locator(
                        'div[role="main"] .AeaXub .Io6YTe'
                    ).all_inner_texts()
                    phone = next(
                        (
                            value.strip()
                            for value in phone_values
                            if re.fullmatch(r"\+?[\d\s().-]{8,}", value.strip())
                            and len(re.sub(r"\D", "", value)) >= 8
                        ),
                        MISSING,
                    )

                opening_time = await _read_first_text(
                    page,
                    (
                        'div[role="main"] [jsaction*="openhours"] .MkV9 .o0Svhf',
                        'div[role="main"] [jsaction*="openhours"] .MkV9',
                        'div[role="main"] [jsaction*="openhours"]',
                    ),
                )
                if opening_time != MISSING:
                    opening_time = opening_time.replace("\ufffd", " - ")
                    opening_time = re.sub(r"[\ue000-\uf8ff]", "", opening_time)
                    opening_time = re.sub(r"\s+", " ", opening_time).strip() or MISSING
                website = await _read_first_attribute(
                    page,
                    (
                        'div[role="main"] a[data-item-id="authority"]',
                        'div[role="main"] a[aria-label^="Website"]',
                    ),
                    "href",
                )

                coordinate = _coordinates_from_url(url)
                if coordinate == MISSING:
                    coordinate = _coordinates_from_url(page.url)
                if name != MISSING:
                    record["name"] = name
                rating_match = re.search(
                    r"\b([0-5](?:\.\d+)?)\s*stars?\b",
                    rating_label,
                    re.I,
                )
                if not rating_match:
                    rating_match = re.search(r"\b([0-5](?:\.\d+)?)\b", rating_text)
                record["rating"] = rating_match.group(1) if rating_match else MISSING
                record["address"] = address
                record["opening_time"] = opening_time
                record["phone"] = phone
                record["coordinate"] = coordinate
                record["website"] = website
                destination = coordinate if coordinate != MISSING else (
                    address if address != MISSING else record["name"]
                )
                if destination != MISSING:
                    record["direction"] = (
                        "https://www.google.com/maps/dir/?api=1&destination="
                        + quote(destination, safe="")
                    )
                last_error = None
                break
            except PlaywrightError as error:
                last_error = str(error)
                if attempt < 3:
                    await page.wait_for_timeout(1000 * attempt)
    finally:
        await page.close()

    return record, last_error


async def scrape_place_details(
    results: list[dict[str, str]],
    concurrency: int,
    data_dir: Path,
    query: str,
    on_progress: ProgressCallback | None = None,
) -> tuple[list[dict[str, str]], Path, list[str]]:
    if not results:
        raise ValueError("Search results are empty; run the search stage first.")
    concurrency = max(1, min(concurrency, 5))
    _, details_path = output_paths(query, data_dir)
    records = [_empty_detail(item.get("name", MISSING)) for item in results]
    errors: list[str] = []
    lock = asyncio.Lock()
    completed = 0
    _write_json_atomic(details_path, records)

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context()
        semaphore = asyncio.Semaphore(concurrency)

        async def worker(index: int, source: dict[str, str]) -> None:
            nonlocal completed
            async with semaphore:
                try:
                    record, error = await _scrape_one_detail(context, source)
                except PlaywrightError as error:
                    record = _empty_detail(source.get("name", MISSING))
                    errors.append(f"{source.get('name', source['url'])}: {error}")
                else:
                    if error:
                        errors.append(f"{source.get('name', source['url'])}: {error}")

                async with lock:
                    records[index] = record
                    completed += 1
                    _write_json_atomic(details_path, records)
                    _emit(
                        on_progress,
                        "details",
                        0.35 + 0.65 * (completed / len(results)),
                        f"Enriched {completed} of {len(results)} places.",
                    )

        try:
            await asyncio.gather(*(worker(index, item) for index, item in enumerate(results)))
        finally:
            await context.close()
            await browser.close()

    return records, details_path, errors


async def run_scrape_workflow(
    query: str,
    max_results: int,
    concurrency: int,
    data_dir: Path,
    on_progress: ProgressCallback | None = None,
) -> dict[str, object]:
    results, results_path = await scrape_search_results(
        query,
        max_results,
        data_dir,
        on_progress,
    )
    details, details_path, errors = await scrape_place_details(
        results,
        concurrency,
        data_dir,
        query,
        on_progress,
    )
    return {
        "results": results,
        "details": details,
        "results_path": results_path,
        "details_path": details_path,
        "errors": errors,
    }
