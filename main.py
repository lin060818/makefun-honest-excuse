"""A 3 A.M. status report, delivered at face level."""

import os

LINE = (
    "Human, wake up: the hallway made a noise, so I brought you "
    "a dead moth and sat on your face for protection."
)


def main() -> None:
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.txt", "w", encoding="utf-8") as f:
        f.write(LINE + "\n")
    print(LINE)


if __name__ == "__main__":
    main()
