// The one renderer. A film is a SceneSpec; this component picks the shot for the current frame
// and hands it to the stage. Episodes never touch three.js.

import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { shotAt } from "./director";
import { ToonStage } from "./stage";
import type { SceneSpec } from "./types";

export const ToonShort: React.FC<{ scene: SceneSpec; shot?: string; speech?: { a: number; b: number }[] }> = ({ scene, shot, speech }) => {
  const frame = useCurrentFrame();
  const pick = useMemo(() => {
    if (shot) {
      const s = scene.shots.find((x) => x.id === shot) ?? scene.shots[0];
      return { shot: s, t: frame / scene.fps };
    }
    return shotAt(scene, frame);
  }, [scene, shot, frame]);
  // A speaker's mouth flaps while a caption chunk is live (captions come from the word clock, so this
  // follows the voice without a per-episode audio analysis step). Stills (shot set) stay closed.
  const talk = useMemo(
    () => !shot && !!speech && speech.some((r) => r && typeof r.a === 'number' && frame >= r.a && frame < r.b),
    [speech, frame, shot],
  );

  return (
    <AbsoluteFill style={{ background: "#0d0d12" }}>
      <ToonStage scene={scene} shot={pick.shot} t={pick.t} talk={talk} />
    </AbsoluteFill>
  );
};

/** one still per shot, for the storyboard: the Board composition's frame N is shot N */
export const ToonBoard: React.FC<{ scene: SceneSpec }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const s = scene.shots[Math.max(0, Math.min(scene.shots.length - 1, frame))];
  const t = s.cam[Math.min(1, s.cam.length - 1)]?.t ?? 0;
  return (
    <AbsoluteFill style={{ background: "#0d0d12" }}>
      <ToonStage scene={scene} shot={s} t={t} />
    </AbsoluteFill>
  );
};
