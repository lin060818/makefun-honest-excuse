// Deck construction for Ember, Tide & Thorn.
// Three suits in a circle, values 2..11, plus two Prism wild cards.
export const SUITS = {
  ember: { name: 'Ember', glyph: '◆', beats: 'thorn', verb: 'burns' },
  thorn: { name: 'Thorn', glyph: '▲', beats: 'tide', verb: 'drinks' },
  tide: { name: 'Tide', glyph: '●', beats: 'ember', verb: 'quenches' },
  prism: { name: 'Prism', glyph: '✦', beats: null, verb: 'bends' },
};

let nextId = 1;

export function buildDeck(rng = Math.random) {
  const deck = [];
  for (const suit of ['ember', 'thorn', 'tide']) {
    for (let value = 2; value <= 11; value++) {
      deck.push({ id: nextId++, suit, value, label: value === 11 ? 'A' : String(value) });
    }
  }
  deck.push({ id: nextId++, suit: 'prism', value: 8, label: '✦' });
  deck.push({ id: nextId++, suit: 'prism', value: 8, label: '✦' });
  return shuffle(deck, rng);
}

export function shuffle(cards, rng = Math.random) {
  const a = [...cards];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

// Deterministic RNG so screenshot states and tests are reproducible.
export function seededRng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function cardName(card) {
  return card.suit === 'prism' ? 'Prism wild' : `${SUITS[card.suit].name} ${card.label}`;
}

export const DECK_SIZE = 32; // 3 suits × 10 values + 2 Prisms
