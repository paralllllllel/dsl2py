// Simple icon components using text/emoji
export function X({ size = 24 }: { size?: number }) {
  return <span style={{ fontSize: size, lineHeight: 1 }}>✕</span>;
}

export function Plus({ size = 24 }: { size?: number }) {
  return <span style={{ fontSize: size, lineHeight: 1 }}>+</span>;
}

export function Save({ size = 24 }: { size?: number }) {
  return <span style={{ fontSize: size - 8, lineHeight: 1 }}>💾</span>;
}

export function ArrowLeft({ size = 24 }: { size?: number }) {
  return <span style={{ fontSize: size - 8, lineHeight: 1 }}>←</span>;
}

export function Play({ size = 24 }: { size?: number }) {
  return <span style={{ fontSize: size - 8, lineHeight: 1 }}>▶</span>;
}