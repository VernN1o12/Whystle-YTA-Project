// Timeline -> per-frame state. Pure functions: the same frame always gives the same camera, poses and effects.
// The renderer never authors motion; it only interpolates the data.

import type { ActorKey, ActorPose, ActorSpec, CamKey, Ease, SceneSpec, Segment, ShotSpec } from "./types";

const clamp = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
/** stable 0..1 hash of a string: seeds per-actor idle phases so two characters never breathe in sync */
const hash01 = (s: string) => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return ((h >>> 0) % 10000) / 10000;
};
const lerp3 = (a: [number, number, number], b: [number, number, number], k: number): [number, number, number] => [
  lerp(a[0], b[0], k),
  lerp(a[1], b[1], k),
  lerp(a[2], b[2], k),
];

export const EASE: Record<Ease, (k: number) => number> = {
  linear: (k) => k,
  out: (k) => 1 - (1 - k) ** 3,
  inOut: (k) => (k < 0.5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2),
};

/** camera at shot clock t: position / look / fov / roll, eased between keys.
 *  Every camera also gets a tiny deterministic handheld drift, and a locked-off camera gets a slow
 *  push-in toward what it is looking at (a shot should never be a dead re-zoom). */
export const camAt = (shot: ShotSpec, t: number) => {
  const keys = shot.cam;
  const seed = hash01(shot.id) * Math.PI * 2;
  const driftX = 0.007 * Math.sin(t * 0.9 + seed);
  const driftY = 0.005 * Math.sin(t * 1.13 + seed * 1.7);
  const driftRoll = 0.16 * Math.sin(t * 0.37 + seed);
  let pos: [number, number, number];
  let look: [number, number, number];
  let fov: number;
  let roll: number;
  if (keys.length === 0) {
    pos = [0, 1.5, 4];
    look = [0, 1, 0];
    fov = 32;
    roll = 0;
  } else if (keys.length === 1 || t <= keys[0].t) {
    const k = keys[0];
    pos = [...k.pos] as [number, number, number];
    look = [...k.look] as [number, number, number];
    fov = k.fov ?? 32;
    roll = k.roll ?? 0;
  } else {
    let i = 0;
    while (i < keys.length - 1 && t > keys[i + 1].t) i++;
    const a: CamKey = keys[i];
    const b: CamKey = keys[Math.min(i + 1, keys.length - 1)];
    const span = b.t - a.t;
    const raw = span <= 0 ? 1 : clamp((t - a.t) / span, 0, 1);
    const e = EASE[b.ease ?? "inOut"](raw);
    pos = lerp3(a.pos, b.pos, e);
    look = lerp3(a.look, b.look, e);
    fov = lerp(a.fov ?? 32, b.fov ?? 32, e);
    roll = lerp(a.roll ?? 0, b.roll ?? 0, e);
  }
  const still =
    keys.length < 2 ||
    keys.every(
      (k) =>
        k.pos.every((v, j) => Math.abs(v - keys[0].pos[j]) < 1e-4) &&
        k.look.every((v, j) => Math.abs(v - keys[0].look[j]) < 1e-4) &&
        Math.abs((k.fov ?? 32) - (keys[0].fov ?? 32)) < 1e-4,
    );
  if (still) {
    const e = EASE.inOut(clamp(t / Math.max(0.001, shot.dur), 0, 1));
    const push = 0.055 * e;
    pos = [lerp(pos[0], look[0], push), lerp(pos[1], look[1], push), lerp(pos[2], look[2], push)];
    fov -= 2.0 * e;
  }
  return {
    pos: [pos[0] + driftX, pos[1] + driftY, pos[2] + driftX * 0.5] as [number, number, number],
    look,
    fov,
    roll: roll + driftRoll,
  };
};

