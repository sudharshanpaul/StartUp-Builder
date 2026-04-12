import { useMemo } from "react";

const NODE_WIDTH = 220;
const NODE_HEIGHT = 116;

function stringifyOutput(output) {
  if (!output) {
    return "No output captured.";
  }

  if (typeof output === "string") {
    return output;
  }

  try {
    return JSON.stringify(output, null, 2);
  } catch (_error) {
    return "Unable to render output.";
  }
}

function buildPositionMap(nodes) {
  const preset = {
    "clarify_idea": { x: 120, y: 190 },
    "market.generate_queries": { x: 350, y: 52 },
    "market.tavily_search": { x: 590, y: 52 },
    "market.summarize_market": { x: 830, y: 52 },
    "competitor.generate_competitor_queries": { x: 1070, y: 52 },
    "competitor.search_competitors": { x: 1310, y: 52 },
    "competitor.extract_competitors": { x: 1550, y: 52 },
    "competitor.research_competitors": { x: 1790, y: 52 },
    "competitor.analyze_competitors": { x: 2030, y: 52 },
    "build_product_strategy": { x: 2030, y: 248 },
    "build_business_model": { x: 1790, y: 248 },
    "build_financial_plan": { x: 1550, y: 248 },
    "build_pitch_deck": { x: 1310, y: 248 },
    "critic": { x: 1070, y: 248 },
    "final_report": { x: 830, y: 248 },
  };

  const fallbackLanes = {
    core: 190,
    market: 52,
    competitor: 52,
    planning: 248,
    investor: 248,
  };

  const map = {};
  let fallbackX = 120;
  for (const node of nodes) {
    if (preset[node.id]) {
      map[node.id] = preset[node.id];
      continue;
    }

    map[node.id] = {
      x: fallbackX,
      y: fallbackLanes[node.phase] ?? 190,
    };
    fallbackX += 240;
  }

  return map;
}

function buildEdgePath(sourcePos, targetPos) {
  const sourceCenterY = sourcePos.y + NODE_HEIGHT / 2;
  const targetCenterY = targetPos.y + NODE_HEIGHT / 2;

  const sameColumn = sourcePos.x === targetPos.x;
  if (sameColumn) {
    const startX = sourcePos.x + NODE_WIDTH / 2;
    const startY = sourcePos.y + NODE_HEIGHT;
    const endX = targetPos.x + NODE_WIDTH / 2;
    const endY = targetPos.y;
    const controlOffset = Math.max(48, Math.abs(endY - startY) * 0.38);
    return `M ${startX} ${startY} C ${startX} ${startY + controlOffset}, ${endX} ${endY - controlOffset}, ${endX} ${endY}`;
  }

  const leftToRight = targetPos.x > sourcePos.x;
  const startX = leftToRight ? sourcePos.x + NODE_WIDTH : sourcePos.x;
  const endX = leftToRight ? targetPos.x : targetPos.x + NODE_WIDTH;
  const startY = sourceCenterY;
  const endY = targetCenterY;
  const controlOffset = Math.max(64, Math.abs(endX - startX) * 0.35);

  return `M ${startX} ${startY} C ${startX + (leftToRight ? controlOffset : -controlOffset)} ${startY}, ${endX + (leftToRight ? -controlOffset : controlOffset)} ${endY}, ${endX} ${endY}`;
}

export default function WorkflowGraph({
  nodes,
  edges,
  currentNode,
  nodeOutputs,
}) {
  const safeEdges = edges ?? [];
  const positions = useMemo(() => buildPositionMap(nodes), [nodes]);

  const canvas = useMemo(() => {
    let maxX = 0;
    let maxY = 0;
    for (const pos of Object.values(positions)) {
      maxX = Math.max(maxX, pos.x);
      maxY = Math.max(maxY, pos.y);
    }

    return {
      width: maxX + NODE_WIDTH + 170,
      height: maxY + NODE_HEIGHT + 90,
    };
  }, [positions]);

  return (
    <section className="graph-wrap" aria-label="Workflow Graph">
      <div className="graph-header-row">
        <h2>Workflow Graph</h2>
        <p>Running node is highlighted. Hover completed nodes to inspect outputs.</p>
      </div>

      <div className="graph-canvas-scroll">
        <div
          className="graph-canvas"
          style={{ width: `${canvas.width}px`, height: `${canvas.height}px` }}
        >
          <svg
            className="graph-canvas-svg"
            width={canvas.width}
            height={canvas.height}
            viewBox={`0 0 ${canvas.width} ${canvas.height}`}
            preserveAspectRatio="xMinYMin meet"
          >
            <defs>
              <marker id="arrow-default" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto">
                <path d="M 0 0 L 10 5 L 0 10 z" fill="#cb8a43" />
              </marker>
              <marker id="arrow-retry" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto">
                <path d="M 0 0 L 10 5 L 0 10 z" fill="#7a4f1d" />
              </marker>
            </defs>

            {safeEdges.map((edge) => {
              const sourcePos = positions[edge.source];
              const targetPos = positions[edge.target];
              if (!sourcePos || !targetPos) {
                return null;
              }

              const path = buildEdgePath(sourcePos, targetPos);
              const edgeClass = edge.kind === "retry" ? "retry" : edge.kind === "report" ? "report" : "default";

              return (
                <path
                  key={`${edge.source}-${edge.target}-${edge.kind}`}
                  className={`graph-edge ${edgeClass}`}
                  d={path}
                  fill="none"
                  markerEnd={`url(#${edge.kind === "retry" ? "arrow-retry" : "arrow-default"})`}
                />
              );
            })}
          </svg>

          <div className="graph-canvas-nodes">
            {nodes.map((node) => {
              const pos = positions[node.id] ?? { x: 0, y: 0 };
              const isRunning = currentNode === node.id;
              const isDone = Boolean(nodeOutputs[node.id]);
              const statusClass = isRunning ? "running" : isDone ? "done" : "idle";

              return (
                <article
                  className={`graph-node ${statusClass}`}
                  key={node.id}
                  style={{ left: `${pos.x}px`, top: `${pos.y}px`, width: `${NODE_WIDTH}px`, minHeight: `${NODE_HEIGHT}px` }}
                >
                  <span className="phase-chip">{node.phase}</span>
                  <h3>{node.label}</h3>
                  <p>{node.id}</p>

                  {isDone && (
                    <div className="node-tooltip" role="tooltip">
                      <strong>Node Output</strong>
                      <pre>{stringifyOutput(nodeOutputs[node.id])}</pre>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        </div>
      </div>

      <div className="conditional-links">
        <span>solid lines: main workflow</span>
        <span>dashed line: critic retry path</span>
        <span>dotted line: critic to final report</span>
      </div>
    </section>
  );
}