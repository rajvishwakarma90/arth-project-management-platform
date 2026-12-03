/*
 * END-TO-END SMOKE TEST - clicks through the real app in a real browser.
 *
 * It uses headless Chrome through the Chrome DevTools Protocol (CDP), with
 * only Node's built-in fetch + WebSocket, so no extra packages are needed.
 *
 * Needs: backend on :8000, frontend dev server on :5173, Google Chrome.
 * Run:   node e2e/smoke-test.mjs
 */
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const APP = process.env.APP_URL || "http://localhost:5173";
const API = process.env.API_URL || "http://localhost:8000";
const CHROME = process.env.CHROME_PATH || "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const PORT = 9333;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const results = [];
const jsErrors = [];

// ---------------------------------------------------------------- browser
const profileDir = mkdtempSync(join(tmpdir(), "arth-e2e-"));
const chrome = spawn(CHROME, [
  "--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profileDir}`,
  "--no-first-run", "--window-size=1280,900", "about:blank",
]);

async function connect() {
  for (let i = 0; i < 40; i++) {
    try {
      const pages = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const page = pages.find((p) => p.type === "page");
      if (page) return page.webSocketDebuggerUrl;
    } catch { /* chrome still starting */ }
    await sleep(250);
  }
  throw new Error("Chrome did not start");
}

const ws = new WebSocket(await connect());
await new Promise((resolve) => ws.addEventListener("open", resolve, { once: true }));

let nextId = 1;
const pending = new Map();
ws.addEventListener("message", (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) {
    pending.get(msg.id)(msg);
    pending.delete(msg.id);
  } else if (msg.method === "Runtime.exceptionThrown") {
    jsErrors.push(msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text);
  } else if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") {
    jsErrors.push(msg.params.args.map((a) => a.value ?? a.description).join(" "));
  }
});

function send(method, params = {}) {
  const id = nextId++;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve) => pending.set(id, resolve));
}

async function evaluate(expression) {
  const res = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (res.result?.exceptionDetails) throw new Error(res.result.exceptionDetails.text);
  return res.result?.result?.value;
}

async function waitFor(expression, label, timeout = 8000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    try {
      if (await evaluate(expression)) return;
    } catch { /* page navigating */ }
    await sleep(150);
  }
  throw new Error(`Timed out waiting for: ${label}`);
}

const hasText = (text) => `document.body && document.body.innerText.includes(${JSON.stringify(text)})`;

async function goto(path) {
  await send("Page.navigate", { url: APP + path });
  await waitFor("document.readyState === 'complete'", `load ${path}`);
}

/* Set an input's value the way React notices it (native setter + input event) */
async function fill(selector, value) {
  // wait until the element exists (the page may still be loading data)
  await waitFor(`!!document.querySelector(${JSON.stringify(selector)})`, `element ${selector}`).catch(() => {});
  const ok = await evaluate(`(() => {
    const el = document.querySelector(${JSON.stringify(selector)});
    if (!el) return false;
    const proto = el.tagName === "SELECT" ? HTMLSelectElement.prototype
      : el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(el, ${JSON.stringify(value)});
    el.dispatchEvent(new Event(el.tagName === "SELECT" ? "change" : "input", { bubbles: true }));
    return true;
  })()`);
  if (!ok) throw new Error(`Element not found: ${selector}`);
}

async function click(selector, text) {
  const find = `[...document.querySelectorAll(${JSON.stringify(selector)})]${
    text ? `.find((e) => e.innerText.trim().includes(${JSON.stringify(text)}))` : "[0]"
  }`;
  await waitFor(`!!(${find})`, `clickable ${selector} ${text || ""}`).catch(() => {});
  const ok = await evaluate(`(() => {
    const el = ${find};
    if (!el) return false;
    el.click();
    return true;
  })()`);
  if (!ok) throw new Error(`Clickable not found: ${selector} ${text || ""}`);
}

/* Simulate dragging a Kanban card (found by its text) onto a column */
async function drag(cardText, columnStatus) {
  await waitFor(`[...document.querySelectorAll(".kanban-card")].some((c) => c.innerText.includes(${JSON.stringify(cardText)}))`, "kanban card");
  const ok = await evaluate(`(async () => {
    const card = [...document.querySelectorAll(".kanban-card")].find((c) => c.innerText.includes(${JSON.stringify(cardText)}));
    const column = document.querySelector('section[aria-label="${columnStatus} column"]');
    if (!card || !column) return false;
    const dt = new DataTransfer();
    const fire = (el, type) => el.dispatchEvent(new DragEvent(type, { bubbles: true, cancelable: true, dataTransfer: dt }));
    fire(card, "dragstart");
    await new Promise((r) => setTimeout(r, 50));
    fire(column, "dragover");
    fire(column, "drop");
    fire(card, "dragend");
    return true;
  })()`);
  if (!ok) throw new Error(`Could not drag "${cardText}" to ${columnStatus}`);
}