const NUM_KEYS: (keyof ActorPose)[] = ["x", "y", "z", "yaw", "scale", "look", "phase", "wave", "tilt", "headTilt"];
const BOOL_KEYS: (keyof ActorPose)[] = ["fork"];
const ENUM_KEYS: (keyof ActorPose)[] = ["mode", "expr", "facing", "helmet", "prop"];

const baseOf = (a: ActorSpec): Required<Pick<ActorPose, "x" | "y" | "z" | "scale" | "mode" | "expr" | "look" | "blink" | "phase" | "tilt" | "headTilt" | "facing" | "fork" | "helmet" | "prop">> & { yaw?: number; wave?: number } => ({
  x: a.x ?? 0,
  y: a.y ?? 0,
  z: a.z ?? 0,
  yaw: a.yaw,
  scale: a.scale ?? 1,
  mode: a.mode ?? "stand",
  expr: a.expr ?? "neutral",
  look: a.look ?? 0,
  blink: a.blink ?? false,
  phase: a.phase ?? 0,
  wave: a.wave,
  tilt: a.tilt ?? 0,
  headTilt: a.headTilt ?? 0,
  facing: a.facing ?? 0,
  fork: a.fork ?? false,
  helmet: a.helmet ?? "off",
  prop: a.prop ?? null,
});

type Pose = ReturnType<typeof baseOf> & { talk?: number };

/** resolve one key over the base pose (missing fields fall back to the actor's static values) */
const keyPose = (base: Pose, k: ActorKey): Pose => {
  const p: Pose = { ...base };
  for (const f of NUM_KEYS) {
    const v = k[f];
    if (typeof v === "number") (p as Record<string, unknown>)[f] = v;
  }
  for (const f of BOOL_KEYS) {
    const v = k[f];
    if (typeof v === "boolean") (p as Record<string, unknown>)[f] = v;
  }
  for (const f of ENUM_KEYS) {
    const v = k[f];
    if (v !== undefined) (p as Record<string, unknown>)[f] = v;
  }
  if (k.blink !== undefined) p.blink = k.blink;
  return p;
};

/** canvas-pool sampling of the procedural idle: 12 fps steps keep redraws bounded while staying smooth */
const IDLE_HZ = 12;
const ENTER_SECONDS = 0.55;

/** character pose at shot clock t. Keyed acting is interpolated, then always-on procedural layers are
 *  added: idle breathing / weight shift / head tilt / blink, a short entrance slide, and a lip-flap while
 *  the character is speaking (talk > 0). Everything is deterministic in t. */
