// Game flow: deal, pick, reveal, damage, draw, repeat until someone falls.
import { buildDeck, seededRng, cardName } from './deck.js';
import { resolveRound, lifeVerdict, START_LIFE, HAND_SIZE } from './rules.js';
import { chooseRivalCard } from './ai.js';
import { render } from './render.js';

const dom = Object.fromEntries(
  ['rivalHand', 'rivalCount', 'rivalLife', 'rivalBar', 'playerHand', 'playerLife',
   'playerBar', 'arena', 'roundLabel', 'deckLabel', 'potLabel', 'streakLabel',
   'message', 'log', 'titleScreen', 'endScreen', 'endTitle', 'endText',
   'startBtn', 'againBtn'].map((id) => [id, document.getElementById(id)]),
);

let state;

function newGame(rng = Math.random) {
  const deck = buildDeck(rng);
  state = {
    screen: 'title', phase: 'pick', rng,
    deck, playerHand: deck.splice(0, HAND_SIZE), rivalHand: deck.splice(0, HAND_SIZE),
    playerLife: START_LIFE, rivalLife: START_LIFE, maxLife: START_LIFE,
    round: 1, pot: 0, streak: 0,
    lastPlayer: null, lastRival: null, lastResult: null,
    message: '◆ Ember burns ▲ Thorn · ▲ Thorn drinks ● Tide · ● Tide quenches ◆ Ember',
    log: [], endTitle: '', endText: '', won: false,
  };
  draw();
}

function draw() { render(state, dom, playCard); }

function playCard(index) {
  if (state.screen !== 'table' || state.phase !== 'pick') return;
  const playerCard = state.playerHand.splice(index, 1)[0];
  const rivalCard = chooseRivalCard(state.rivalHand, state.rivalLife, state.playerLife, state.rng);
  state.rivalHand.splice(state.rivalHand.indexOf(rivalCard), 1);
  state.lastPlayer = playerCard;
  state.lastRival = rivalCard;
  state.phase = 'reveal';

  const result = resolveRound(playerCard, rivalCard);
  state.lastResult = result;
  let note = result.reason;
  if (result.winner === 'tie') {
    state.pot += 2;
    state.streak = 0;
  } else {
    let damage = result.damage + state.pot;
    if (result.winner === 'player') {
      state.streak += 1;
      if (state.streak >= 2) damage += state.streak - 1;
      state.rivalLife -= damage;
      note += ` Rival takes ${damage}.`;
    } else {
      state.streak = 0;
      state.playerLife -= damage;
      note += ` You take ${damage}.`;
    }
    state.pot = 0;
  }
  state.message = note;
  state.log.push(`R${state.round}: ${cardName(playerCard)} vs ${cardName(rivalCard)} — ${note}`);
  draw();

  setTimeout(() => {
    if (state.playerLife <= 0 || state.rivalLife <= 0) return finish();
    while (state.playerHand.length < HAND_SIZE && state.deck.length) state.playerHand.push(state.deck.pop());
    while (state.rivalHand.length < HAND_SIZE && state.deck.length) state.rivalHand.push(state.deck.pop());
    if (!state.playerHand.length || !state.rivalHand.length) return finish();
    state.round += 1;
    state.phase = 'pick';
    state.message = 'Pick your next card — click it or press 1–5.';
    draw();
  }, 1150);
}

function finish() {
  const verdict = state.rivalLife <= 0 ? 'player'
    : state.playerLife <= 0 ? 'rival'
    : lifeVerdict(state.playerLife, state.rivalLife);
  state.screen = 'end';
  state.phase = 'done';
  state.won = verdict === 'player';
  state.endTitle = verdict === 'player' ? '🏆 YOU WIN THE DUEL'
    : verdict === 'rival' ? '💀 THE RIVAL WINS' : '🤝 A DEAD-HEAT DRAW';
  state.endText = `Final life — You ${Math.max(0, state.playerLife)} · Rival ${Math.max(0, state.rivalLife)} after ${state.round} rounds.`;
  draw();
}

dom.startBtn.addEventListener('click', () => { state.screen = 'table'; draw(); });
dom.againBtn.addEventListener('click', () => { newGame(); state.screen = 'table'; draw(); });
document.addEventListener('keydown', (e) => {
  if (state.screen === 'title' && (e.key === 'Enter' || e.key === ' ')) { state.screen = 'table'; draw(); return; }
  if (state.screen === 'end' && e.key === 'Enter') { newGame(); state.screen = 'table'; draw(); return; }
  const n = Number(e.key);
  if (n >= 1 && n <= state.playerHand.length) playCard(n - 1);
});

// Deterministic states for screenshots: ?shot=title|table|win|loss
const shot = new URLSearchParams(location.search).get('shot');
newGame(shot ? seededRng(20261218) : Math.random);
if (shot === 'table' || shot === 'win' || shot === 'loss') {
  state.screen = 'table';
  state.round = 7;
  state.playerLife = shot === 'loss' ? 0 : 14;
  state.rivalLife = shot === 'win' ? 0 : 9;
  state.lastPlayer = { id: 901, suit: 'ember', value: 10, label: '10' };
  state.lastRival = { id: 902, suit: 'thorn', value: 6, label: '6' };
  state.lastResult = { winner: 'player', damage: 6, reason: '' };
  state.message = 'Ember burns Thorn: Ember 10 beats Thorn 6 for 6. Rival takes 6.';
  state.log = [
    'R5: Tide 9 vs Ember 7 — Tide quenches Ember for 4. Rival takes 4.',
    'R6: Thorn 4 vs Tide 8 — Thorn drinks Tide for 2. Rival takes 2.',
    'R7: Ember 10 vs Thorn 6 — Ember burns Thorn for 6. Rival takes 6.',
  ];
  state.streak = 3;
  if (shot === 'win' || shot === 'loss') finish();
  else draw();
}
