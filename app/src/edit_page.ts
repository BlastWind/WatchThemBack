// Edit mode in the browser (served by edit.ts only): retype text on the page, or change it in the inspector; both are saved.
const BLOCK = 'h1, h2, h3, h4, p, li, dt, dd, th, td, button, a.go, a.enter, summary, label, figcaption, caption, small, option';
const before = new WeakMap<Element, string>(); // a block's text before its first change
const waiting = new Map<Element, number>(), born = new WeakSet<Element>(); // born: paragraphs added while editing, which have no text before

let on = false;

const bar = document.createElement('div'), toggle = document.createElement('button'), note = document.createElement('span');
const blockOf = (n: Node | null): Element | null => { const el = n instanceof Element ? n : n?.parentElement; return el && !bar.contains(el) ? el.closest(BLOCK) ?? el : null; };
const clean = (t: string): string => t.replace(/\s+/g, ' ').trim();
const say = (count: number): void => { note.textContent = count === 1 ? '1 change saved' : count + ' changes saved'; };

/** What is saved for this page: the text before, and the text now. The page draws itself from the source again and again (a matrix panel, a reload),
 *  so what was saved is put back each time, in every place that shows the same text. */
const saved = new Map<string, string>();
/** Only the words that differ are replaced, so a link or a sign inside the block stays. */
const put = (el: Element, now: string): void => {
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), nodes: Text[] = [];
  while (walk.nextNode()) nodes.push(walk.currentNode as Text);
  if (!nodes.length) { el.append(now); return; }
  const full = nodes.map(n => n.data).join(''), room = Math.min(full.length, now.length);
  let a = 0, z = 0;
  while (a < room && full[a] === now[a]) a++;
  while (z < room - a && full[full.length - 1 - z] === now[now.length - 1 - z]) z++;
  let at = 0, words: string | null = now.slice(a, now.length - z);
  for (const n of nodes) {
    const text = n.data, from = Math.max(a - at, 0), to = Math.min(full.length - z - at, text.length);
    at += text.length;
    if (from > text.length || to < from || words === null && to === from) continue;
    n.data = text.slice(0, from) + (words ?? '') + text.slice(to);
    words = null;
  }
};
const restore = (root: Element): void => [root, ...root.querySelectorAll(BLOCK)].forEach(el => {
  if (bar.contains(el) || !el.matches(BLOCK) || waiting.has(el) || on && place() === el) return;
  const text = clean(el.textContent ?? ''), was = clean(before.get(el) ?? text), now = saved.get(was);
  if (now === undefined || now === text) return;
  before.set(el, was);
  put(el, now);
  (el as HTMLElement).style.minHeight = now ? '' : '1.5em'; // an emptied line can still be clicked and typed in
});

const save = async (el: Element): Promise<void> => {
  waiting.delete(el);
  const was = clean(before.get(el) ?? ''), text = el.isConnected || !born.has(el) ? clean(el.textContent ?? '') : '', now = text || !born.has(el) ? text : was; // a new paragraph left empty is no change
  if (!was || (saved.get(was) ?? was) === now) return;
  await post(was, now);
};
const post = async (was: string, now: string): Promise<void> => {
  await fetch('/edits', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ page: location.pathname, was, now }) })
    .then(r => r.ok ? r.json() : Promise.reject()).then((r: { count: number }) => { saved.set(was, now); say(r.count); restore(document.body); }).catch(() => { note.textContent = 'NOT SAVED: is npm run edit still running?'; });
};
const soon = (el: Element): void => { clearTimeout(waiting.get(el)); waiting.set(el, window.setTimeout(() => { void save(el); }, 500)); };

/** The inspector changes a text node in place; the page itself replaces whole nodes, so its own redraws are not taken for edits. */
new MutationObserver(all => all.forEach(m => {
  const el = blockOf(m.target);
  if (!el) return;
  if (!before.has(el)) {
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), texts: string[] = [];
    while (walk.nextNode()) texts.push(walk.currentNode === m.target ? m.oldValue ?? '' : walk.currentNode.textContent ?? '');
    before.set(el, texts.join(''));
  }
  soon(el);
})).observe(document.body, { subtree: true, characterData: true, characterDataOldValue: true });

