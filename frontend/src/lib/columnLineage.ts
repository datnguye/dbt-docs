import type { ColumnRef, DbdocsData } from "@/lib/types";

/** Whole hops are added while the drawing stays within this many models. */
export const MAX_COLUMN_LINEAGE_NODES = 60;

export interface ColumnCard {
  id: string;
  columns: string[];
}

export interface ColumnEdge {
  source: string;
  sourceColumn: string;
  target: string;
  targetColumn: string;
}

export interface ColumnTrace {
  cards: ColumnCard[];
  edges: ColumnEdge[];
  /** Models further along the trace that were left out to keep it readable. */
  hiddenNodes: number;
}

type Links = Map<string, ColumnRef[]>;

const keyOf = (ref: ColumnRef) => `${ref.node}.${ref.column}`;

function push(links: Links, from: ColumnRef, to: ColumnRef): void {
  const refs = links.get(keyOf(from));
  if (refs) refs.push(to);
  else links.set(keyOf(from), [to]);
}

/** Both directions of the lineage. Column names are lower-cased: warehouses differ in casing. */
function links(data: DbdocsData): { up: Links; down: Links } {
  const up: Links = new Map();
  const down: Links = new Map();
  for (const [key, refs] of Object.entries(data.columnLineage ?? {})) {
    const dot = key.lastIndexOf(".");
    const target = { node: key.slice(0, dot), column: key.slice(dot + 1).toLowerCase() };
    for (const ref of refs) {
      const source = { node: ref.node, column: ref.column.toLowerCase() };
      push(up, target, source);
      push(down, source, target);
    }
  }
  return { up, down };
}

/** The columns reachable from `start`, grouped by hop distance (the start excluded). */
function hops(start: ColumnRef, next: Links): ColumnRef[][] {
  const seen = new Set([keyOf(start)]);
  const out: ColumnRef[][] = [];
  let frontier = [start];
  while (frontier.length) {
    const reached: ColumnRef[] = [];
    for (const ref of frontier.flatMap((from) => next.get(keyOf(from)) ?? [])) {
      if (seen.has(keyOf(ref))) continue;
      seen.add(keyOf(ref));
      reached.push(ref);
    }
    if (reached.length) out.push(reached);
    frontier = reached;
  }
  return out;
}

/**
 * Everything `column` of `node` derives from and feeds into, as one card per model
 * holding only the columns on the trace. The first hop is always complete; later hops
 * are added nearest first until they would draw more than `maxNodes` models.
 */
export function traceColumn(
  data: DbdocsData,
  node: string,
  column: string,
  maxNodes = MAX_COLUMN_LINEAGE_NODES,
): ColumnTrace {
  const start = { node, column: column.toLowerCase() };
  const { up, down } = links(data);
  const upstream = hops(start, up);
  const downstream = hops(start, down);

  const kept = new Map<string, Set<string>>([[node, new Set([start.column])]]);
  const all = new Set([node]);
  let full = false;
  for (let depth = 0; depth < Math.max(upstream.length, downstream.length); depth++) {
    const reached = [...(upstream[depth] ?? []), ...(downstream[depth] ?? [])];
    for (const ref of reached) all.add(ref.node);
    const undrawn = new Set(reached.map((ref) => ref.node).filter((id) => !kept.has(id)));
    full ||= depth > 0 && undrawn.size > 0 && kept.size + undrawn.size > maxNodes;
    if (full) continue;
    for (const ref of reached) {
      if (!kept.has(ref.node)) kept.set(ref.node, new Set());
      kept.get(ref.node)!.add(ref.column);
    }
  }

  const edges = new Map<string, ColumnEdge>();
  for (const [target, columns] of kept) {
    for (const targetColumn of columns) {
      for (const ref of up.get(`${target}.${targetColumn}`) ?? []) {
        if (!kept.get(ref.node)?.has(ref.column)) continue;
        const edge = { source: ref.node, sourceColumn: ref.column, target, targetColumn };
        edges.set(`${keyOf(ref)}>${target}.${targetColumn}`, edge);
      }
    }
  }
  return {
    cards: Array.from(kept, ([id, columns]) => ({ id, columns: Array.from(columns).sort() })),
    edges: Array.from(edges.values()),
    hiddenNodes: all.size - kept.size,
  };
}
