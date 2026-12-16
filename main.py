import os

ENTRY = """Save the Oversalted Soup

1. Stop adding salt. Fish out ham, cheese, or salty bits if you can.
2. Dilute: stir in unsalted water or stock, one cup at a time. Only dilution lowers saltiness.
3. Add unsalted bulk: vegetables, beans, rice, noodles, or cream. More food spreads salt thinner.
4. Balance with acid and fat: lemon juice or vinegar, plus cream or oil. Add slowly, taste often.
5. Don't trust the potato myth. It soaks up a little salty liquid, barely any salt.
6. Taste after every change, on a cooled spoonful. Hot soup exaggerates and misleads.
7. If it still burns after doubling, use it as seasoning base for a larger unsalted batch, or restart."""


def main():
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.txt", "w", encoding="utf-8") as f:
        f.write(ENTRY + "\n")
    print(ENTRY)


if __name__ == "__main__":
    main()
