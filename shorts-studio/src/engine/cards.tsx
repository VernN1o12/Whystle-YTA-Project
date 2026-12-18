import React from 'react';
import { backOut, clamp, easeOut } from './anim';
import { FONT } from './fonts';
import { useFrame } from './frame';

// Explainer cards: a full-width panel drawn over the picture, in output pixels like the captions, so it reads the
// same on a phone. Four kinds, one component. The panel sits between the top of the frame and the caption band:
// it never covers the burned-in caption, and the author is told to put a card on an insert, not on a face.
//
// plan.py resolves episode.json `cards` into timeline.cards with absolute frames:
//   { "at": "s:12.4", "dur": 2.6, "kind": "number", "title": "THE MOON DRIFTS", "value": "3.8", "unit": "cm",
//     "note": "every year, farther from Earth" }
// Kinds: number (value + unit), versus (left/right label+value), ruler (ticks 0-1 + valueAt), timeline
// (ticks 0-1 + valueAt). No 3D, no per-frame WebGL: one SVG panel and frame-driven motion.

export type CardTick = { at: number; label: string };

export type CardSpec = {
  a: number;
  b: number;
  kind: 'number' | 'versus' | 'ruler' | 'timeline';
  title?: string;
  value?: string | number;
  unit?: string;
  left?: { label?: string; value?: string | number };
  right?: { label?: string; value?: string | number };
  ticks?: CardTick[];
  valueAt?: number;
  note?: string;
};

const INK = '#0B0816';
const CREAM = '#F4E7D3';
const GOLD = '#FFE27A';
const MUTED = 'rgba(244,231,211,0.62)';

const text = (v: unknown) => (v === undefined || v === null ? '' : String(v));

/** Fit a headline into the panel width: the display face runs about 0.6 em per character. */
const fit = (body: string, base: number, maxWidth: number) => Math.min(base, maxWidth / Math.max(1, body.length * 0.6));

const Title: React.FC<{ title?: string }> = ({ title }) =>
  title ? (
    <text x={48} y={76} fontFamily={FONT.ui} fontSize={28} letterSpacing={3} fill={MUTED}>
      {title.toUpperCase()}
    </text>
  ) : null;

const Rule: React.FC = () => <rect x={48} y={98} width={804} height={2} fill={GOLD} opacity={0.55} />;

const Note: React.FC<{ note?: string }> = ({ note }) =>
  note ? (
    <text x={48} y={512} fontFamily={FONT.ui} fontSize={27} fill={MUTED}>
      {note}
    </text>
  ) : null;

const NumberBody: React.FC<{ card: CardSpec }> = ({ card }) => {
  const value = text(card.value);
  const unit = text(card.unit);
  const body = unit ? `${value} ${unit}` : value;
  const size = fit(body, 150, 804);
  return (
    <text x={48} y={300} fontFamily={FONT.title} fontWeight={800} fill={GOLD} fontSize={size}>
      {value}
      {unit ? (
        <tspan dx={14} fontSize={Math.round(size * 0.44)} fill={CREAM}>
          {unit}
        </tspan>
      ) : null}
    </text>
  );
};

const VersusBody: React.FC<{ card: CardSpec }> = ({ card }) => {
  const side = (x: number, s?: { label?: string; value?: string | number }) => (
    <>
      <text x={x} y={186} fontFamily={FONT.ui} fontSize={27} letterSpacing={2} fill={MUTED}>
        {text(s?.label).toUpperCase()}
      </text>
      <text x={x} y={286} fontFamily={FONT.title} fontWeight={800} fontSize={68} fill={CREAM}>
        {text(s?.value)}
      </text>
    </>
  );
  return (
    <>
      {side(48, card.left)}
      {side(500, card.right)}
      <rect x={450} y={150} width={2} height={180} fill={CREAM} opacity={0.18} />
      <rect x={410} y={214} width={80} height={44} rx={22} fill={GOLD} />
      <text x={450} y={245} textAnchor="middle" fontFamily={FONT.ui} fontSize={26} fill={INK}>
        VS
      </text>
    </>
  );
};