const cardInColumn = (text, status) =>
  `[...document.querySelectorAll('section[aria-label="${status} column"] .kanban-card')].some((c) => c.innerText.includes(${JSON.stringify(text)}))`;

async function step(name, fn) {
  try {
    await fn();
    results.push(["PASS", name]);
  } catch (error) {
    results.push(["FAIL", `${name} -> ${error.message}`]);
  }
}

// ---------------------------------------------------------------- scenario
await send("Runtime.enable");
await send("Page.enable");

const stamp = Date.now();
const owner = { name: "Owner Smoke", email: `owner_${stamp}@test.com`, password: "Password123" };
const teammate = { name: "Teammate Smoke", email: `mate_${stamp}@test.com`, password: "Password123" };

// teammate is created through the API (only needs to exist)
const reg = await fetch(`${API}/api/auth/register`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(teammate),
}).then((r) => r.json());
const teammateId = reg.data.id;
const teammateToken = (await fetch(`${API}/api/auth/login`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email: teammate.email, password: teammate.password }),
}).then((r) => r.json())).data.access_token;

// a due date one week from today (YYYY-MM-DD) - required for new tasks
const dueDate = new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10);

// outsider: a registered user who is never added to the project
const outsider = { name: "Outsider Smoke", email: `outsider_${stamp}@test.com`, password: "Password123" };
await fetch(`${API}/api/auth/register`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(outsider),
});

await step("Unauthenticated user is redirected to /login", async () => {
  await goto("/projects");
  await waitFor("location.pathname === '/login'", "redirect to login");
});

await step("Register validation shows field errors", async () => {
  await goto("/register");
  await fill("input[name=name]", "A");
  await fill("input[name=password]", "short");
  await click("button", "Register");
  await waitFor(hasText("Name must be at least 2 characters"), "name error");
});

await step("Register a new user through the form -> dashboard", async () => {
  await fill("input[name=name]", owner.name);
  await fill("input[name=email]", owner.email);
  await fill("input[name=password]", owner.password);
  await fill("input[name=confirm]", owner.password);
  await click("button", "Register");
  await waitFor(hasText("Hello, Owner Smoke"), "dashboard greeting");
  await waitFor(hasText("Total projects"), "stat cards");
});

let projectPath = "";
await step("Create a project from the Projects page", async () => {
  await goto("/projects");
  await waitFor(hasText("No projects yet"), "empty state");
  await click("button", "New project");
  await fill(".modal input", "Smoke Test Website");
  await fill(".modal textarea", "Created by the e2e smoke test");
  await click(".modal button[type=submit]");
  await waitFor("/^\\/projects\\/\\d+$/.test(location.pathname)", "project details url");
  await waitFor(hasText("Smoke Test Website"), "project title");
  projectPath = await evaluate("location.pathname");
});

await step("Owner adds a member by email", async () => {
  await fill(".add-member input", teammate.email);
  await click(".add-member button");
  await waitFor(hasText("added to the project"), "success toast");
  await waitFor(hasText("Members (2)"), "member count");
});

await step("Adding an unknown email shows the API error", async () => {
  await fill(".add-member input", `nobody_${stamp}@test.com`);
  await click(".add-member button");
  await waitFor(hasText("No registered user found with this email"), "404 message");
});

await step("Changing the invite email clears the old error", async () => {
  await fill(".add-member input", "");
  await waitFor(`!(${hasText("No registered user found with this email")})`, "error removed");
});

await step("Documents: owner's javascript: link is blocked, an https link is added", async () => {
  await fill(".add-doc input[name=title]", "Website SOW");
  await fill(".add-doc input[name=url]", "javascript:alert(1)");
  await click(".add-doc button", "Add");
  await waitFor(hasText("Link must be a valid https:// URL"), "https-only message");
  await fill(".add-doc input[name=url]", "https://drive.google.com/file/d/smoke/view");
  await fill(".add-doc select[name=doc_type]", "SOW");
  await click(".add-doc button", "Add");
  await waitFor(hasText("Documents (1)"), "document listed");
  const rel = await evaluate(`document.querySelector(".doc-link").getAttribute("rel")`);
  if (rel !== "noopener noreferrer") throw new Error(`link rel is ${rel}`);
});

