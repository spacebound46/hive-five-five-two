import { useEffect, useRef } from 'react';

interface Speck {
  x: number;
  y: number;
  r: number;
  speed: number;
  alpha: number;
  phase: number;
  cyan: boolean;
}

function specks(): Speck[] {
  return Array.from({ length: 78 }, (_, i) => ({
    x: (i * 47) % 100 / 100,
    y: (i * 73) % 100 / 100,
    r: i < 14 ? 2.1 + (i % 4) * 0.7 : 0.7 + (i % 5) * 0.22,
    speed: 0.008 + (i % 7) * 0.003,
    alpha: i < 14 ? 0.07 : 0.18 + (i % 4) * 0.06,
    phase: (i % 11) * 0.4,
    cyan: i % 11 === 0,
  }));
}

/** Seeded dust, not market data. A single canvas, paused when the tab is hidden. */
export function ParticleField() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const dust = specks();
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0;
    let running = true;

    const draw = (time: number) => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.75);
      const width = window.innerWidth;
      const height = window.innerHeight;
      const pixelW = Math.floor(width * dpr);
      const pixelH = Math.floor(height * dpr);
      if (canvas.width !== pixelW || canvas.height !== pixelH) {
        canvas.width = pixelW;
        canvas.height = pixelH;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, width, height);
      for (const speck of dust) {
        const travel = (time * speck.speed) / 1000;
        const y = ((speck.y - travel) % 1 + 1) % 1;
        const x = ((speck.x + Math.sin(time / 5000 + speck.phase) * 0.012) % 1 + 1) % 1;
        ctx.beginPath();
        ctx.fillStyle = speck.cyan
          ? `rgba(143, 216, 230, ${speck.alpha})`
          : `rgba(231, 177, 90, ${speck.alpha})`;
        ctx.arc(x * width, y * height, speck.r, 0, Math.PI * 2);
        ctx.fill();
      }
      if (running && !reduce) raf = requestAnimationFrame(draw);
    };

    raf = requestAnimationFrame(draw);
    const onVisibility = () => {
      if (document.hidden) {
        running = false;
        cancelAnimationFrame(raf);
      } else if (!running && !reduce) {
        running = true;
        raf = requestAnimationFrame(draw);
      }
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      running = false;
      cancelAnimationFrame(raf);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, []);

  return <canvas ref={ref} className="particle-field" aria-hidden="true" />;
}

export function Texture() {
  return (
    <svg className="noise" aria-hidden="true">
      <filter id="hive-noise">
        <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" stitchTiles="stitch" />
      </filter>
      <rect width="100%" height="100%" filter="url(#hive-noise)" />
    </svg>
  );
}
