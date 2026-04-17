"use client";
import { useEffect, useState } from "react";

interface Particle {
  id: number;
  x: number;
  type: "coin" | "bill" | "dollar";
  delay: number;
  duration: number;
  size: number;
}

function CoinSVG({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" fill="none">
      <ellipse cx="20" cy="20" rx="18" ry="18" fill="url(#coinGrad)" />
      <ellipse cx="20" cy="20" rx="14" ry="14" fill="none" stroke="#b45309" strokeWidth="1.5" />
      <text x="20" y="25" textAnchor="middle" fontSize="14" fontWeight="bold" fill="#92400e">$</text>
      <defs>
        <radialGradient id="coinGrad" cx="35%" cy="35%">
          <stop offset="0%"   stopColor="#fde68a"/>
          <stop offset="50%"  stopColor="#f59e0b"/>
          <stop offset="100%" stopColor="#b45309"/>
        </radialGradient>
      </defs>
    </svg>
  );
}

function BillSVG({ size }: { size: number }) {
  const w = size * 1.7;
  const h = size;
  return (
    <svg width={w} height={h} viewBox="0 0 68 40" fill="none">
      <rect x="1" y="1" width="66" height="38" rx="4" fill="url(#billGrad)" stroke="#15803d" strokeWidth="1"/>
      <rect x="6" y="6" width="56" height="28" rx="2" fill="none" stroke="#16a34a" strokeWidth="0.8" strokeDasharray="3 2"/>
      <text x="34" y="24" textAnchor="middle" fontSize="16" fontWeight="bold" fill="#14532d">$</text>
      <circle cx="10" cy="20" r="5" fill="#bbf7d0"/>
      <circle cx="58" cy="20" r="5" fill="#bbf7d0"/>
      <defs>
        <linearGradient id="billGrad" x1="0" y1="0" x2="68" y2="40">
          <stop offset="0%"   stopColor="#dcfce7"/>
          <stop offset="100%" stopColor="#bbf7d0"/>
        </linearGradient>
      </defs>
    </svg>
  );
}

function DollarSignSVG({ size }: { size: number }) {
  return (
    <svg width={size} height={size * 1.4} viewBox="0 0 30 42" fill="none">
      <text x="15" y="34" textAnchor="middle" fontSize="36" fontWeight="900"
        fill="url(#dGrad)" opacity="0.85">$</text>
      <defs>
        <linearGradient id="dGrad" x1="0" y1="0" x2="0" y2="42">
          <stop offset="0%"   stopColor="#4ade80"/>
          <stop offset="100%" stopColor="#16a34a"/>
        </linearGradient>
      </defs>
    </svg>
  );
}

export default function MoneyAnimation() {
  const [particles, setParticles] = useState<Particle[]>([]);

  useEffect(() => {
    const types: Particle["type"][] = ["coin", "coin", "coin", "bill", "dollar", "coin", "bill"];
    const initial: Particle[] = Array.from({ length: 14 }, (_, i) => ({
      id: i,
      x: 5 + Math.random() * 90,
      type: types[i % types.length],
      delay: Math.random() * 4,
      duration: 3 + Math.random() * 3,
      size: 22 + Math.random() * 18,
    }));
    setParticles(initial);
  }, []);

  return (
    <div className="relative w-full h-64 overflow-hidden pointer-events-none select-none" aria-hidden>
      {/* Central hero SVG */}
      <div className="absolute inset-0 flex items-center justify-center">
        <svg width="220" height="220" viewBox="0 0 220 220" fill="none" className="opacity-20 dark:opacity-10">
          <circle cx="110" cy="110" r="100" stroke="#22c55e" strokeWidth="1" strokeDasharray="8 4"/>
          <circle cx="110" cy="110" r="70"  stroke="#22c55e" strokeWidth="0.5" strokeDasharray="4 6"/>
          <circle cx="110" cy="110" r="40"  fill="#22c55e" opacity="0.15"/>
        </svg>
      </div>

      {/* Central big coin */}
      <div
        className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2"
        style={{ animation: "dollarPulse 3s ease-in-out infinite" }}
      >
        <svg width="80" height="80" viewBox="0 0 80 80" fill="none">
          <circle cx="40" cy="40" r="38" fill="url(#bigCoinGrad)"/>
          <circle cx="40" cy="40" r="30" fill="none" stroke="#b45309" strokeWidth="2"/>
          <circle cx="40" cy="40" r="32" fill="none" stroke="#fde68a" strokeWidth="1" opacity="0.6"/>
          <text x="40" y="51" textAnchor="middle" fontSize="30" fontWeight="900" fill="#78350f">$</text>
          <defs>
            <radialGradient id="bigCoinGrad" cx="30%" cy="30%">
              <stop offset="0%"   stopColor="#fef3c7"/>
              <stop offset="40%"  stopColor="#fbbf24"/>
              <stop offset="100%" stopColor="#92400e"/>
            </radialGradient>
          </defs>
        </svg>
      </div>

      {/* Floating particles */}
      {particles.map((p) => (
        <div
          key={p.id}
          className="absolute bottom-0"
          style={{
            left: `${p.x}%`,
            animation: `${p.type === "bill" ? "billFloat" : "coinFloat"} ${p.duration}s ease-in ${p.delay}s infinite`,
          }}
        >
          {p.type === "coin"   && <CoinSVG size={p.size} />}
          {p.type === "bill"   && <BillSVG size={p.size} />}
          {p.type === "dollar" && <DollarSignSVG size={p.size} />}
        </div>
      ))}

      {/* Glow overlay */}
      <div className="absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-[var(--bg)] to-transparent"/>
    </div>
  );
}
