export default function CineLogo({ size = 20 }: { size?: number } = {}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10" stroke="#C9A84C" strokeWidth="1.2" />
      <polygon points="10,8 16,12 10,16" fill="#C9A84C" />
    </svg>
  );
}
