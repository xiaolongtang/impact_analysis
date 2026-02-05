import { useEffect, useMemo, useState } from "react";
import { Typography } from "antd";
import { buildGraphUrl } from "../../../api/client";
import { useI18n } from "../../../i18n";

const { Text } = Typography;

type Props = {
  src: string;
  jsonUrl?: string;
};

type GraphNode = {
  model_id: string;
  field_name: string;
  name: string;
};

type GraphEdge = {
  from: string;
  to: string;
  directive: boolean;
  transformation_id: string;
};

type GraphData = {
  start_model_id: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
};

type PositionedNode = GraphNode & { x: number; y: number };

type LayoutResult = {
  width: number;
  height: number;
  nodes: PositionedNode[];
  edges: GraphEdge[];
};

const NODE_WIDTH = 190;
const NODE_HEIGHT = 64;
const COL_GAP = 90;
const ROW_GAP = 26;
const PADDING = 28;

function computeLayout(graph: GraphData): LayoutResult {
  const adjacency = new Map<string, string[]>();
  for (const edge of graph.edges) {
    if (!adjacency.has(edge.from)) {
      adjacency.set(edge.from, []);
    }
    adjacency.get(edge.from)!.push(edge.to);
  }

  const hops = new Map<string, number>();
  const queue: Array<{ id: string; depth: number }> = [];
  hops.set(graph.start_model_id, 0);
  queue.push({ id: graph.start_model_id, depth: 0 });

  while (queue.length) {
    const { id, depth } = queue.shift()!;
    const neighbors = adjacency.get(id) || [];
    for (const next of neighbors) {
      if (hops.has(next)) {
        continue;
      }
      hops.set(next, depth + 1);
      queue.push({ id: next, depth: depth + 1 });
    }
  }

  let maxHop = 0;
  for (const hop of hops.values()) {
    if (hop > maxHop) {
      maxHop = hop;
    }
  }

  const groups = new Map<number, GraphNode[]>();
  for (const node of graph.nodes) {
    const hop = hops.get(node.model_id) ?? maxHop + 1;
    if (!groups.has(hop)) {
      groups.set(hop, []);
    }
    groups.get(hop)!.push(node);
  }

  const sortedHops = Array.from(groups.keys()).sort((a, b) => a - b);
  let maxColumnSize = 0;
  for (const hop of sortedHops) {
    const list = groups.get(hop)!;
    list.sort((a, b) => a.model_id.localeCompare(b.model_id));
    if (list.length > maxColumnSize) {
      maxColumnSize = list.length;
    }
  }

  const width = Math.max(
    420,
    PADDING * 2 + sortedHops.length * (NODE_WIDTH + COL_GAP) - COL_GAP
  );
  const height = Math.max(
    220,
    PADDING * 2 + maxColumnSize * (NODE_HEIGHT + ROW_GAP) - ROW_GAP
  );

  const positioned: PositionedNode[] = [];
  const posMap = new Map<string, { x: number; y: number }>();
  sortedHops.forEach((hop, hopIndex) => {
    const list = groups.get(hop)!;
    list.forEach((node, index) => {
      const x = PADDING + hopIndex * (NODE_WIDTH + COL_GAP);
      const y = PADDING + index * (NODE_HEIGHT + ROW_GAP);
      posMap.set(node.model_id, { x, y });
      positioned.push({ ...node, x, y });
    });
  });

  const filteredEdges = graph.edges.filter(
    (edge) => posMap.has(edge.from) && posMap.has(edge.to)
  );

  return { width, height, nodes: positioned, edges: filteredEdges };
}

function trimLabel(value: string, max = 22) {
  if (value.length <= max) {
    return value;
  }
  return `${value.slice(0, max)}…`;
}

export default function XGraph({ src, jsonUrl }: Props) {
  const { t } = useI18n();
  const [graph, setGraph] = useState<GraphData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!jsonUrl) {
      return;
    }
    const controller = new AbortController();
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const response = await fetch(buildGraphUrl(jsonUrl), { signal: controller.signal });
        if (!response.ok) {
          throw new Error(await response.text());
        }
        const data = (await response.json()) as GraphData;
        setGraph(data);
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          setError((err as Error).message);
        }
      } finally {
        setLoading(false);
      }
    };
    void load();
    return () => controller.abort();
  }, [jsonUrl]);

  const layout = useMemo(() => (graph ? computeLayout(graph) : null), [graph]);

  if (!jsonUrl && !src) {
    return <Text type="secondary">{t("ui.noGraph")}</Text>;
  }

  if (loading && !layout) {
    return <Text type="secondary">{t("ui.graph.loading")}</Text>;
  }

  if (error && !layout) {
    return <Text type="secondary">{t("ui.graph.failed", { message: error })}</Text>;
  }

  if (layout) {
    return (
      <div style={{ border: "1px solid #eee", padding: 12, borderRadius: 6 }}>
        <svg
          viewBox={`0 0 ${layout.width} ${layout.height}`}
          width="100%"
          height="auto"
          role="img"
          aria-label={t("ui.graph.alt")}
        >
          <defs>
            <marker
              id="arrow"
              markerWidth="10"
              markerHeight="10"
              refX="10"
              refY="5"
              orient="auto"
              markerUnits="strokeWidth"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#666" />
            </marker>
          </defs>
          {layout.edges.map((edge) => {
            const from = layout.nodes.find((node) => node.model_id === edge.from);
            const to = layout.nodes.find((node) => node.model_id === edge.to);
            if (!from || !to) {
              return null;
            }
            const x1 = from.x + NODE_WIDTH;
            const y1 = from.y + NODE_HEIGHT / 2;
            const x2 = to.x;
            const y2 = to.y + NODE_HEIGHT / 2;
            const color = edge.directive ? "#d46b08" : "#666";
            return (
              <path
                key={`${edge.from}-${edge.to}-${edge.transformation_id}`}
                d={`M ${x1} ${y1} L ${x2} ${y2}`}
                stroke={color}
                strokeWidth={1.4}
                fill="none"
                markerEnd="url(#arrow)"
              />
            );
          })}
          {layout.nodes.map((node) => {
            const isStart = node.model_id === graph?.start_model_id;
            return (
              <g key={node.model_id}>
                <title>{`${node.model_id} | ${node.field_name} | ${node.name}`}</title>
                <rect
                  x={node.x}
                  y={node.y}
                  width={NODE_WIDTH}
                  height={NODE_HEIGHT}
                  rx={8}
                  fill={isStart ? "#d6f5d6" : "#fff"}
                  stroke={isStart ? "#52c41a" : "#d9d9d9"}
                  strokeWidth={isStart ? 2 : 1}
                />
                <text
                  x={node.x + NODE_WIDTH / 2}
                  y={node.y + NODE_HEIGHT / 2 - 6}
                  textAnchor="middle"
                  fontSize="12"
                  fill="#222"
                >
                  <tspan x={node.x + NODE_WIDTH / 2} dy="0">
                    {trimLabel(node.model_id, 20)}
                  </tspan>
                  <tspan x={node.x + NODE_WIDTH / 2} dy="1.3em" fill="#666">
                    {trimLabel(node.name, 20)}
                  </tspan>
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    );
  }

  if (src) {
    const resolved = buildGraphUrl(src);
    return (
      <div style={{ border: "1px solid #eee", padding: 12, borderRadius: 6 }}>
        <img src={resolved} alt={t("ui.graph.alt")} style={{ width: "100%", height: "auto" }} />
      </div>
    );
  }

  return <Text type="secondary">{t("ui.noGraph")}</Text>;
}
