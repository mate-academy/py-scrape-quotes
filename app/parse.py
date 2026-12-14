import csv
from dataclasses import astuple, dataclass, fields
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Tag


BASE_URL = "https://quotes.toscrape.com/"


@dataclass
class Quote:
    text: str
    author: str
    tags: list[str]


@dataclass
class Author:
    name: str
    born_date: str
    born_location: str
    description: str


def get_soup(session: requests.Session, url: str) -> BeautifulSoup:
    response = session.get(url, timeout=10)
    response.raise_for_status()
    return BeautifulSoup(response.content, "html.parser")


def parse_single_quote(quote: Tag) -> Quote:
    return Quote(
        text=quote.select_one(".text").get_text(),
        author=quote.select_one(".author").get_text(),
        tags=[tag.get_text() for tag in quote.select(".tag")],
    )


def parse_author(soup: BeautifulSoup) -> Author:
    return Author(
        name=soup.select_one(".author-title").get_text(strip=True),
        born_date=soup.select_one(".author-born-date").get_text(strip=True),
        born_location=soup.select_one(
            ".author-born-location"
        ).get_text(strip=True),
        description=soup.select_one(
            ".author-description"
        ).get_text(strip=True),
    )


def get_author(
    session: requests.Session, url: str, cache: dict[str, Author]
) -> Author:
    if url not in cache:
        cache[url] = parse_author(get_soup(session, url))
    return cache[url]


def scrape_site(
    session: requests.Session,
) -> tuple[list[Quote], list[Author]]:
    quotes = []
    authors_cache = {}
    url = BASE_URL

    while url:
        soup = get_soup(session, url)
        for quote_tag in soup.select(".quote"):
            quotes.append(parse_single_quote(quote_tag))
            author_link = quote_tag.select_one("a[href^='/author/']")
            get_author(
                session, urljoin(BASE_URL, author_link["href"]), authors_cache
            )
        next_link = soup.select_one("li.next > a")
        url = urljoin(BASE_URL, next_link["href"]) if next_link else None

    return quotes, list(authors_cache.values())


def write_to_csv(rows: list, row_class: type, output_csv_path: str) -> None:
    with open(output_csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([field.name for field in fields(row_class)])
        writer.writerows(astuple(row) for row in rows)


def main(output_csv_path: str, authors_csv_path: str = "authors.csv") -> None:
    with requests.Session() as session:
        quotes, authors = scrape_site(session)
    write_to_csv(quotes, Quote, output_csv_path)
    write_to_csv(authors, Author, authors_csv_path)


if __name__ == "__main__":
    main("quotes.csv")
