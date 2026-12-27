// One dot per patient. An answer of N lights up N dots, chosen at random: the page is only told the number.
import { useEffect, useRef } from "react";

const DURATION = 900;   // milliseconds to light the dots

// A fixed shuffle, so the crowd looks the same on every visit.
function shuffled(size) {
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const order = Array.from({ length: size }, (_, i) => i);
  for (let i = size - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  return { order, nudge: order.map(() => [random() - 0.5, random() - 0.5]) };
}

export default function Crowd({ total, lit = 0, refused = false }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const { order, nudge } = shuffled(total);
    const style = getComputedStyle(canvas);
    const [rest, bright, dim] = ["--dot", "--gold", "--dot-dim"].map((name) => style.getPropertyValue(name));
    let frame;

    function draw(share) {
      const { clientWidth: width, clientHeight: height } = canvas;
      if (!width) return;   // this page is hidden
      const scale = window.devicePixelRatio || 1;
      canvas.width = width * scale;
      canvas.height = height * scale;
      const pen = canvas.getContext("2d");
      pen.scale(scale, scale);
      const columns = Math.ceil(Math.sqrt(total * width / height));
      const [stepX, stepY] = [width / columns, height / Math.ceil(total / columns)];
      const radius = Math.min(stepX, stepY) * 0.33;
      const shown = Math.round(lit * share);
      order.forEach((spot, i) => {
        const x = (spot % columns + 0.5 + nudge[i][0] * 0.4) * stepX;
        const y = (Math.floor(spot / columns) + 0.5 + nudge[i][1] * 0.4) * stepY;
        pen.fillStyle = refused ? dim : i < shown ? bright : rest;
        pen.beginPath();
        pen.arc(x, y, i < shown ? radius * 1.35 : radius, 0, 2 * Math.PI);
        pen.fill();
      });
    }

    const still = !lit || matchMedia("(prefers-reduced-motion: reduce)").matches;
    const start = performance.now();
    function step(now) {
      const share = still ? 1 : Math.min(1, Math.max(0, now - start) / DURATION);
      draw(share);
      if (share < 1) frame = requestAnimationFrame(step);
    }
    frame = requestAnimationFrame(step);
    let first = true;   // an observer always fires once at the start; ignore that one
    const watcher = new ResizeObserver(() => {
      if (!first) { cancelAnimationFrame(frame); draw(1); }
      first = false;
    });
    watcher.observe(canvas);
    return () => { cancelAnimationFrame(frame); watcher.disconnect(); };
  }, [total, lit, refused]);

  const label = refused ? "The crowd, with nobody highlighted" : `${lit} of ${total} dots highlighted`;
  return <canvas ref={canvasRef} className="crowd" role="img" aria-label={label} />;
}
