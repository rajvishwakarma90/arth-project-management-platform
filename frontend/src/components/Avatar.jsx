/*
 * Round avatar with the person's initials. The color is picked from the
 * name, so the same person always gets the same color everywhere.
 */
const COLORS = ["#6366f1", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899", "#14b8a6"];

function initials(name = "?") {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] || "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase() || "?";
}

function colorFor(name = "") {
  let hash = 0;
  for (const ch of name) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  return COLORS[hash % COLORS.length];
}

export default function Avatar({ name, size = 28, title }) {
  return (
    <span
      className="avatar"
      title={title || name}
      style={{ width: size, height: size, fontSize: size * 0.4, background: colorFor(name) }}
    >
      {initials(name)}
    </span>
  );
}

/** Overlapping avatars: "AS BM CI +2" */
export function AvatarStack({ users = [], max = 4, size = 28 }) {
  const shown = users.slice(0, max);
  const extra = users.length - shown.length;
  return (
    <span className="avatar-stack">
      {shown.map((u) => (
        <Avatar key={u.id ?? u.user_id ?? u.name} name={u.name} size={size} />
      ))}
      {extra > 0 && (
        <span className="avatar avatar-more" style={{ width: size, height: size, fontSize: size * 0.38 }}>
          +{extra}
        </span>
      )}
    </span>
  );
}
