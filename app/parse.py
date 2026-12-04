from __future__ import annotations

import csv
import time
from dataclasses import dataclass
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://quotes.toscrape.com/"
REQUEST_DELAY = 0.5


@dataclass
class Quote:
    text: str
    author: str
    tags: list[str]


@dataclass
class AuthorBio:
    name: str
    birth_date: str
    birth_location: str
    description: str


def fetch_soup(
    session: requests.Session,
    url: str,
    delay: float = REQUEST_DELAY,
) -> BeautifulSoup:
    """Fetch a page politely and return a BeautifulSoup object."""
    if delay > 0:
        time.sleep(delay)
    response = session.get(url, timeout=15)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def parse_quotes_page(
    soup: BeautifulSoup,
    page_url: str,
) -> tuple[list[tuple[Quote, str | None]], str | None]:
    """Parse quotes and optional author URLs from a page plus next link."""
    parsed_items: list[tuple[Quote, str | None]] = []

    for quote_div in soup.select("div.quote"):
        text_el = quote_div.select_one("span.text")
        author_el = quote_div.select_one("small.author")
        if not text_el or not author_el:
            continue

        text = text_el.get_text(strip=True)
        author = author_el.get_text(strip=True)
        tags = [
            tag.get_text(strip=True)
            for tag in quote_div.select("div.tags a.tag")
        ]
        about_el = quote_div.select_one("span a[href*='/author/']")
        author_url = (
            urljoin(page_url, about_el["href"])
            if about_el and about_el.get("href")
            else None
        )
        quote = Quote(text=text, author=author, tags=tags)
        parsed_items.append((quote, author_url))

    next_el = soup.select_one("li.next a")
    next_url = (
        urljoin(page_url, next_el["href"])
        if next_el and next_el.get("href")
        else None
    )
    return parsed_items, next_url


def scrape_all_quotes(
    session: requests.Session,
    start_url: str = BASE_URL,
    delay: float = REQUEST_DELAY,
) -> list[tuple[Quote, str | None]]:
    """Collect quotes across all paginated pages."""
    all_items: list[tuple[Quote, str | None]] = []
    current_url: str | None = start_url

    while current_url:
        soup = fetch_soup(session, current_url, delay=delay)
        page_items, current_url = parse_quotes_page(soup, current_url)
        all_items.extend(page_items)

    return all_items


def parse_author_bio(soup: BeautifulSoup, author_name: str) -> AuthorBio:
    """Extract author biography fields from an author detail page."""
    born_date = soup.select_one("span.author-born-date")
    born_loc = soup.select_one("span.author-born-location")
    description = soup.select_one("div.author-description")

    return AuthorBio(
        name=author_name,
        birth_date=born_date.get_text(strip=True) if born_date else "",
        birth_location=born_loc.get_text(strip=True) if born_loc else "",
        description=description.get_text(strip=True) if description else "",
    )


def scrape_author_bios(
    session: requests.Session,
    items: list[tuple[Quote, str | None]],
    delay: float = REQUEST_DELAY,
) -> list[AuthorBio]:
    """Fetch unique author biographies using a URL cache."""
    cache: dict[str, AuthorBio] = {}

    for quote, author_url in items:
        if not author_url or author_url in cache:
            continue
        soup = fetch_soup(session, author_url, delay=delay)
        cache[author_url] = parse_author_bio(soup, quote.author)

    return list(cache.values())


def write_quotes_csv(quotes: list[Quote], output_csv_path: str) -> None:
    """Write quotes in the expected CSV format."""
    with open(output_csv_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["text", "author", "tags"])
        for quote in quotes:
            writer.writerow([quote.text, quote.author, str(quote.tags)])


def write_authors_csv(
    authors: list[AuthorBio],
    output_csv_path: str,
) -> None:
    """Write cached author biographies to a CSV file."""
    with open(output_csv_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            ["author", "birth_date", "birth_location", "description"]
        )
        for author in authors:
            writer.writerow(
                [
                    author.name,
                    author.birth_date,
                    author.birth_location,
                    author.description,
                ]
            )


def main(output_csv_path: str) -> None:
    """Scrape all quotes and write them to output_csv_path."""
    with requests.Session() as session:
        session.headers.update(
            {"User-Agent": "Mozilla/5.0 (compatible; QuotesScraper/1.0)"}
        )
        items = scrape_all_quotes(session, delay=REQUEST_DELAY)
        quotes = [quote for quote, _ in items]
        write_quotes_csv(quotes, output_csv_path)


if __name__ == "__main__":
    main("quotes.csv")
