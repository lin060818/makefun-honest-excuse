"""Print a one-line warning about deploying on Friday.

The joke: Friday deploys do not cancel the weekend, they reschedule it.
"""

LINE = "Deploying on Friday is just scheduling your weekend with extra steps and worse lighting."


def main() -> None:
    """Print the entry line."""
    print(LINE)


if __name__ == "__main__":
    main()
