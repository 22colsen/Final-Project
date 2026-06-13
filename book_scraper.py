import time
import matplotlib.pyplot as plt
import pandas as pd
import requests
from bs4 import BeautifulSoup
from peewee import CharField, FloatField, Model, SqliteDatabase
'''
Charlie Olsen
IS 303
A02


 *Inputs:
   - Url: "https://books.toscrape.com/"
 *Processes:
   - Fetch/Scrape: HTTP GET requests- request to scrape page w/ sleep.
   - Parse: BeautifulSoup extracts Book Titles, Prices, and Availability.
   - Store: Peewee ORM puts info into the db.
   - Query: Pandas + SQL to do group by commands.
   - Visualize: Make a chart to show to spread of the costs of the books.
 *Outputs:
   - Database File: 'books_data.db'
   - Chart File: 'book_price_distribution.png'
   - Printed Analysis: Summary of scrapped info.
'''

db = SqliteDatabase("books_data.db")


class Book(Model):
    title = CharField(unique=True)  # unique constraint handles duplicates
    price = FloatField()
    availability = CharField()

    class Meta:
        database = db


def fetch_data(base_url, max_pages=2):
    print(f"--- Starting Data Scraping from {base_url} ---")
    scraped_books = []

    for page in range(1, max_pages + 1):
        url = f"{base_url}catalogue/page-{page}.html"
        print(f"Fetching: {url}")

        try:
            response = requests.get(url)
            if response.status_code != 200:
                print(
                    f"Warning: Skipped page {page} due to status code {response.status_code}"
                )
                continue

            soup = BeautifulSoup(response.text, "html.parser")
            book_elements = soup.find_all("article", class_="product_pod")

            for book in book_elements:
                title = book.h3.a["title"]
                price_str = book.find("p", class_="price_color").text
                price = float(price_str.replace("£", "").replace("Â", ""))
                avail = (
                    book.find("p", class_="instock availability").text.strip()
                )

                scraped_books.append(
                    {"title": title, "price": price, "availability": avail}
                )

        except Exception as e:
            print(f"An error occurred while fetching page {page}: {e}")

        if page < max_pages:
            time.sleep(1)

    print(f"Successfully scraped {len(scraped_books)} book items.\n")
    return scraped_books


def store_data(books_list):
    print("--- Starting Database Storage ---")
    db.connect()
    db.create_tables([Book], safe=True)

    inserted_count = 0
    duplicate_count = 0

    for book_data in books_list:
        book_exists = Book.select().where(Book.title == book_data["title"]).exists()
        if not book_exists:
            Book.create(
                title=book_data["title"],
                price=book_data["price"],
                availability=book_data["availability"],
            )
            inserted_count += 1
        else:
            duplicate_count += 1

    db.close()
    print(f"Stored {inserted_count} new records.")
    print(f"Skipped {duplicate_count} duplicate records.\n")


def analyze_data():
    print("--- Starting Data Query & Analysis ---")
    db.connect()

    query = "SELECT title, price, availability FROM book"
    df = pd.read_sql_query(query, db.connection())
    db.close()

    if df.empty:
        print("No data available to analyze.")
        return None

    summary_by_avail = (
        df.groupby("availability")
        .agg(
            average_price=("price", "mean"),
            total_books=("price", "count"),
            max_price=("price", "max"),
            min_price=("price", "min"),
        )
        .reset_index()
    )

    print(f"Line 1 [Total Records]: Total unique books in database: {len(df)}")
    print(
        f"Line 2 [Summary Stats]: Overall Average Book Price: £{df['price'].mean():.2f}"
    )
    print(
        f"Line 3 [Summary Stats]: Price Range: Minimum is £{df['price'].min():.2f}, Maximum is £{df['price'].max():.2f}"
    )
    print("\nLine 4 [Groupby Results by Availability]:")
    for idx, row in summary_by_avail.iterrows():
        print(
            f"   - Status: '{row['availability']}' contains {row['total_books']} books with a mean price of £{row['average_price']:.2f}"
        )
    print("\nLine 5 [Findings Summary]: All books have been scrapped.")

    return df


def visualize_data(df):
    if df is None or df.empty:
        print("Skipping visualization due to lack of data.")
        return

    print("--- Starting Visualization ---")
    plt.figure(figsize=(9, 5))

    plt.hist(
        df["price"], bins=8, color="skyblue", edgecolor="black", alpha=0.7
    )

    # Set Title and Axis Labels
    plt.title("Distribution of Book Prices at Books to Scrape", fontsize=14)
    plt.xlabel("Price (£)", fontsize=11)
    plt.ylabel("Number of Books", fontsize=11)
    plt.grid(axis="y", linestyle="--", alpha=0.7)

    filename = "book_price_distribution.png"
    plt.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Chart successfully generated and saved as '{filename}'.\n")


def main():
    print("=== STARTING CAPSTONE DATA PIPELINE ===\n")
    target_url = "https://books.toscrape.com/"

    scraped_data = fetch_data(target_url, max_pages=2)

    store_data(scraped_data)

    dataframe = analyze_data()

    visualize_data(dataframe)

    print("=== CAPSTONE DATA PIPELINE COMPLETE ===")


if __name__ == "__main__":
    main()