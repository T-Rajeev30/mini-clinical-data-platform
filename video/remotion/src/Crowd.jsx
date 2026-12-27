// The website's crowd as film shots: 3,539 dots, one per patient. Every frame is drawn from the frame number alone.
import { useLayoutEffect, useRef } from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

const TOTAL = 3539, LIT = Number(process.env.REMOTION_ANSWER);
const BOX = { x: 800, y: 0, width: 1120, height: 1080 };          // the crowd's place when the camera is pulled out
const GROUND = "#33234f", GROUND_RGB = [51, 35, 79], REST = [138, 114, 196], GOLD = [255, 200, 61];

const columns = Math.ceil(Math.sqrt((TOTAL * BOX.width) / BOX.height));
const rows = Math.ceil(TOTAL / columns);
const stepX = BOX.width / columns, stepY = BOX.height / rows, RADIUS = Math.min(stepX, stepY) * 0.33;

let seed = 7;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const dots = Array.from({ length: TOTAL }, (_, i) => ({
  x: BOX.x + ((i % columns) + 0.5 + (random() - 0.5) * 0.4) * stepX,
  y: BOX.y + (Math.floor(i / columns) + 0.5 + (random() - 0.5) * 0.4) * stepY,
}));
const order = dots.map((_, i) => i);
for (let i = TOTAL - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
const litRank = new Map(order.slice(0, LIT).map((dot, rank) => [dot, rank]));
const YOU = Math.floor(rows * 0.47) * columns + Math.floor(columns * 0.42);

const ease = (frame, from, to, a, b, easing = Easing.inOut(Easing.cubic)) =>
  interpolate(frame, [from, to], [a, b], { easing, extrapolateLeft: "clamp", extrapolateRight: "clamp" });
const mix = (a, b, t) => `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * t)).join()})`;

export function Crowd({ mode }) {
  const frame = useCurrentFrame();
  const ref = useRef(null);
  useLayoutEffect(() => {
    // willReadFrequently keeps the canvas off the GPU, which sometimes gave Remotion a black frame.
    const pen = ref.current.getContext("2d", { willReadFrequently: true });
    pen.setTransform(1, 0, 0, 1, 0, 0);
    pen.fillStyle = GROUND;
    pen.fillRect(0, 0, 1920, 1080);

    // Camera: log-space zoom from the "you" dot out to the whole crowd.
    const pulled = mode === "hook" ? ease(frame, 66, 150, 0, 1) : mode === "blend" ? ease(frame, 12, 100, 0, 1) : 1;
    const zoom = Math.exp(Math.log(38) * (1 - pulled));
    const you = dots[YOU];
    const weight = zoom === 1 ? 0 : (zoom - 1) / 37;                // 1 when close, 0 when pulled out
    const focusX = you.x + (1330 - you.x) * weight, focusY = you.y + (540 - you.y) * weight;

    dots.forEach((dot, i) => {
      const x = focusX + (dot.x - you.x) * zoom, y = focusY + (dot.y - you.y) * zoom;
      let radius = RADIUS * zoom, gold = 0;
      if (mode === "answer" && litRank.has(i)) {
        const start = 96 + litRank.get(i) * 0.7;                      // one after another, about 1.5 s in all
        gold = ease(frame, start, start + 5, 0, 1);
        radius *= 1 + 0.45 * gold + 0.9 * Math.sin(Math.PI * ease(frame, start, start + 12, 0, 1, Easing.linear));
      }
      if (i === YOU && mode === "hook") { gold = 1; radius *= 1 + 0.9 * (1 - weight); }
      if (i === YOU && mode === "blend") { gold = 1 - ease(frame, 88, 112, 0, 1); radius *= 1 + 0.9 * (1 - weight) * gold; }
      if (x < -radius || x > 1920 + radius || y < -radius || y > 1080 + radius) return;
      // Dots behind the title are dimmed so the words stay readable.
      const behindTitle = mode === "answer" ? 0 : 0.88 * interpolate(x, [820, 1080], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) * Math.min(1, weight * 40);
      pen.fillStyle = mix(REST.map((v, c) => v + (GROUND_RGB[c] - v) * behindTitle), GOLD, gold);
      pen.beginPath();
      pen.arc(x, y, radius, 0, 2 * Math.PI);
      pen.fill();
    });
  }, [frame, mode]);
  return <canvas ref={ref} width={1920} height={1080} />;
}
