import csv
from dataclasses import dataclass
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://quotes.toscrape.com/"


@dataclass
class Quote:
    text: str
    author: str
    tags: list[str]


def get_page(url: str) -> BeautifulSoup:
    response = requests.get(url, timeout=10)
    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")


def parse_quotes(soup: BeautifulSoup) -> list[Quote]:
    quotes = []

    for quote in soup.select(".quote"):
        text = quote.select_one(".text").get_text()
        author = quote.select_one(".author").get_text()
        tags = [
            tag.get_text()
            for tag in quote.select(".tag")
        ]

        quotes.append(
            Quote(
                text=text,
                author=author,
                tags=tags,
            )
        )

    return quotes


def get_next_page(
    soup: BeautifulSoup,
    current_url: str,
) -> str | None:
    next_page = soup.select_one("li.next a")

    if next_page is None:
        return None

    return urljoin(current_url, next_page["href"])


def get_all_quotes() -> list[Quote]:
    quotes = []
    url = BASE_URL

    while url:
        soup = get_page(url)
        quotes.extend(parse_quotes(soup))
        url = get_next_page(soup, url)

    return quotes


def write_quotes_to_csv(
    quotes: list[Quote],
    output_csv_path: str,
) -> None:
    with open(
        output_csv_path,
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["text", "author", "tags"])

        for quote in quotes:
            writer.writerow([
                quote.text,
                quote.author,
                quote.tags,
            ])


def main(output_csv_path: str) -> None:
    quotes = get_all_quotes()
    write_quotes_to_csv(quotes, output_csv_path)


if __name__ == "__main__":
    main("quotes.csv")
