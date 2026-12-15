"""Print one reusable spreadsheet formula, with a worked example you can check."""

ENTRY = """Count distinct paid customers (Sheets / Excel 365), paste as-is:
=COUNTA(UNIQUE(FILTER(A2:A100,B2:B100="Paid")))

Example (A=customer, B=status):
Ana Paid | Ben Paid | Ana Paid | Cy Open | Dee Paid
-> FILTER keeps Ana, Ben, Ana, Dee; UNIQUE drops the repeat; result: 3

Use when: a list repeats names and you need how many different ones match a status, without a pivot table.

Check: ranges same length (A2:A100 vs B2:B100); status spelled exactly "Paid" (trailing spaces fail, and text that looks like a number is not one); blanks inside the range can inflate the count, so start at row 2 under headers."""


def main() -> None:
    """Print the entry."""
    print(ENTRY)


if __name__ == "__main__":
    main()
