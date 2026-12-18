// DOM rendering: big cards, big life totals, readable at thumbnail size.
import { SUITS } from './deck.js';

const el = (tag, cls, text) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
};

export function cardEl(card, { faceDown = false, playable = false, index = -1 } = {}) {
  if (faceDown) {
    const back = el('div', 'card back');
    back.append(el('div', 'back-mark', '✦'));
    return back;
  }
  const suit = SUITS[card.suit];
  const node = el(playable ? 'button' : 'div', `card suit-${card.suit}${playable ? ' playable' : ''}`);
  node.setAttribute('aria-label', `${suit.name} ${card.label}`);
  const corner = el('div', 'corner');
  corner.append(el('span', 'corner-value', card.label), el('span', 'corner-glyph', suit.glyph));
  const center = el('div', 'center');
  center.append(el('div', 'big-glyph', suit.glyph), el('div', 'big-value', card.label));
  const foot = el('div', 'card-foot', card.suit === 'prism' ? 'WILD · FLAT 3' : suit.name.toUpperCase());
  node.append(corner, center, foot);
  if (playable && index >= 0) node.append(el('div', 'key-hint', String(index + 1)));
  return node;
}

export function lifeBar(life, max) {
  const wrap = el('div', 'life-wrap');
  const bar = el('div', 'life-bar');
  const fill = el('div', 'life-fill');
  fill.style.width = `${Math.max(0, Math.min(100, (life / max) * 100))}%`;
  if (life <= 6) fill.classList.add('low');
  bar.append(fill);
  wrap.append(bar);
  return wrap;
}

export function render(state, dom, onPlay) {
  // Rival row: face-down backs plus a count, so the hand size is obvious.
  dom.rivalHand.replaceChildren(...state.rivalHand.map(() => cardEl(null, { faceDown: true })));
  dom.rivalCount.textContent = `Rival hand: ${state.rivalHand.length} cards`;
  dom.rivalLife.textContent = String(Math.max(0, state.rivalLife));
  dom.rivalBar.replaceChildren(lifeBar(state.rivalLife, state.maxLife));

  dom.playerLife.textContent = String(Math.max(0, state.playerLife));
  dom.playerBar.replaceChildren(lifeBar(state.playerLife, state.maxLife));
  dom.playerHand.replaceChildren(...state.playerHand.map((card, i) => {
    const node = cardEl(card, { playable: state.phase === 'pick', index: i });
    if (state.phase === 'pick') node.addEventListener('click', () => onPlay(i));
    return node;
  }));

  // Centre arena: the two cards just played, or the prompt to pick.
  dom.arena.replaceChildren();
  if (state.lastPlayer && state.lastRival) {
    const left = el('div', 'arena-side');
    left.append(el('div', 'arena-label', 'YOU PLAYED'), cardEl(state.lastPlayer));
    const vs = el('div', 'vs', state.lastResult?.winner === 'tie' ? 'CLASH' : 'VS');
    const right = el('div', 'arena-side');
    right.append(el('div', 'arena-label', 'RIVAL PLAYED'), cardEl(state.lastRival));
    dom.arena.append(left, vs, right);
  } else {
    dom.arena.append(el('div', 'arena-prompt', 'Pick a card to duel'));
  }

  dom.roundLabel.textContent = `Round ${state.round}`;
  dom.deckLabel.textContent = `Deck: ${state.deck.length} left`;
  dom.potLabel.textContent = state.pot > 0 ? `Clash pot: +${state.pot} on next hit` : '';
  dom.streakLabel.textContent = state.streak >= 2 ? `Your streak: ${state.streak} (+${state.streak - 1} damage)` : '';
  dom.message.textContent = state.message;
  dom.log.replaceChildren(...state.log.slice(-3).map((line) => el('li', '', line)));

  dom.titleScreen.classList.toggle('hidden', state.screen !== 'title');
  dom.endScreen.classList.toggle('hidden', state.screen !== 'end');
  if (state.screen === 'end') {
    dom.endTitle.textContent = state.endTitle;
    dom.endText.textContent = state.endText;
    dom.endScreen.classList.toggle('won', state.won);
    dom.endScreen.classList.toggle('lost', !state.won);
  }
}
