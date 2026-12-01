import csv
from dataclasses import dataclass, fields, astuple
import requests
from bs4 import BeautifulSoup, Tag
from urllib.parse import urljoin


BASE_URL = "https://quotes.toscrape.com/"


@dataclass
class Quote:
    text: str
    author: str
    tags: list[str]


QUOTES_FIELDS = [field.name for field in fields(Quote)]


def parse_single_quote(quote: Tag) -> Quote:
    return (Quote(
        text=quote.select_one(".text").text,
        author=quote.select_one(".author").text,
        tags=[tag.text for tag in quote.select(".tag")],
    ))


def get_single_page_quotes(page_soup: Tag) -> list[Quote]:
    quotes = page_soup.select(".quote")
    return [parse_single_quote(quote) for quote in quotes]


def get_page_quotes() -> list[Quote]:
    text = requests.get(BASE_URL).content
    page_soup = BeautifulSoup(text, "html.parser")

    all_quotes = get_single_page_quotes(page_soup)

    while True:
        next_link = page_soup.select_one(".next a")
        next_page = next_link.get("href") if next_link else None

        if not next_page:
            break

        text = requests.get(urljoin(BASE_URL, next_page)).content
        page_soup = BeautifulSoup(text, "html.parser")
        all_quotes.extend(get_single_page_quotes(page_soup))
    return all_quotes


def write_products_to_csv(path: str, quotes: list[Quote]) -> None:
    with open(path, "w") as f:
        writer = csv.writer(f)
        writer.writerow(QUOTES_FIELDS)
        writer.writerows([astuple(quote) for quote in quotes])


def main(output_csv_path: str) -> None:
    write_products_to_csv(output_csv_path, get_page_quotes())


if __name__ == "__main__":
    main("quotes.csv")