await step("Create a task assigned to the teammate", async () => {
  await click("button", "New task");
  await fill(".modal input[name=title]", "Smoke test task");
  await fill(".modal select[name=assignee_id]", String(teammateId));
  await fill(".modal select[name=priority]", "High");
  await fill(".modal input[name=due_date]", dueDate); // required field
  await click(".modal button[type=submit]");
  await waitFor(hasText("Task created"), "task created message");
  await waitFor(hasText("Smoke test task"), "task in list");
});

await step("Kanban: drag the card from Todo to In Progress", async () => {
  await drag("Smoke test task", "In Progress");
  await waitFor(hasText("moved to In Progress"), "move toast");
  await waitFor(cardInColumn("Smoke test task", "In Progress"), "card in In Progress column");
});

await step("Kanban: dropping on Completed without description is refused (422) and card jumps back", async () => {
  await drag("Smoke test task", "Completed");
  await waitFor(hasText("Missing required information: description"), "rule error toast");
  await waitFor(cardInColumn("Smoke test task", "In Progress"), "card back in In Progress");
});

await step("Task details: completing without description shows 422 rule", async () => {
  await click("a.kanban-title", "Smoke test task");
  await waitFor("/^\\/tasks\\/\\d+$/.test(location.pathname)", "task details url");
  await fill("select[aria-label='Change status']", "Completed");
  await waitFor(hasText("Missing required information: description"), "completion rule error");
});

await step("Owner cannot delete a task that is In Progress (button hidden)", async () => {
  await waitFor(hasText("Details"), "details loaded");
  const hasDelete = await evaluate(`[...document.querySelectorAll("button")].some((b) => b.innerText.trim() === "Delete")`);
  if (hasDelete) throw new Error("Delete button should be hidden");
});

await step("Edit task: add description", async () => {
  await click("button", "Edit");
  await fill(".modal textarea[name=description]", "Now it has a description");
  await click(".modal button[type=submit]");
  await waitFor(hasText("Task updated"), "update message");
  await fill("select[aria-label='Change status']", "Completed");
  await waitFor(hasText("Status changed to Completed"), "completed");
});

await step("Tasks page: search + filter finds the task", async () => {
  await goto("/tasks");
  await fill("input[type=search]", "smoke");
  await fill("select[aria-label=Status]", "Completed");
  await waitFor(hasText("Smoke test task"), "task in filtered list");
  await fill("select[aria-label=Status]", "Todo");
  await waitFor(hasText("No tasks match these filters"), "empty filtered list");
});

await step("Dashboard shows updated numbers", async () => {
  await goto("/");
  await waitFor(hasText("100%"), "completion rate 100%");
});

await step("Notifications page loads", async () => {
  await goto("/notifications");
  await waitFor(hasText("Notifications"), "page title");
});

await step("Added teammate got a 'You were added to project' notification", async () => {
  const res = await fetch(`${API}/api/notifications`, { headers: { Authorization: `Bearer ${teammateToken}` } }).then((r) => r.json());
  const added = res.data.items.filter((n) => n.event_type === "member_added");
  if (added.length !== 1) throw new Error(`expected 1 member_added notification, got ${added.length}`);
  if (!added[0].subject.includes("You were added to project")) throw new Error(added[0].subject);
});

await step("Unknown page shows 404 page", async () => {
  await goto("/does-not-exist");
  await waitFor(hasText("Page not found"), "404 text");
});

await step("Logout returns to login and protects pages again", async () => {
  await goto(projectPath);
  await click("button[aria-label=Logout]");
  await click(".modal button", "Logout"); // confirm dialog
  await waitFor("location.pathname === '/login'", "login page");
  await goto("/");
  await waitFor("location.pathname === '/login'", "still protected");
});

await step("Login through the form", async () => {
  await fill("input[type=email]", owner.email);
  await fill("input[autocomplete=current-password]", owner.password);
  await click("button", "Log in");
  await waitFor(hasText("Hello, Owner Smoke"), "dashboard after login");
});

await step("Outsider opening the project link sees 403, and 'Try again' keeps the message (no blank page)", async () => {
  // log out the owner, log in as a user who is NOT in the project
  await click("button[aria-label=Logout]");
  await click(".modal button", "Logout");
  await waitFor("location.pathname === '/login'", "login page");
  await fill("input[type=email]", outsider.email);
  await fill("input[autocomplete=current-password]", outsider.password);
  await click("button", "Log in");
  await waitFor(hasText("Hello, Outsider Smoke"), "outsider dashboard");

  await goto(projectPath);
  await waitFor(hasText("Only project members can view this project"), "403 message");
  await click("button", "Try again");
  await sleep(300);
  await waitFor(hasText("Only project members can view this project"), "403 message after retry");
});

