import type { FocusEvent } from "react";
import { Handle, Position, useReactFlow, type NodeProps } from "@xyflow/react";
import { RTYPE_COLORS } from "@/components/nodes/LineageNode";

export interface ColumnCardData extends Record<string, unknown> {
  id: string;
  label: string;
  resourceType: string;
  columns: string[];
  focusColumn: string | null;
}

export function columnHash(id: string, column: string): string {
  return `#/column/${encodeURIComponent(id)}?col=${encodeURIComponent(column)}`;
}

/**
 * A model on a column's trace: the header opens its page, a column re-centers the trace.
 * Keyboard focus pans the canvas, so the focused link is never off screen.
 */
export function ColumnCardNode({ data, positionAbsoluteX, positionAbsoluteY }: NodeProps): JSX.Element {
  const { getZoom, setCenter } = useReactFlow();
  const card = data as ColumnCardData;
  const panToFocus = (event: FocusEvent<HTMLElement>) => {
    if (!event.target.matches(":focus-visible")) return;
    const zoom = getZoom();
    const link = event.target.getBoundingClientRect();
    const box = event.currentTarget.getBoundingClientRect();
    const x = positionAbsoluteX + (link.left + link.width / 2 - box.left) / zoom;
    const y = positionAbsoluteY + (link.top + link.height / 2 - box.top) / zoom;
    void setCenter(x, y, { zoom });
  };
  const color = RTYPE_COLORS[card.resourceType] ?? "var(--border, #888)";
  return (
    <div className="dbd-col-card" style={{ borderTopColor: color }} onFocus={panToFocus}>
      <a className="dbd-col-card-name" href={`#/node/${encodeURIComponent(card.id)}`} title={card.id}>
        {card.label}
      </a>
      {card.columns.map((column) => (
        <div key={column} className="dbd-col-row">
          <Handle type="target" position={Position.Left} id={column} />
          <a
            href={columnHash(card.id, column)}
            title={column}
            aria-current={column === card.focusColumn ? "true" : undefined}
          >
            {column}
          </a>
          <Handle type="source" position={Position.Right} id={column} />
        </div>
      ))}
    </div>
  );
}
