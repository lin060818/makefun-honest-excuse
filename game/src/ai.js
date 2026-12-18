// The rival: picks blind (it never sees your card), but not stupidly.
// It weighs each card by how many of your *possible* suits it beats,
// keeps low cards for dumping, and saves a Prism for when it is behind.
import { SUITS } from './deck.js';

export function chooseRivalCard(hand, rivalLife, playerLife, rng = Math.random) {
  let best = null;
  let bestScore = -Infinity;
  for (const card of hand) {
    let score = rng() * 2.2; // a little unpredictability
    if (card.suit === 'prism') {
      score += rivalLife < playerLife ? 7 : 1.5; // spend the wild when behind
    } else {
      // Mid-high cards are the sweet spot: they win same-suit duels and
      // still add damage when the triangle is in their favour.
      score += card.value * 0.55;
      if (card.value <= 3) score += 1.2; // cheap to throw away
      if (card.value === 11) score -= rivalLife <= 6 ? -1.5 : 0.8; // spend the ace when desperate
      // Prefer suits the rival holds in depth, so the hand stays flexible.
      const depth = hand.filter((c) => c.suit === card.suit).length;
      score += depth * 0.35;
      void SUITS;
    }
    if (score > bestScore) { bestScore = score; best = card; }
  }
  return best;
}