await step("Unread badge: teammate sees a count, opening one lowers it, 'Mark all as read' clears it", async () => {
  // switch user: outsider -> teammate (who got emails about the task + being added)
  await click("button[aria-label=Logout]");
  await click(".modal button", "Logout");
  await waitFor("location.pathname === '/login'", "login page");
  await fill("input[type=email]", teammate.email);
  await fill("input[autocomplete=current-password]", teammate.password);
  await click("button", "Log in");
  await waitFor(hasText("Hello, Teammate Smoke"), "teammate dashboard");

  const badge = `Number((document.querySelector(".nav-badge")?.innerText || "0").replace("+", ""))`;
  await waitFor(`${badge} > 0`, "red badge with a number");
  const before = await evaluate(badge);

  await goto("/notifications");
  await waitFor("document.querySelectorAll('.notification.unread').length > 0", "unread items highlighted");
  await click(".notification.unread .notification-head"); // open the first unread one
  await waitFor(`${badge} === ${before - 1} || (${before} > 9)`, "badge goes down by one");

  await click("button", "Mark all as read");
  await waitFor("!document.querySelector('.nav-badge')", "badge gone");
  await waitFor("document.querySelectorAll('.notification.unread').length === 0", "no unread items");
});

await step("Documents: a member sees the link but no add form or remove buttons", async () => {
  await goto(projectPath);
  await waitFor(hasText("Website SOW"), "document visible to member");
  const ownerControls = await evaluate(`!!document.querySelector(".add-doc") || !!document.querySelector(".doc-list .icon-btn")`);
  if (ownerControls) throw new Error("member can see owner-only document controls");
});

await step("Activity tab: the project timeline shows who did what, with a 12-hour time", async () => {
  await goto(`${projectPath}?view=activity`);
  await waitFor(hasText("Owner Smoke created the project"), "project created entry");
  await waitFor(hasText("Owner Smoke added Teammate Smoke to the project"), "member added entry");
  await waitFor(hasText('created task "Smoke test task" and assigned it to Teammate Smoke'), "task created entry");
  await waitFor(hasText('moved "Smoke test task" from Todo to In Progress'), "status change entry");
  const time = await evaluate(`document.querySelector(".activity-item .muted.small").innerText`);
  if (!/\d{1,2}:\d{2} (am|pm)/i.test(time)) throw new Error(`time is not 12-hour: ${time}`);
});

await step("Activity page: a deleted project stays in a former member's feed", async () => {
  // The owner creates a second project with the teammate in it, then deletes it (through the API)
  const ownerToken = (await fetch(`${API}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: owner.email, password: owner.password }),
  }).then((r) => r.json())).data.access_token;
  const auth = { "Content-Type": "application/json", Authorization: `Bearer ${ownerToken}` };
  const temp = (await fetch(`${API}/api/projects`, {
    method: "POST", headers: auth, body: JSON.stringify({ name: `Old project ${stamp}` }),
  }).then((r) => r.json())).data;
  await fetch(`${API}/api/projects/${temp.id}/members`, { method: "POST", headers: auth, body: JSON.stringify({ email: teammate.email }) });
  await fetch(`${API}/api/projects/${temp.id}`, { method: "DELETE", headers: auth });

  await click(".sidebar a[href='/activity']"); // the new sidebar link
  await waitFor("location.pathname === '/activity'", "activity page");
  await waitFor(hasText("Owner Smoke deleted the project"), "project deleted entry");
  await waitFor(hasText(`Old project ${stamp} (deleted)`), "deleted project name kept");
});

// ---------------------------------------------------------------- report
ws.close();
chrome.kill();
await sleep(500);
try { rmSync(profileDir, { recursive: true, force: true }); } catch { /* ignore */ }

for (const [status, name] of results) console.log(`${status}  ${name}`);
const ignorable = (e) => /status of 4\d\d/.test(e); // expected API errors in tests above
const realErrors = jsErrors.filter((e) => !ignorable(e));
console.log(`\nJavaScript errors: ${realErrors.length}`);
realErrors.forEach((e) => console.log("  - " + e));
const failed = results.filter(([s]) => s === "FAIL").length;
console.log(`\n${results.length - failed} passed, ${failed} failed`);
process.exit(failed || realErrors.length ? 1 : 0);