/** Enter starts a paragraph and Backspace can remove one. While editing, both are saved: a new one under a note of what it follows, a removed one as no text. */
new MutationObserver(all => {
  all.forEach(m => m.addedNodes.forEach(n => { if (n instanceof Element && n.isConnected) restore(n); }));
  if (!on) return;
  const blocks = (pick: 'addedNodes' | 'removedNodes'): Element[] => [...new Set(all.flatMap(m => [...m[pick]]))].filter((n): n is Element => n instanceof Element && n.matches(BLOCK + ', div') && !bar.contains(n));
  blocks('addedNodes').filter(el => el.isConnected).forEach(el => {
    if (!before.has(el)) {
      const last = el.previousElementSibling, text = last && clean(born.has(last) ? last.textContent ?? '' : before.get(last) ?? last.textContent ?? '');
      born.add(el);
      before.set(el, `[new paragraph ${Date.now().toString(36)}, after "${text ?? ''}"]`);
    }
    soon(el);
  });
  blocks('removedNodes').filter(el => !el.isConnected).forEach(el => {
    const was = clean(before.get(el) ?? el.textContent ?? '');
    clearTimeout(waiting.get(el)); waiting.delete(el);
    if (was) void post(was, born.has(el) ? was : '');
  });
}).observe(document.body, { subtree: true, childList: true });

const place = (): Element | null => blockOf(getSelection()?.anchorNode ?? null);
document.addEventListener('beforeinput', e => {
  const el = on ? place() : null, chosen = getSelection();
  if (!el || !chosen) return;
  if (!before.has(el)) before.set(el, el.textContent ?? '');
  // With a block's whole text selected, the browser would delete the block and put the new words in the next one.
  if (chosen.isCollapsed || !/^(insertText|insertFromPaste|insertReplacementText|delete)/.test(e.inputType) || clean(chosen.toString()) !== clean(el.textContent ?? '')) return;
  e.preventDefault();
  put(el, e.inputType.startsWith('delete') ? '' : clean(e.data ?? e.dataTransfer?.getData('text/plain') ?? ''));
  (el as HTMLElement).style.minHeight = '1.5em';
  chosen.selectAllChildren(el); chosen.collapseToEnd();
  soon(el);
}, true);
document.addEventListener('input', () => { const el = on ? place() : null; if (el && before.has(el)) soon(el); }, true);

const set = (to: boolean): void => {
  on = to;
  document.designMode = on ? 'on' : 'off';
  toggle.textContent = on ? 'Stop editing' : 'Edit text';
  bar.style.background = on ? '#ff4b1f' : '#fff';
};
/** While editing, a click places the cursor and opens nothing. A button cannot hold a cursor, so its words are asked for instead. */
const hold = (e: Event): void => {
  if (!on || bar.contains(e.target as Node)) return;
  e.stopImmediatePropagation();
  const button = (e.target as Element).closest('button');
  if (e.type === 'click') e.preventDefault();
  if (e.type !== 'click' || !button) return;
  const walk = document.createTreeWalker(button, NodeFilter.SHOW_TEXT, n => n.textContent?.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP), text = walk.nextNode();
  const said = text && prompt('Text of this button', text.textContent ?? '');
  if (text && said) text.textContent = said;
};
(['click', 'pointerdown', 'mousedown', 'keydown'] as const).forEach(t => window.addEventListener(t, e => {
  if (e instanceof KeyboardEvent && (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'e') { e.preventDefault(); e.stopImmediatePropagation(); set(!on); } else hold(e);
}, true));

bar.contentEditable = 'false';
Object.assign(bar.style, { position: 'fixed', bottom: '16px', right: '16px', zIndex: '9999', display: 'flex', gap: '12px', alignItems: 'center', padding: '8px 12px', borderRadius: '10px', color: '#14181d', font: '600 14px system-ui', boxShadow: '0 4px 20px rgb(0 0 0 / 0.35)' });
Object.assign(toggle.style, { height: '36px', padding: '0 14px', border: '0', borderRadius: '7px', background: '#14181d', color: '#fff', font: 'inherit', cursor: 'pointer' });
toggle.title = 'Cmd+E or Ctrl+E';
toggle.onclick = () => set(!on);
bar.append(toggle, note);
document.body.append(bar);
set(false);
void fetch('/edits').then(r => r.json()).then((r: { count: number; edits: { page: string; was: string; now: string }[] }) => { say(r.count); r.edits.filter(e => e.page === location.pathname).forEach(e => saved.set(e.was, e.now)); restore(document.body); });
export {};
