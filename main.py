print("""LOCK-THE-LOOK FORMULA (original character)
1) Sheet first: front/side/back + 3 expressions + hands, flat light. Freeze anchors: face, hair silhouette/color, outfit blocks, palette hex, proportions (6 heads). Paste verbatim, never re-describe.
2) Every shot: [anchors] + [one action] + [lens/framing] + [light/background] + "same character, same outfit, no redesign". Sheet as reference (0.65-0.8); seed fixed per scene.
3) Continuity: one variable per shot; costume/props/background locked; match-cut on motion; last frame = next first-frame reference; log seed+prompt.
4) Voice/sound: one voice, fixed pitch/pace; dialogue on beats, lip-sync after picture lock; room tone under cuts, music -12dB under voice, SFX on action frames.
5) QC: 2x upscale, interpolate 24/30fps, repair hands/eyes/flicker, anchor-check shots; export sRGB, -14 LUFS.
Fix: face drifts>raise reference; outfit morphs>repeat anchors; voice shifts>reuse settings; flicker>lower motion, pin first/last frames.""")
