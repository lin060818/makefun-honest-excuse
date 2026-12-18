"""One line about the fridge at midnight, pickles as witnesses."""

import os

LINE = (
    "At midnight I opened the fridge for water, ate one cold dumpling "
    "standing up, and closed it gently, like the pickles hadn't seen a thing."
)


def main() -> None:
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.txt", "w", encoding="utf-8") as f:
        f.write(LINE + "\n")
    print(LINE)


if __name__ == "__main__":
    main()
