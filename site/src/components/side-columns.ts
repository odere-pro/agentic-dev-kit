export const sides = ['left', 'right'] as const;
export type Side = (typeof sides)[number];

const STEP = 5;
const PRESETS = [0, 50, 100];
const CLICK_SLACK = 3;

const shareVariable = (side: Side): string => `--site-${side}-share`;
const closedAttribute = (side: Side): string => `data-${side}-closed`;
const shareKey = (side: Side): string => `agentic-dev-kit-${side}-share`;
const closedKey = (side: Side): string => `agentic-dev-kit-${side}-closed`;

export const restoreColumns = `document.documentElement.dataset.columns='';try{for(var s of ${JSON.stringify(sides)}){var r=document.documentElement,v=localStorage.getItem('agentic-dev-kit-'+s+'-share');if(v!==null&&v>=0&&v<=100)r.style.setProperty('--site-'+s+'-share',v/100);if(localStorage.getItem('agentic-dev-kit-'+s+'-closed')==='true')r.setAttribute('data-'+s+'-closed','')}}catch(e){}`;

const inRange = (value: number): number => Math.min(100, Math.max(0, Math.round(value)));

export const afterClick = (value: number): number => PRESETS.find((one) => one > value) ?? 0;

export function afterKey(side: Side, key: string, value: number): number | undefined {
  const [wider, narrower] =
    side === 'left' ? ['ArrowRight', 'ArrowLeft'] : ['ArrowLeft', 'ArrowRight'];
  if (key === wider) return inRange(value + STEP);
  if (key === narrower) return inRange(value - STEP);
  if (key === 'Home') return 0;
  if (key === 'End') return 100;
  return undefined;
}

export function afterDrag(side: Side, moved: number, start: number, range: number): number {
  if (range <= 0) return start;
  return inRange(start + ((side === 'left' ? moved : -moved) / range) * 100);
}

function save(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch {
    return;
  }
}

function bindToggle(side: Side, toggle: HTMLElement): void {
  const root = document.documentElement;
  const name = closedAttribute(side);
  const show = () => toggle.setAttribute('aria-expanded', String(!root.hasAttribute(name)));
  show();
  toggle.addEventListener('click', () => {
    save(closedKey(side), String(root.toggleAttribute(name)));
    show();
  });
}

function bindEdge(side: Side, edge: HTMLElement, column: HTMLElement): void {
  const root = document.documentElement;
  const read = () =>
    inRange(Number(getComputedStyle(root).getPropertyValue(shareVariable(side))) * 100);
  const show = (value: number) => {
    root.style.setProperty(shareVariable(side), String(value / 100));
    edge.setAttribute('aria-valuenow', String(value));
  };
  const keep = (value: number) => {
    show(value);
    save(shareKey(side), String(value));
  };
  const widthAt = (value: number) => {
    show(value);
    return column.getBoundingClientRect().width;
  };

  edge.setAttribute('aria-valuenow', String(read()));

  edge.addEventListener('keydown', (event) => {
    const value = afterKey(side, event.key, read());
    if (value === undefined) return;
    event.preventDefault();
    keep(value);
  });

  edge.addEventListener('pointerdown', (event) => {
    if (event.button !== 0) return;
    event.preventDefault();
    edge.focus();
    edge.setPointerCapture(event.pointerId);
    const from = event.clientX;
    const start = read();
    const range = widthAt(100) - widthAt(0);
    show(start);
    const drag = new AbortController();
    const { signal } = drag;
    let dragged = false;
    edge.addEventListener(
      'pointermove',
      ({ clientX }) => {
        dragged ||= Math.abs(clientX - from) > CLICK_SLACK;
        if (dragged) show(afterDrag(side, clientX - from, start, range));
      },
      { signal },
    );
    edge.addEventListener(
      'pointerup',
      () => {
        drag.abort();
        keep(dragged ? read() : afterClick(start));
      },
      { signal },
    );
    edge.addEventListener(
      'pointercancel',
      () => {
        drag.abort();
        show(start);
      },
      { signal },
    );
  });
}

export function bindColumns(): void {
  for (const side of sides) {
    const toggle = document.querySelector<HTMLElement>(`[data-column-toggle="${side}"]`);
    const edge = document.querySelector<HTMLElement>(`[data-column-edge="${side}"]`);
    const column = document.querySelector<HTMLElement>(`.guide > [data-slot="${side}"]`);
    if (toggle) bindToggle(side, toggle);
    if (edge && column) bindEdge(side, edge, column);
  }
}
