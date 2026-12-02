import Image from "next/image";

/**
 * The BridgeDay logo as a picture (an SVG traced from the designer's file; see /branding).
 * `full` = symbol beside the name, for headers. `symbol` = just the calendar-and-bridge.
 * Height sets the size; width follows each file's shape. `unoptimized` because an SVG is
 * already as small and sharp as it gets: there's nothing for Next's image resizer to do.
 */
const FILES = {
  full: { src: "/brand/bridgeday-logo-horizontal.svg", ratio: 6535 / 1520 },
  symbol: { src: "/brand/bridgeday-symbol.svg", ratio: 2860 / 1520 },
};

export default function Logo({ kind = "full", height = 32, className = "" }: { kind?: keyof typeof FILES; height?: number; className?: string }) {
  const file = FILES[kind];
  return (
    <Image
      src={file.src}
      alt={kind === "full" ? "BridgeDay" : ""}
      width={Math.round(height * file.ratio)}
      height={height}
      unoptimized
      priority
      className={className}
    />
  );
}
