"use client";
import { animate, useInView } from "framer-motion";
import { useEffect, useRef, useState } from "react";

export function AnimatedCounter({
  to,
  prefix = "",
  suffix = "",
  precision = 0,
  duration = 2,
}: {
  to: number;
  prefix?: string;
  suffix?: string;
  precision?: number;
  duration?: number;
}) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const [current, setCurrent] = useState(0);

  useEffect(() => {
    if (!inView) return;
    const controls = animate(0, to, {
      duration,
      ease: "easeOut",
      onUpdate: (v) => setCurrent(v),
    });
    return () => controls.stop();
  }, [inView, to, duration]);

  const format = (v: number) => {
    if (Math.abs(to) >= 1e6) return `${prefix}${(v / 1e6).toFixed(2)}M${suffix}`;
    if (Math.abs(to) >= 1e3) return `${prefix}${(v / 1e3).toFixed(1)}K${suffix}`;
    return `${prefix}${v.toFixed(precision)}${suffix}`;
  };

  return <span ref={ref}>{format(current)}</span>;
}