const Axis: React.FC<{ ticks: CardTick[]; valueAt?: number; value?: string; start: number }> = ({
  ticks,
  valueAt,
  value,
  start,
}) => {
  const x0 = 60;
  const span = 780;
  const at = (v: number) => x0 + clamp(v) * span;
  return (
    <>
      <rect x={x0} y={318} width={span} height={3} fill={CREAM} opacity={0.5} />
      {ticks.map((t, i) => {
        const x = at(Number(t.at) || 0);
        const live = clamp((start + 10 + i * 3) / 6);
        return (
          <g key={i} opacity={live}>
            <rect x={x - 1} y={300} width={2} height={36} fill={CREAM} opacity={0.7} />
            <text x={x} y={384} textAnchor="middle" fontFamily={FONT.ui} fontSize={25} fill={MUTED}>
              {text(t.label).slice(0, 12)}
            </text>
          </g>
        );
      })}
      {valueAt !== undefined ? (
        <g>
          <path d={`M ${at(Number(valueAt))} 292 l 13 -24 l -26 0 z`} fill={GOLD} />
          {value ? (
            <text
              x={at(Number(valueAt))}
              y={246}
              textAnchor="middle"
              fontFamily={FONT.title}
              fontWeight={800}
              fontSize={fit(text(value), 58, 520)}
              fill={GOLD}
            >
              {text(value)}
            </text>
          ) : null}
        </g>
      ) : null}
    </>
  );
};

const Body: React.FC<{ card: CardSpec; start: number }> = ({ card, start }) => {
  if (card.kind === 'number') return <NumberBody card={card} />;
  if (card.kind === 'versus') return <VersusBody card={card} />;
  const ticks = (card.ticks || []).filter((t) => t && typeof t === 'object');
  if (card.kind === 'ruler') return <Axis ticks={ticks} valueAt={card.valueAt} value={text(card.value)} start={start} />;
  if (card.kind === 'timeline') return <Axis ticks={ticks} valueAt={card.valueAt} value={text(card.value)} start={start} />;
  return null;
};

export const ExplainerCard: React.FC<{ card: CardSpec; f: number }> = ({ card, f }) => {
  const fr = useFrame();
  const portrait = fr.format === 'shorts';
  const panelW = portrait ? Math.min(900, fr.width - 150) : Math.min(900, fr.width - 320);
  const panelH = 560;
  const top = Math.round(portrait ? fr.height * 0.18 : fr.height * 0.13);
  const enter = clamp((f - card.a) / 9);
  const leave = clamp((card.b - f) / 7);
  const opacity = Math.min(easeOut(enter), leave);
  const prog = clamp((f - card.a) / Math.max(1, card.b - card.a));
  const dy = (1 - backOut(enter)) * 24 - (1 - leave) * 16 - 3 * prog;
  // slow Ken Burns drift on the panel once it has entered
  const drift = 1 + 0.018 * prog;
  const w = panelW * drift;
  return (
    <svg
      width={fr.width}
      height={fr.height}
      viewBox={`0 0 ${fr.width} ${fr.height}`}
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
    >
      <g transform={`translate(${(fr.width - w) / 2} ${top + dy}) scale(${panelW / 900 * drift})`} opacity={opacity}>
        <rect width={900} height={panelH} rx={30} fill={INK} opacity={0.92} />
        <rect x={1.5} y={1.5} width={897} height={panelH - 3} rx={29} fill="none" stroke={CREAM} strokeWidth={3} opacity={0.3} />
        <Title title={card.title} />
        <Rule />
        <Body card={card} start={f - card.a} />
        <Note note={card.note} />
      </g>
    </svg>
  );
};

export type ChoiceSegment = { a: number; b: number; card?: string };
export type VoteOption = { letter?: string; label?: string; detail?: string };
export type VoteSpec = {
  a: number;
  b: number;
  question?: string;
  options?: VoteOption[];
  chosen?: string;
};

/** A-D badge for a choice beat: one small panel, top-right, clear of the face and the caption band. */
export const ChoiceCard: React.FC<{ f: number; a: number; letter: string }> = ({ f, a, letter }) => {
  const fr = useFrame();
  const portrait = fr.format === 'shorts';
  const size = portrait ? 96 : 76;
  const x = fr.width - size - (portrait ? 54 : 40);
  const y = portrait ? Math.round(fr.height * 0.12) : 72;
  const t = clamp((f - a) / 8);
  const s = 0.72 + 0.28 * backOut(t);
  return (
    <svg
      width={fr.width}
      height={fr.height}
      viewBox={`0 0 ${fr.width} ${fr.height}`}
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
    >
      <g
        opacity={t}
        transform={`translate(${x + size / 2} ${y + size / 2}) scale(${s}) translate(${-size / 2} ${-size / 2})`}
      >
        <rect width={size} height={size} rx={22} fill={INK} opacity={0.94} />
        <rect x={2} y={2} width={size - 4} height={size - 4} rx={20} fill="none" stroke={GOLD} strokeWidth={3} />
        <text
          x={size / 2}
          y={size * 0.69}
          textAnchor="middle"
          fontFamily={FONT.title}
          fontWeight={800}
          fontSize={size * 0.52}
          fill={GOLD}
        >
          {letter}
        </text>
      </g>
    </svg>
  );
};

