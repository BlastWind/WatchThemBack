// The decision page's script (served by decide.ts). Everything from the question files is set as text, never markup.
type Line = { k: string; v: string; num?: string; url?: string };
type Option = { value: string; label: string; sub?: string };
type Item = { id: string; lines?: Line[]; options: Option[] };
type Queue = { title: string; about?: string; stack?: boolean; items: Item[]; count?: HTMLElement };
type Answer = { value: string; note: string };
type Row = { box: HTMLElement; buttons: HTMLButtonElement[]; note: HTMLInputElement };

const $ = (id: string) => document.getElementById(id)!;
function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

let queues: Queue[] = [];
const answers = new Map<string, Answer>();
const rows = new Map<string, Row>();
const sending = new Map<string, Promise<void>>();
let onlyOpen = false;

function setStatus(text: string): void {
  $('status').textContent = text;
  $('status').hidden = !text;
}

async function post(path: string, body: object): Promise<unknown> {
  const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(String(r.status));
  return r.json();
}

function save(id: string, patch: Partial<Answer>): void {
  const next = { value: '', note: '', ...answers.get(id), ...patch };
  answers.set(id, next);
  paint(id);
  tally();
  // one request at a time per question, in the order the user clicked
  sending.set(id, (sending.get(id) ?? Promise.resolve()).then(() => post('/api/answer', { id, ...next })).then(
    () => undefined,
    () => setStatus('An answer could not be saved. If the agent has already stopped the page, ask it to start it again.')));
}

function paint(id: string): void {
  const r = rows.get(id);
  if (!r) return;
  const a = answers.get(id);
  r.box.classList.toggle('answered', !!a?.value);
  for (const b of r.buttons) b.setAttribute('aria-pressed', String(!!a?.value && b.dataset.value === a.value));
  if (document.activeElement !== r.note) r.note.value = a?.note ?? '';
  r.box.classList.toggle('hidden', onlyOpen && !!a?.value);
}

function tally(): [number, number] {
  let all = 0, got = 0;
  for (const q of queues) {
    const n = q.items.filter((i) => answers.get(i.id)?.value).length;
    all += q.items.length;
    got += n;
    if (q.count) q.count.textContent = `${n} of ${q.items.length} answered`;
  }
  $('progress').textContent = all ? `${got} of ${all} answered` : 'No questions waiting';
  return [got, all];
}

function build(): void {
  const list = $('list');
  list.replaceChildren();
  rows.clear();
  for (const q of queues) {
    const sec = el('section'), head = el('div', 'head');
    q.count = el('span', 'count');
    head.append(el('h2', '', q.title), q.count);
    sec.append(head);
    if (q.about) sec.append(el('p', 'muted', q.about));
    for (const it of q.items) {
      const box = el('div', 'item'), dl = el('dl');
      for (const line of it.lines ?? []) {
        const dd = el('dd', '', line.v);
        if (line.num) dd.append(' ', el('span', 'num', line.num));
        if (line.url?.startsWith('https://')) {
          const a = el('a', '', 'source');
          a.href = line.url;
          a.rel = 'noopener';
          a.target = '_blank';
          dd.append(' ', a);
        }
        dl.append(el('dt', '', line.k), dd);
      }
      const opts = el('div', 'options' + (q.stack ? ' stack' : '')), buttons: HTMLButtonElement[] = [];
      for (const o of it.options) {
        const b = el('button', '', o.label);
        b.type = 'button';
        b.dataset.value = o.value;
        if (o.sub) b.append(el('span', 'sub', o.sub));
        b.addEventListener('click', () => save(it.id, { value: answers.get(it.id)?.value === o.value ? '' : o.value }));
        opts.append(b);
        buttons.push(b);
      }
      const note = el('input');
      note.type = 'text';
      note.id = 'note-' + it.id;
      note.maxLength = 2000;
      note.placeholder = 'Note or rule for the agent (optional)';
      note.setAttribute('aria-label', 'Note');
      note.addEventListener('change', () => save(it.id, { note: note.value.trim() }));
      const ans = el('div', 'answer');
      ans.append(opts, note);
      box.append(dl, ans);
      sec.append(box);
      rows.set(it.id, { box, buttons, note });
    }
    list.append(sec);
  }
  for (const id of rows.keys()) paint(id);
  tally();
}

$('filter').addEventListener('click', () => {
  onlyOpen = !onlyOpen;
  $('filter').setAttribute('aria-pressed', String(onlyOpen));
  for (const id of rows.keys()) paint(id);
});

$('done').addEventListener('click', async () => {
  try {
    await Promise.all(sending.values());
    const d = (await post('/api/done', {})) as { answered: number; of: number };
    setStatus(`Saved: ${d.answered} of ${d.of} answered. The agent has been told and this page has stopped. To change an answer, ask the agent to start it again.`);
    for (const b of document.querySelectorAll('button, input')) (b as HTMLButtonElement | HTMLInputElement).disabled = true;
  } catch {
    setStatus('Could not save. If the agent has already stopped the page, ask it to start it again.');
  }
});

fetch('/api/state').then((r) => r.json()).then((s: { queues: Queue[]; answers: Record<string, Answer> }) => {
  queues = s.queues;
  for (const [id, a] of Object.entries(s.answers)) answers.set(id, a);
  setStatus('');
  build();
}).catch(() => setStatus('The questions could not be loaded. Ask the agent to start the page again.'));
