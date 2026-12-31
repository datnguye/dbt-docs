import { describe, expect, it } from "vitest";
import { traceColumn } from "@/lib/columnLineage";
import type { DbdocsData } from "@/lib/types";

const ref = (node: string, column: string) => ({ node, column });

// src.ID → stg.id → orders.id → mart.n ; orders.other is unrelated ; stg.id also feeds side.id
const DATA = {
  nodes: {},
  columnLineage: {
    "m.stg.id": [ref("m.src", "ID")],
    "m.orders.id": [ref("m.stg", "ID"), ref("m.stg", "id")],
    "m.orders.other": [ref("m.stg", "other")],
    "m.mart.n": [ref("m.orders", "id")],
    "m.side.id": [ref("m.stg", "id")],
  },
} as unknown as DbdocsData;

const ids = (t: ReturnType<typeof traceColumn>) => t.cards.map((c) => c.id).sort();

describe("traceColumn", () => {
  it("follows both directions transitively, without siblings", () => {
    const trace = traceColumn(DATA, "m.orders", "ID");
    expect(ids(trace)).toEqual(["m.mart", "m.orders", "m.src", "m.stg"]);
    expect(trace.cards.find((c) => c.id === "m.orders")!.columns).toEqual(["id"]);
    expect(trace.hiddenNodes).toBe(0);
  });

  it("matches column casing loosely and draws each edge once", () => {
    const edges = traceColumn(DATA, "m.orders", "id").edges;
    expect(edges).toHaveLength(3);
    expect(edges).toContainEqual({
      source: "m.stg", sourceColumn: "id", target: "m.orders", targetColumn: "id",
    });
  });

  it("keeps the first hop whole and counts the models it leaves out", () => {
    const trace = traceColumn(DATA, "m.orders", "id", 1);
    expect(ids(trace)).toEqual(["m.mart", "m.orders", "m.stg"]);
    expect(trace.hiddenNodes).toBe(1);
  });

  it("never drops columns of models it already draws", () => {
    const columnLineage: Record<string, { node: string; column: string }[]> = {};
    for (let i = 0; i < 5; i++) {
      columnLineage[`m.m${i}.x`] = [ref("m.src", "x")];
      columnLineage[`m.m${i}.y`] = [ref(`m.m${(i + 1) % 5}`, "x")];
    }
    const trace = traceColumn({ nodes: {}, columnLineage } as unknown as DbdocsData, "m.src", "x", 2);
    expect(trace.hiddenNodes).toBe(0);
    expect(trace.edges).toHaveLength(10);
  });

  it("returns just the column when nothing is known about it", () => {
    expect(traceColumn(DATA, "m.orders", "nope")).toEqual({
      cards: [{ id: "m.orders", columns: ["nope"] }], edges: [], hiddenNodes: 0,
    });
  });
});
