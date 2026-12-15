"""Print a reusable AI image formula that keeps the same face, scene after scene."""

ENTRY = """ONE FORMULA, SAME FACE
Template: [same character: age, face shape, hair, one fixed mark] + [outfit] in [place/action], [style], [light], [palette], eye-level, 85mm, natural skin --no new face, age change, extra fingers

Lock it: reuse the exact character block word-for-word; change only place/action. Keep style, light, palette fixed; seed/reference photo if your tool allows.

Example — Mara, 32, oval face, black bob, mole left cheek:
1) Mara [same block], red coat, rainy bus stop, soft film photo, overcast window light, teal+rust
2) Mara [same block], red coat, bakery counter, soft film photo, overcast window light, teal+rust
3) Mara [same block], red coat, night train seat, soft film photo, overcast window light, teal+rust

Check before keeping: mole/hair/age unchanged? light direction matches? palette still teal+rust? If one drifts, rerun changing nothing else."""


def main() -> None:
    """Print the entry."""
    print(ENTRY)


if __name__ == "__main__":
    main()
