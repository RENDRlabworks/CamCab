import { type Mold } from "./kit";
import { grip, turnY } from "./parts";

/** A lens on its own, standing on its mount with the glass up. */
export function lens(m: Mold) {
  const axis = "y" as const;

  // Bayonet and mount
  m.turn("trim", [[0, 0.262], [0.045, 0.262], [0.045, 0.3], [0.058, 0.312], [0.095, 0.312]], { axis, cap: "bottom" });

  // Aperture ring
  m.turn("barrel", [[0.09, 0.3], [0.1, 0.318], [0.13, 0.322]], { axis, cap: "none" });
  grip(m, "barrel", 0.336, 0.128, 0.232, 20, { axis, depth: 0.016, land: 0.62 });
  // Fixed index ring
  m.turn("ring", [[0.226, 0.322], [0.31, 0.322]], { axis, cap: "none" });

  // Focus ring in two ribbed bands
  m.turn("barrel", [[0.305, 0.318], [0.312, 0.33], [0.73, 0.33], [0.738, 0.32]], { axis, cap: "none" });
  grip(m, "sleeve", 0.35, 0.325, 0.47, 52, { axis });
  grip(m, "sleeve", 0.35, 0.484, 0.62, 52, { axis });

  // Front barrel and filter ring
  m.turn(
    "barrel",
    [[0.735, 0.31], [0.745, 0.33], [0.8, 0.345], [0.93, 0.345], [0.944, 0.33], [0.944, 0.3]],
    { axis, cap: "none" },
  );
  m.turn("trim", [[0.86, 0.3475], [0.872, 0.3475]], { axis, cap: "none" });
  m.turn("rubber", [[0.944, 0.3], [0.88, 0.285], [0.88, 0.235]], { axis, cap: "none" });
  m.dome("glass", 0.235, 0.075, { axis, at: [0, 0.88, 0] });

  // Engravings
  const stroke = (slot: "mark" | "signal", angle: number, radius: number, y: number, length: number, width = 0.009) => {
    m.box(slot, [width, 0.006, length], {
      axis,
      at: [Math.sin(angle) * radius, y, Math.cos(angle) * radius],
      tilt: turnY(angle),
      radius: 0.001,
      chamfer: 0.001,
    });
  };
  if (m.hero) {
    for (let i = -4; i <= 4; i++) stroke("mark", i * 0.17, 0.3225, 0.268, i === 0 ? 0.07 : 0.04);
    stroke("signal", 0, 0.3355, 0.18, 0.06, 0.014);
    for (let i = -5; i <= 5; i++) stroke(i % 5 === 0 ? "signal" : "mark", i * 0.15 + 0.06, 0.331, 0.678, i % 5 === 0 ? 0.06 : 0.035);
    // Bayonet claws
    for (let i = 0; i < 3; i++) {
      const a = (i / 3) * Math.PI * 2;
      m.box("trim", [0.12, 0.05, 0.014], {
        axis,
        at: [Math.sin(a) * 0.262, 0.012, Math.cos(a) * 0.262],
        tilt: turnY(a),
        radius: 0.012,
        chamfer: 0.003,
      });
    }
  } else {
    stroke("signal", 0, 0.334, 0.18, 0.08, 0.03);
    stroke("mark", 0, 0.331, 0.678, 0.05, 0.16);
  }
}
