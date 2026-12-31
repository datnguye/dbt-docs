// The shape of the data dbdocs injects as window.dbdocsData. We only declare the
// slices the graph bundle reads (nodes, lineage, columnLineage, erd).

export type ResourceType =
  | "model"
  | "source"
  | "seed"
  | "snapshot"
  | "analysis"
  | "operation"
  | "metric"
  | "semantic_model"
  | "saved_query"
  | "unit_test"
  | "exposure";

export interface ColumnRecord {
  name: string;
  type: string;
  description?: string;
  is_primary_key?: boolean;
  is_foreign_key?: boolean;
}

export interface NodeRecord {
  id: string;
  label: string;
  resource_type: ResourceType;
  database: string;
  schema: string;
  columns?: ColumnRecord[];
}

export interface LineageEdge {
  source: string;
  target: string;
}

export interface ColumnRef {
  node: string;
  column: string;
}

export interface ErdColumnRecord {
  name: string;
  data_type: string;
  description?: string;
  is_primary_key?: boolean;
  is_foreign_key?: boolean;
}

export interface ErdNodeRecord {
  id: string;
  label: string;
  resource_type: ResourceType;
  database: string;
  schema_name: string;
  columns: ErdColumnRecord[];
}

export interface ErdEdge {
  id: string;
  from_id: string;
  to_id: string;
  from_columns: string[];
  to_columns: string[];
  label?: string | null;
  relationship_type?: string;
  cardinality?: string;
}

export interface DbdocsData {
  metadata?: { erd_algo?: string };
  nodes: Record<string, NodeRecord>;
  lineage: {
    edges: LineageEdge[];
    parents: Record<string, string[]>;
    children: Record<string, string[]>;
  };
  /** `"<node id>.<column>"` → the upstream columns it derives from. */
  columnLineage?: Record<string, ColumnRef[]>;
  erd: { nodes: ErdNodeRecord[]; edges: ErdEdge[] };
}

export type GraphMode = "dag" | "erd" | "erd-node" | "column";

export type DagLayer = "catalog" | "semantic" | "other" | "all";

export interface MountOptions {
  mode: GraphMode;
  focus?: string | null;
  data: DbdocsData;
  onOpenNode?: (id: string) => void;
}