export const actorAt = (a: ActorSpec, t: number, talk = 0): Pose => {
  const base = baseOf(a);
  const keys = a.keys;
  let out: Pose;
  if (!keys || keys.length === 0) {
    out = { ...base };
  } else if (keys.length === 1 || t <= keys[0].t) {
    out = { ...keyPose(base, keys[0]) };
  } else {
    let i = 0;
    while (i < keys.length - 1 && t > keys[i + 1].t) i++;
    const ka = keys[i];
    const kb = keys[Math.min(i + 1, keys.length - 1)];
    const span = kb.t - ka.t;
    const raw = span <= 0 ? 1 : clamp((t - ka.t) / span, 0, 1);
    const e = EASE[kb.ease ?? "inOut"](raw);
    const A = keyPose(base, ka);
    const B = keyPose(base, kb);
    const mix: Pose = { ...A };
    for (const f of NUM_KEYS) {
      const av = A[f as keyof Pose];
      const bv = B[f as keyof Pose];
      if (typeof av === "number" && typeof bv === "number") (mix as Record<string, unknown>)[f] = lerp(av, bv, e);
    }
    for (const f of ENUM_KEYS) {
      if (e >= 0.5) (mix as Record<string, unknown>)[f] = B[f as keyof Pose];
    }
    if (e >= 0.5) mix.blink = B.blink;
    out = mix;
  }

  const ident = `${a.name ?? ""}|${a.cast ?? ""}`;
  const seed = hash01(ident) * Math.PI * 2;
  // ---- idle motion: nobody ever stands dead still ----
  if (out.mode !== "fall") {
    const it = Math.floor(t * IDLE_HZ) / IDLE_HZ;
    const breathe = Math.sin(2 * Math.PI * 0.52 * it + seed);
    const sway = Math.sin(2 * Math.PI * 0.17 * it + seed * 1.7);
    const nod = Math.sin(2 * Math.PI * 0.29 * it + seed * 2.3);
    out.x += 0.012 * sway;
    out.y += 0.010 * breathe;
    out.tilt = (out.tilt ?? 0) + 0.8 * sway;
    out.headTilt = (out.headTilt ?? 0) + 1.7 * nod + 0.5 * Math.sin(2 * Math.PI * 0.71 * it + seed);
    out.look = (out.look ?? 0) + 0.035 * Math.sin(2 * Math.PI * 0.14 * it + seed * 0.7);
    if (!out.blink) {
      const cycle = (((it + seed * 0.61) % 3.7) + 3.7) % 3.7;
      out.blink = cycle < 0.14;
    }
  }
  // ---- entrance: slide in from off-centre rather than starting dead centre ----
  if (t < ENTER_SECONDS && (out.mode === "stand" || out.mode === "stroll")) {
    const k = clamp(t / ENTER_SECONDS, 0, 1);
    const e = 1 - (1 - k) ** 3;
    const side = out.x > 0.05 ? 1 : out.x < -0.05 ? -1 : hash01(ident) < 0.5 ? -1 : 1;
    out.x += (1 - e) * 0.55 * side;
    out.tilt = (out.tilt ?? 0) + (1 - e) * 2.5 * side;
  }
  // ---- mouth: quantised lip-flap driven by whether the voice is speaking ----
  let talkAmt = 0;
  if (talk > 0 && (a.cast === "mara" || a.cast === "wren" || a.name === "mara" || a.name === "wren")) {
    const beat = Math.floor(t * IDLE_HZ) / IDLE_HZ;
    const syl = Math.abs(Math.sin(2 * Math.PI * 4.4 * beat + seed * 1.9)) ** 0.7;
    talkAmt = (Math.round((0.25 + 0.75 * syl) * 5) / 5) * clamp(talk, 0, 1);
  }
  out.talk = talkAmt;
  return out;
};

/** which shot (and where in its own clock) a global frame shows */
export const shotAt = (scene: SceneSpec, frame: number): { shot: ShotSpec; t: number } => {
  const segs: Segment[] | undefined = scene.segments;
  if (segs && segs.length) {
    const s = segs.find((x) => frame >= x.a && frame < x.b) ?? segs[segs.length - 1];
    const shot = scene.shots.find((x) => x.id === s.shot) ?? scene.shots[0];
    const u = (frame - s.a) / Math.max(1, s.b - s.a);
    // plan.py writes the segment clock in frames; the director works in seconds
    return { shot, t: (s.t0 + (s.t1 - s.t0) * u) / scene.fps };
  }
  let acc = 0;
  for (const s of scene.shots) {
    const n = Math.max(1, Math.round(s.dur * scene.fps));
    if (frame < acc + n) return { shot: s, t: (frame - acc) / scene.fps };
    acc += n;
  }
  const last = scene.shots[scene.shots.length - 1];
  return { shot: last, t: last.dur };
};

/** a stable canvas cache key: the pose quantised so slow motion does not redraw every frame */
export const poseKey = (p: Pose) => {
  const q = (v: number) => Math.round(v * 100) / 100;
  return [q(p.x), q(p.y), q(p.z), q(p.yaw ?? 0), q(p.scale), p.mode, p.expr, q(p.look), p.blink, q(p.phase), q(p.wave ?? -99), q(p.tilt), q(p.headTilt), p.facing, p.fork, p.helmet, p.prop ?? "-", q(p.talk ?? 0)]
    .join(",");
};
