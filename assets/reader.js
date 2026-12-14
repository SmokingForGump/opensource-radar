"use strict";

const contents = document.querySelector(".contents details");
const compact = matchMedia("(max-width: 1120px)");
function setContentsMode() {
  contents.open = !compact.matches;
}
setContentsMode();
compact.addEventListener("change", setContentsMode);

const links = [...contents.querySelectorAll("a")];
const sections = links.map(link => document.querySelector(link.hash));
let current;
function markSection() {
  const next = sections.filter(section => section.getBoundingClientRect().top <= 110).pop() || sections[0];
  if (current === next) return;
  current = next;
  for (const link of links) {
    if (link.hash === "#" + next.id) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}
contents.addEventListener("click", event => {
  if (compact.matches && event.target.closest("a")) contents.open = false;
});
document.addEventListener("scroll", markSection, {passive: true});
markSection();

for (const wrapper of document.querySelectorAll(".comparison")) {
  const rows = [...wrapper.querySelectorAll("tbody tr")];
  const groups = [...new Set(rows.map(row => row.dataset.group).filter(Boolean))];
  if (groups.length < 2) continue;
  const filters = document.createElement("div");
  filters.className = "filters";
  filters.setAttribute("role", "group");
  filters.setAttribute("aria-label", "按分类筛选项目");
  for (const group of ["", ...groups]) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = group || "全部";
    button.setAttribute("aria-pressed", String(!group));
    button.addEventListener("click", () => {
      for (const option of filters.children) option.setAttribute("aria-pressed", String(option === button));
      for (const row of rows) row.hidden = Boolean(group && row.dataset.group !== group);
    });
    filters.append(button);
  }
  wrapper.prepend(filters);
}

const fingerprint = document.querySelector('meta[name="radar-content-sha256"]').content;
document.querySelectorAll(".lab").forEach((lab, index) => {
  const key = "radar-lab:" + fingerprint + ":" + index;
  const tasks = [...lab.querySelectorAll("input")];
  const output = lab.querySelector("output");
  const copy = lab.querySelector("button");
  const update = () => {
    output.textContent = "已完成 " + tasks.filter(task => task.checked).length + " / " + tasks.length;
  };
  try {
    const saved = JSON.parse(localStorage.getItem(key) || "[]");
    tasks.forEach((task, n) => task.checked = saved[n] === true);
  } catch { /* Progress is session-only when storage is unavailable. */ }
  update();
  lab.querySelector(".tools").hidden = false;
  lab.addEventListener("change", () => {
    update();
    try {
      localStorage.setItem(key, JSON.stringify(tasks.map(task => task.checked)));
    } catch { /* The checklist still works without persistence. */ }
  });
  copy.addEventListener("click", async () => {
    const text = tasks.map(task => (task.checked ? "[x] " : "[ ] ") + task.nextElementSibling.textContent).join("\n\n");
    try {
      await navigator.clipboard.writeText(text);
      copy.textContent = "已复制";
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(lab.querySelector("ul"));
      copy.textContent = "已选中，请手动复制";
    }
    setTimeout(() => copy.textContent = "复制计划", 2500);
  });
});
