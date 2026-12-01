/*
 * Split-screen frame for the Login and Register pages:
 * brand panel on the left, the form on the right (stacked on phones).
 */
import Icon from "./Icon";
import { Logo } from "./Layout";

const FEATURES = [
  { icon: "board", title: "Kanban boards", text: "Drag tasks from Todo to Done" },
  { icon: "shield", title: "Policy-based access", text: "Every action checked by clear rules" },
  { icon: "mail", title: "Email notifications", text: "Your team knows when work moves" },
];

export default function AuthShell({ children }) {
  return (
    <div className="auth-shell">
      <aside className="auth-brand">
        <Logo />
        <div className="auth-brand-body">
          <h2>Plan, track and ship projects together.</h2>
          <p>A lightweight project management platform for small teams.</p>
          <ul className="auth-features">
            {FEATURES.map((f) => (
              <li key={f.title}>
                <span className="auth-feature-icon">
                  <Icon name={f.icon} />
                </span>
                <div>
                  <strong>{f.title}</strong>
                  <span>{f.text}</span>
                </div>
              </li>
            ))}
          </ul>
        </div>
        <span className="auth-brand-foot">ARTH Project Management Platform</span>
      </aside>
      <main className="auth-main">{children}</main>
    </div>
  );
}