/** The choice-long vote card: full screen, four options, the chosen letter highlighted when the data says so. */
export const VoteCard: React.FC<{ f: number; vote: VoteSpec }> = ({ f, vote }) => {
  const fr = useFrame();
  const W = fr.width;
  const H = fr.height;
  const portrait = fr.format === 'shorts';
  const k = portrait ? 1 : H / 1920;
  const margin = portrait ? 80 : 160;
  const rowW = W - margin * 2;
  const rowH = 190 * k;
  const top = H * (portrait ? 0.34 : 0.4);
  const qSize = fit(text(vote.question), 46 * k, rowW);
  const enter = clamp((f - vote.a) / 10);
  const leave = clamp((vote.b - f) / 8);
  const opacity = Math.min(easeOut(enter), leave);
  const dy = (1 - backOut(enter)) * 18;
  const chosen = text(vote.chosen).toUpperCase();
  return (
    <svg
      width={W}
      height={H}
      viewBox={`0 0 ${W} ${H}`}
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
    >
      <rect width={W} height={H} fill={INK} opacity={opacity} />
      <g opacity={opacity} transform={`translate(0 ${dy})`}>
        <text
          x={W / 2}
          y={H * (portrait ? 0.2 : 0.22)}
          textAnchor="middle"
          fontFamily={FONT.ui}
          fontSize={22 * k}
          letterSpacing={4 * k}
          fill={MUTED}
        >
          YOUR CALL
        </text>
        <text
          x={W / 2}
          y={H * (portrait ? 0.275 : 0.31)}
          textAnchor="middle"
          fontFamily={FONT.title}
          fontWeight={800}
          fontSize={qSize}
          fill={CREAM}
        >
          {text(vote.question).toUpperCase()}
        </text>
        <rect x={W / 2 - 60 * k} y={H * (portrait ? 0.295 : 0.335)} width={120 * k} height={4 * k} fill={GOLD} />
        {(vote.options || []).slice(0, 4).map((o, i) => {
          const live = chosen && text(o.letter).toUpperCase() === chosen;
          return (
            <g key={i} transform={`translate(${margin} ${top + i * rowH})`}>
              <rect
                width={rowW}
                height={rowH - 18 * k}
                rx={24 * k}
                fill={live ? 'rgba(255,226,122,0.12)' : 'rgba(244,231,211,0.05)'}
                stroke={live ? GOLD : CREAM}
                strokeWidth={live ? 4 * k : 2 * k}
                opacity={live ? 1 : 0.22}
              />
              <rect x={24 * k} y={22 * k} width={78 * k} height={78 * k} rx={18 * k} fill={live ? GOLD : 'none'}
                stroke={live ? GOLD : CREAM} strokeWidth={3 * k} opacity={live ? 1 : 0.45} />
              <text
                x={63 * k}
                y={72 * k}
                textAnchor="middle"
                fontFamily={FONT.title}
                fontWeight={800}
                fontSize={38 * k}
                fill={live ? INK : CREAM}
                opacity={live ? 1 : 0.8}
              >
                {text(o.letter)}
              </text>
              <text x={130 * k} y={64 * k} fontFamily={FONT.title} fontWeight={700} fontSize={36 * k} fill={CREAM}>
                {text(o.label).toUpperCase()}
              </text>
              <text x={130 * k} y={112 * k} fontFamily={FONT.ui} fontSize={25 * k} fill={MUTED}>
                {text(o.detail)}
              </text>
            </g>
          );
        })}
      </g>
    </svg>
  );
};

export const voteActive = (vote: VoteSpec | undefined, f: number) => !!vote && f >= vote.a && f < vote.b;

/** Draws the card or badge that is live at frame f. The vote card wins; then an explainer card; then a choice letter. */
export const CardLayer: React.FC<{
  f: number;
  cards?: CardSpec[];
  segments?: ChoiceSegment[];
  vote?: VoteSpec;
}> = ({ f, cards, segments, vote }) => {
  if (voteActive(vote, f)) return <VoteCard f={f} vote={vote as VoteSpec} />;
  const live = (cards || []).filter((c) => c && f >= c.a && f < c.b);
  if (live.length) return <ExplainerCard card={live[live.length - 1]} f={f} />;
  const seg = (segments || []).find((s) => s && s.card && f >= s.a && f < s.b);
  if (seg && seg.card) return <ChoiceCard f={f} a={seg.a} letter={String(seg.card)} />;
  return null;
};
