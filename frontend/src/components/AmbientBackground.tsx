import React from "react";

const PARTICLES = [
  { top: "12%", left: "18%", size: 4, delay: "0s", color: "bg-blue-400/30" },
  { top: "28%", left: "78%", size: 5, delay: "2s", color: "bg-cyan-400/25" },
  { top: "55%", left: "34%", size: 3, delay: "4s", color: "bg-purple-400/30" },
  { top: "74%", left: "86%", size: 4, delay: "1s", color: "bg-blue-400/25" },
  { top: "84%", left: "16%", size: 5, delay: "3s", color: "bg-cyan-400/20" },
  { top: "40%", left: "62%", size: 3, delay: "5s", color: "bg-purple-400/25" },
];

export const AmbientBackground: React.FC = () => {
  return (
    <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#070B18]">
      {/* Layered radial gradients */}
      <div
        className="absolute -left-40 -top-40 h-[560px] w-[560px] rounded-full opacity-35 blur-[130px]"
        style={{
          background: "radial-gradient(circle, rgba(37,99,235,0.55) 0%, rgba(7,11,24,0) 72%)",
        }}
      />
      <div
        className="absolute right-[-120px] top-[12%] h-[520px] w-[520px] rounded-full opacity-30 blur-[130px]"
        style={{
          background: "radial-gradient(circle, rgba(139,92,246,0.48) 0%, rgba(7,11,24,0) 70%)",
        }}
      />
      <div
        className="absolute bottom-[-160px] left-[32%] h-[480px] w-[480px] rounded-full opacity-25 blur-[130px]"
        style={{
          background: "radial-gradient(circle, rgba(6,182,212,0.45) 0%, rgba(7,11,24,0) 72%)",
        }}
      />

      {/* Faint technology grid */}
      <div className="tech-grid-bg absolute inset-0 opacity-80" />

      {/* Subtle floating particles */}
      {PARTICLES.map((p, idx) => (
        <span
          key={idx}
          className={`absolute rounded-full ${p.color} animate-float`}
          style={{
            top: p.top,
            left: p.left,
            width: `${p.size}px`,
            height: `${p.size}px`,
            animationDelay: p.delay,
          }}
        />
      ))}
    </div>
  );
};
