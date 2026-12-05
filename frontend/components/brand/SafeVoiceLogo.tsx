import React from "react";

export type SafeVoiceLogoVariant = "primary" | "compact" | "icon" | "light" | "dark";

interface SafeVoiceLogoProps {
  variant?: SafeVoiceLogoVariant;
  className?: string;
}

export function SafeVoiceLogo({ variant = "primary", className = "" }: SafeVoiceLogoProps) {
  const isDark = variant === "dark";
  const showWordmark = variant !== "icon";
  const size = variant === "compact" || variant === "icon" ? 36 : 44;

  const darkAnchor = isDark ? "#090E21" : "#15224B";
  const lightAccent = isDark ? "#B8D4FF" : "#EEF6FF";
  const midTone = isDark ? "#2949A6" : "#6A93F8";
  const textColor = "#EEF6FF";

  const gradIdOuter = `sv-outer-${variant}`;
  const gradIdCenter = `sv-center-${variant}`;
  const gradIdHair = `sv-hair-${variant}`;

  return (
    <span className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <defs>
          {/* Outer bars: dark at top -> light at bottom */}
          <linearGradient id={gradIdOuter} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={darkAnchor} />
            <stop offset="55%" stopColor={midTone} />
            <stop offset="100%" stopColor={lightAccent} />
          </linearGradient>
          {/* Center bar: light at top -> dark at bottom */}
          <linearGradient id={gradIdCenter} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={lightAccent} />
            <stop offset="50%" stopColor={midTone} />
            <stop offset="100%" stopColor={darkAnchor} />
          </linearGradient>
          <linearGradient id={gradIdHair} x1="12" y1="8" x2="52" y2="56" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor={darkAnchor} />
            <stop offset="100%" stopColor={midTone} />
          </linearGradient>
        </defs>

        {/* Outer accent circles */}
        <circle cx="11" cy="32" r="4" fill={lightAccent} />
        <circle cx="53" cy="32" r="4" fill={lightAccent} />

        {/* Protective outer wave bars (dark top -> light bottom) */}
        <rect x="6" y="18" width="4" height="28" rx="2" fill={`url(#${gradIdOuter})`} />
        <rect x="54" y="18" width="4" height="28" rx="2" fill={`url(#${gradIdOuter})`} />

        {/* Center framing halo / hair silhouette (light top -> dark bottom) */}
        <path
          d="M32 8C20.5 8 14 16.5 14 28.5C14 38 17.5 46 22 51.5C24.5 54.5 28 56 32 56C36 56 39.5 54.5 42 51.5C46.5 46 50 38 50 28.5C50 16.5 43.5 8 32 8Z"
          fill={`url(#${gradIdHair})`}
        />

        {/* Woman's face profile & serene features */}
        <path
          d="M32 15C24.8 15 20.5 20.5 20.5 28.5C20.5 36.2 25.4 43.2 32 44.5C38.6 43.2 43.5 36.2 43.5 28.5C43.5 20.5 39.2 15 32 15Z"
          fill={lightAccent}
        />
        {/* Graceful hair sweep */}
        <path
          d="M20.5 27.5C22.5 21 27.5 18 33.5 18C38.5 18 42 21 43.5 25.5C41.5 19.2 37.2 14.5 32 14.5C26 14.5 21 19.5 20.5 27.5Z"
          fill={`url(#${gradIdCenter})`}
        />
        {/* Calm eyes */}
        <path
          d="M25.5 28.2C26.5 27.2 28.2 27.2 29.2 28.2"
          stroke={darkAnchor}
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        <path
          d="M34.8 28.2C35.8 27.2 37.5 27.2 38.5 28.2"
          stroke={darkAnchor}
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        {/* Subtle nose & confident lips */}
        <path
          d="M32 29.5V33.5"
          stroke={midTone}
          strokeWidth="1.4"
          strokeLinecap="round"
        />
        <path
          d="M29.2 37.2C30.8 38.4 33.2 38.4 34.8 37.2"
          stroke={darkAnchor}
          strokeWidth="1.7"
          strokeLinecap="round"
        />
      </svg>

      {showWordmark && (
        <span
          className={`font-bold tracking-tight ${variant === "compact" ? "text-base" : "text-xl"}`}
          style={{ color: textColor }}
        >
          SafeVoice
        </span>
      )}
    </span>
  );
}
