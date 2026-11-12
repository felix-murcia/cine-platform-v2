export default function CineLogo({ size = 20 }: { size?: number } = {}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10" stroke="var(--a-accent)" strokeWidth="1.5" />
      <polygon points="10,8 16,12 10,16" fill="var(--a-accent)" />
    </svg>
  );
}
