function taskOptions() {
  const choose = (key, label) => "<label>" + label + '<select name="' + key +
    '"><option value="">None</option>' + R.tasks.filter(t => !t.parent &&
    (key !== "parent" || t.status !== "Done")).map(t => '<option value="' + t.id +
      '">#' + t.id + " · " + esc(t.body.slice(0,60)) + "</option>").join("") + "</select></label>";
  return '<details><summary>Priority, milestones and dependencies</summary>' +
    '<div class="two">' + input("priority","Priority","Normal",["High","Normal","Low"]) +
    input("milestone","Milestone","No",["No","Yes"]) +
    choose("parent","Subtask of") + choose("prerequisite","Wait for") +
    "</div><small>Set dependencies on parent tasks. Milestones need a due date.</small></details>";
}
function studioProgress(deadline, state) {
  const tasks = R.tasks, open = tasks.filter(t => t.status !== "Done");
  const overdue = open.filter(t => t.due && t.due < today());
  const missed = overdue.filter(t => t.milestone);
  const health = ["Completed","Closed","Disputed"].includes(state) ? state :
    deadline < today() ? "Past deadline" : missed.length ? "Milestone overdue" :
    overdue.length ? "Tasks overdue" : !tasks.length ? "No tasks yet" :
    !open.length ? "Tasks complete" : "On schedule";
  const ordered = [...tasks].sort((a,b) => (a.due || "~").localeCompare(b.due || "~"));
  return '<div class="stack"><h3>Campusly Studio</h3>' +
    row(tag(owner() ? "Creator" : "Contributor"), tag(health), tag(open.length + " open"),
      tag(overdue.length + " overdue"), tag(missed.length + " late milestones")) +
    (tasks.length ? '<progress aria-label="Completed tasks" max="' + tasks.length +
      '" value="' + (tasks.length - open.length) + '"></progress>' +
      '<details><summary>Completion checklist and due dates</summary>' +
      ordered.map(t => '<p>' + (t.status === "Done" ? "✓ " : "○ ") + esc(t.due || "Undated") +
        " · " + esc(t.body) + " · " + esc(t.status) + "</p>").join("") + "</details>" : "") +
    "</div>";
}
function studioBoard(active) {
  const lanes = ["To do", "Doing", "Done"];
  const rank = ["High","Normal","Low"];
  return '<div class="board studio">' + lanes.map(status =>
    '<section class="card stack" data-lane="' + status + '"><b>' + status + '</b>' +
    R.tasks.filter(t => t.status === status)
      .sort((a,b) => rank.indexOf(a.priority) - rank.indexOf(b.priority) ||
        (a.due || "~").localeCompare(b.due || "~"))
      .map(t => '<article class="line stack" data-task="' + t.id + '" draggable="' + active + '">' +
        row(tag("#" + t.id), tag(t.priority), t.milestone ? tag("Milestone") : "") +
        '<strong>' + esc(t.body) + '</strong><small>' + esc(t.due || "No due date") +
        (t.parent ? " · Part of #" + t.parent : "") +
        (t.prerequisite ? " · After #" + t.prerequisite : "") + "</small>" +
        (active ? row(...lanes.filter(n => n !== status).map(n =>
          btn("move:" + t.id + ":" + n, n, "arrow-right", "active"))) : "") +
        "</article>").join("") + "</section>").join("") + "</div>";
}
let draggedTask;
document.addEventListener("dragstart", e => {
  draggedTask = e.target.closest('.studio [data-task][draggable="true"]');
  if (draggedTask) e.dataTransfer.setData("text/plain", draggedTask.dataset.task);
});
document.addEventListener("dragover", e => {
  if (draggedTask?.isConnected && e.target.closest(".studio [data-lane]")) e.preventDefault();
});
document.addEventListener("dragend", () => { draggedTask = null; });
document.addEventListener("drop", e => {
  const lane = e.target.closest(".studio [data-lane]");
  if (!lane || !draggedTask?.isConnected) return;
  e.preventDefault();
  const id = draggedTask.dataset.task;
  draggedTask = null;
  run(() => actions.move(id, lane.dataset.lane));
});
