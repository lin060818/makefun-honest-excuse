// Round resolution: the suit triangle first, the number second.
import { SUITS, cardName } from './deck.js';

// Returns { winner: 'player' | 'rival' | 'tie', damage, reason }
export function resolveRound(playerCard, rivalCard) {
  const p = playerCard, r = rivalCard;

  if (p.suit === 'prism' && r.suit === 'prism') {
    return { winner: 'tie', damage: 0, reason: 'Two Prisms cancel out. The clash pot grows.' };
  }
  if (p.suit === 'prism' || r.suit === 'prism') {
    const winner = p.suit === 'prism' ? 'player' : 'rival';
    const loser = winner === 'player' ? r : p;
    return {
      winner, damage: 3,
      reason: `Prism bends into the suit that beats ${SUITS[loser.suit].name} — a flat 3 damage.`,
    };
  }
  if (p.suit === r.suit) {
    if (p.value === r.value) {
      return { winner: 'tie', damage: 0, reason: `Identical ${SUITS[p.suit].name} ${p.label} cards lock horns — no damage, clash pot +2.` };
    }
    const winner = p.value > r.value ? 'player' : 'rival';
    const damage = Math.max(1, Math.abs(p.value - r.value));
    return {
      winner, damage,
      reason: `Same suit, higher number wins: ${cardName(p)} vs ${cardName(r)} deals ${damage}.`,
    };
  }
  const playerBeats = SUITS[p.suit].beats === r.suit;
  const winnerCard = playerBeats ? p : r;
  const loserCard = playerBeats ? r : p;
  const damage = 2 + Math.max(0, winnerCard.value - loserCard.value);
  return {
    winner: playerBeats ? 'player' : 'rival',
    damage,
    reason: `${SUITS[winnerCard.suit].name} ${SUITS[winnerCard.suit].verb} ${SUITS[loserCard.suit].name}: ${cardName(winnerCard)} beats ${cardName(loserCard)} for ${damage}.`,
  };
}

export const START_LIFE = 20;
export const HAND_SIZE = 5;

// Who wins the duel when the cards run out.
export function lifeVerdict(playerLife, rivalLife) {
  if (playerLife === rivalLife) return 'tie';
  return playerLife > rivalLife ? 'player' : 'rival';
}
