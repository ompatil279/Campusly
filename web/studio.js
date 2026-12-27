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

function sharedStudio() {
  const admin = R.creator === S.me.id;
  const role = admin ? "Creator" : R.contributor === S.me.id ? "Contributor" : "Team member";
  const writable = !["Closed","Disputed"].includes(R.state);
  return '<section class="card stack">' + row("<h3>Team notes</h3>", tag(role)) +
    (R.note ? '<div class="copy">' + esc(R.note.body) + "</div><small>" +
      esc(person(R.note.author).name) + " · " + stamp(R.note.stamp) + "</small>" : "") +
    (writable ? btn("teamNote","Edit team notes","pencil","active") : "") +
    row("<h3>Meetings</h3>",btn("calendar","Team calendar","calendar","active")) +
    (R.meetings.map(m => row("<b>" + esc(m.subject) + "</b>", tag(stamp(m.starts)),
      esc(m.minutes) + " min", writable && (admin || m.author === S.me.id) && m.starts*1000 > Date.now() ?
        btn("cancelMeet:" + m.id,"Cancel meeting") : "")).join("") || "<p>No meetings scheduled</p>") +
    (writable ? btn("meeting","Schedule meeting","calendar","active") : "") + "</section>";
}
actions.teamNote = () => modal("Shared team notes", '<form id="teamNote" data-version="' +
  (R.note?.version || 0) + '" data-room="' + rid + '">' +
  input("body","Visible to everyone in this team", R.note?.body || "", "area") +
  submit("Save shared notes") + "</form>");
actions.meeting = () => modal("New team meeting", '<form id="meeting" data-room="' + rid + '">' +
  input("subject","Meeting title and location","","text",true) +
  input("starts","When · your local time","","datetime-local",true) +
  input("minutes","Duration in minutes",30,"number",true) +
  submit("Schedule") + "</form>");
async function saveTeam(f, name, d) {
  await api("team/" + f.dataset.room + "/" + name, d);
  sheet.close();
  await sync();
}
forms.teamNote = (d, f) => saveTeam(f, "notes", {...d,version:Number(f.dataset.version)});
forms.meeting = (d, f) => saveTeam(f, "schedule", {...d,starts:Date.parse(d.starts)/1000});
actions.cancelMeet = async id => {
  if (await ask("Cancel this meeting for the team?", "Cancel meeting")) {
    await api("team/" + rid + "/unschedule", {id});
    await sync();
  }
};

function fileHistory() {
  const groups = new Map();
  for (const file of R.files) {
    const key = file.u + "/" + file.name;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(file);
  }
  return '<details><summary>File history · ' + R.files.length + '</summary>' +
    '<p>Upload the same filename again in the discussion to add a revision. Each author has a separate history.</p>' +
    [...groups.values()].map(group => '<h4>' + esc(group[0].name) + ' · ' +
      esc(person(group[0].u).name) + '</h4>' + group.slice().reverse().map((f,i) =>
        '<p><a download href="/download/' + f.id + '">Download v' + (group.length-i) +
        '</a> · ' + stamp(f.created) + '</p>').join("")).join("") + '</details>';
}
function localDay(ms) {
  const date = new Date(ms);
  return new Date(ms - date.getTimezoneOffset()*60000).toISOString().slice(0,10);
}
actions.calendar = async (month, day) => {
  const group = page === "Team";
  const team = group ? R : await api("team/" + rid);
  const entries = team.meetings.map(m => ({date:localDay(m.starts*1000),
    label: stamp(m.starts) + " · " + m.subject}));
  if (!group) {
    entries.push({date:termsOf(version(room().v)).deadline,label:"Project deadline"});
    for (const t of R.tasks.filter(t => t.due))
      entries.push({date:t.due,label:(t.milestone ? "Milestone · " : "") + t.body + " · " + t.status});
  }
  entries.sort((a,b) => a.date.localeCompare(b.date));
  const todayKey = localDay(Date.now());
  const key = month || (entries.find(x => x.date >= todayKey)?.date || todayKey).slice(0,7);
  const start = new Date(key + "-01T00:00:00Z");
  const shifted = n => new Date(Date.UTC(start.getUTCFullYear(),start.getUTCMonth()+n,1));
  const count = new Date(shifted(1)-1).getUTCDate();
  const dates = Array.from({length:count}, (_,i) => key + "-" + String(i+1).padStart(2,"0"));
  const monthly = entries.filter(x => day ? x.date === day : x.date.startsWith(key));
  modal(group ? "Team calendar" : "Studio calendar",
    row(btn("calendar:" + shifted(-1).toISOString().slice(0,7),"Previous month","arrow-left"),
      btn("calendar:" + key, start.toLocaleString([], {month:"long",year:"numeric",timeZone:"UTC"})),
      btn("calendar:" + shifted(1).toISOString().slice(0,7),"Next month","arrow-right")) +
    '<div class="studio-month">' + ["Su","Mo","Tu","We","Th","Fr","Sa"].map(s=>"<b>"+s+"</b>").join("") +
    "<span></span>".repeat(start.getUTCDay()) + dates.map((d,i) => {
      const n = entries.filter(e => e.date === d).length;
      return '<button type="button" data-act="calendar:' + key + ':' + d + '" aria-label="' +
        d + ' · ' + n + ' events" class="' + (d === day ? "primary" : n ? "active" : "plain") +
        '">' + (i+1) + (n ? "•" : "") + "</button>";
    }).join("") + "</div>" +
    row(btn("calendar:" + todayKey.slice(0,7),"This month"),btn("calendar:" + key,"All dates")) +
    (monthly.map(e=>'<p class="line">' + tag(e.date) + " " + esc(e.label) + "</p>").join("") ||
      empty("No events for this selection")));
};
