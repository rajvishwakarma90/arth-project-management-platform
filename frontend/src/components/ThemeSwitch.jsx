/*
 * Three-button theme switch:  [☀ Light] [☾ Dark] [🖥 System]
 * Works like radio buttons - exactly one is selected.
 */
import useTheme from "../hooks/useTheme";
import Icon from "./Icon";

const OPTIONS = [
  { value: "light", label: "Light", icon: "sun" },
  { value: "dark", label: "Dark", icon: "moon" },
  { value: "system", label: "System", icon: "monitor" },
];

export default function ThemeSwitch() {
  const { preference, setPreference } = useTheme();

  return (
    <div className="theme-switch" role="radiogroup" aria-label="Theme">
      {OPTIONS.map((option) => (
        <button
          key={option.value}
          type="button"
          role="radio"
          aria-checked={preference === option.value}
          className={preference === option.value ? "active" : ""}
          onClick={() => setPreference(option.value)}
          title={option.value === "system" ? "Follow your device setting" : `${option.label} mode`}
        >
          <Icon name={option.icon} />
          <span>{option.label}</span>
        </button>
      ))}
    </div>
  );
}
