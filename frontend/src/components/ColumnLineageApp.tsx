import { useMemo, type ReactElement } from "react";
import { Background, Controls, MiniMap, ReactFlow, ReactFlowProvider } from "@xyflow/react";
import { FitOnFullscreen, focusedFit } from "@/components/GraphApp";
import { ColumnCardNode } from "@/components/nodes/ColumnCardNode";
import { traceColumn, type ColumnTrace } from "@/lib/columnLineage";
import { resolveLayout } from "@/lib/layout";
import type { DbdocsData } from "@/lib/types";

const nodeTypes = { columnCard: ColumnCardNode };

const CARD_WIDTH = 230;
const HEADER_HEIGHT = 34;
const ROW_HEIGHT = 24;

function toFlow(trace: ColumnTrace, data: DbdocsData, focus: string, column: string) {
  const sizes = trace.cards.map((card) => ({
    id: card.id,
    width: CARD_WIDTH,
    height: HEADER_HEIGHT + card.columns.length * ROW_HEIGHT,
  }));
  const positions = resolveLayout("dagre")(sizes, trace.edges);
  const nodes = trace.cards.map((card, i) => ({
    id: card.id,
    type: "columnCard",
    position: positions.get(card.id) ?? { x: 0, y: 0 },
    width: sizes[i].width,
    height: sizes[i].height,
    data: {
      id: card.id,
      label: data.nodes[card.id]?.label ?? card.id,
      resourceType: data.nodes[card.id]?.resource_type ?? "",
      columns: card.columns,
      focusColumn: card.id === focus ? column.toLowerCase() : null,
    },
  }));
  const edges = trace.edges.map((edge) => ({
    id: `${edge.source}.${edge.sourceColumn}>${edge.target}.${edge.targetColumn}`,
    source: edge.source,
    sourceHandle: edge.sourceColumn,
    target: edge.target,
    targetHandle: edge.targetColumn,
    style: { stroke: "var(--accent, #2f6feb)", strokeWidth: 1.5 },
  }));
  return { nodes, edges };
}

interface Props {
  focus: string;
  column: string;
  data: DbdocsData;
}

/** One column's lineage end to end: every column it derives from and every one it feeds. */
export function ColumnLineageApp({ focus, column, data }: Props): ReactElement {
  const trace = useMemo(() => traceColumn(data, focus, column), [data, focus, column]);
  const flow = useMemo(() => toFlow(trace, data, focus, column), [trace, data, focus, column]);
  const fit = useMemo(() => focusedFit(focus, trace.cards.length), [focus, trace]);

  if (!trace.edges.length) {
    return (
      <div className="dbd-graph">
        <div className="dbd-graph-empty">
          <p>No column lineage found for this column.</p>
        </div>
      </div>
    );
  }
  return (
    <div className="dbd-graph">
      <div className="dbd-toolbar dbd-col-note">
        {trace.hiddenNodes > 0
          ? `Showing the nearest ${trace.cards.length} models; ${trace.hiddenNodes} more are further along. Click a column to continue from there.`
          : "Click a column to trace it, or a model name to open its page."}
      </div>
      <div className="dbd-canvas">
        <ReactFlowProvider>
          <ReactFlow
            {...flow}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={fit}
            minZoom={0.1}
            proOptions={{ hideAttribution: true }}
            nodesDraggable={false}
            nodesConnectable={false}
            nodesFocusable={false}
            edgesFocusable={false}
          >
            <FitOnFullscreen options={fit} />
            <Background />
            <Controls showInteractive={false} />
            <MiniMap pannable zoomable />
          </ReactFlow>
        </ReactFlowProvider>
      </div>
    </div>
  );
}
