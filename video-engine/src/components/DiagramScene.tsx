/**
 * DiagramScene — Renders Mermaid-style flowchart diagrams
 *
 * Parses simple Mermaid `graph TD/LR` syntax and renders
 * a visual flowchart directly in React (no external CLI needed).
 *
 * Supports:
 * - graph TD (top-down) and graph LR (left-right)
 * - Node labels: A[Label], A(Label), A{Label}
 * - Arrows: -->, --->, -.->, ===>
 *
 * Falls back to displaying the raw text if parsing fails.
 */
import React, { useMemo } from "react";
import {
    AbsoluteFill,
    interpolate,
    useCurrentFrame,
    useVideoConfig,
} from "remotion";
import { SegmentData } from "../types";

interface DiagramSceneProps {
    segment: SegmentData;
}

interface FlowNode {
    id: string;
    label: string;
    shape: "rect" | "round" | "diamond";
}

interface FlowEdge {
    from: string;
    to: string;
}

/**
 * Parse simple Mermaid graph syntax into nodes and edges.
 */
function parseMermaid(source: string): { nodes: FlowNode[]; edges: FlowEdge[]; direction: "TD" | "LR" } {
    const lines = source.split(/[;\n]/).map((l) => l.trim()).filter(Boolean);
    const nodesMap = new Map<string, FlowNode>();
    const edges: FlowEdge[] = [];
    let direction: "TD" | "LR" = "TD";

    // Check first line for direction
    const firstLine = lines[0]?.toLowerCase() || "";
    if (firstLine.includes("graph lr") || firstLine.includes("flowchart lr")) {
        direction = "LR";
    }

    for (const line of lines) {
        if (line.toLowerCase().startsWith("graph") || line.toLowerCase().startsWith("flowchart")) {
            continue;
        }

        // Split by arrow patterns
        const parts = line.split(/\s*(?:-->|---->|-.->|===>|---)\s*/);

        for (let i = 0; i < parts.length; i++) {
            const part = parts[i].trim();
            if (!part) continue;

            // Parse node: A[Label] or A(Label) or A{Label} or just A
            const match = part.match(/^(\w+)\s*(?:\[([^\]]+)\]|\(([^)]+)\)|\{([^}]+)\})?$/);
            if (match) {
                const id = match[1];
                const label = match[2] || match[3] || match[4] || id;
                const shape = match[2] ? "rect" : match[3] ? "round" : match[4] ? "diamond" : "rect";

                if (!nodesMap.has(id)) {
                    nodesMap.set(id, { id, label, shape });
                }

                if (i > 0) {
                    const prevPart = parts[i - 1].trim();
                    const prevMatch = prevPart.match(/^(\w+)/);
                    if (prevMatch) {
                        edges.push({ from: prevMatch[1], to: id });
                    }
                }
            }
        }
    }

    return { nodes: Array.from(nodesMap.values()), edges, direction };
}

export const DiagramScene: React.FC<DiagramSceneProps> = ({ segment }) => {
    const frame = useCurrentFrame();
    const { fps } = useVideoConfig();

    const mermaidSource = segment.diagram || "";
    const parsed = useMemo(() => parseMermaid(mermaidSource), [mermaidSource]);

    const { nodes, edges, direction } = parsed;

    // If we couldn't parse anything meaningful, show text
    if (nodes.length === 0) {
        return (
            <AbsoluteFill
                style={{
                    background: "linear-gradient(135deg, #0f0c29 0%, #1a1a3e 50%, #24243e 100%)",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "center",
                    alignItems: "center",
                    padding: "60px 80px",
                    fontFamily: "'Segoe UI', 'Inter', sans-serif",
                }}
            >
                <div style={{
                    fontSize: 40, fontWeight: 700, color: "#fff",
                    marginBottom: 30, textShadow: "0 4px 20px rgba(0,0,0,0.3)",
                }}>
                    {segment.title || "Diagram"}
                </div>
                <div style={{
                    fontSize: 24, color: "rgba(255,255,255,0.7)",
                    textAlign: "center", lineHeight: 1.6, whiteSpace: "pre-wrap",
                }}>
                    {segment.script}
                </div>
            </AbsoluteFill>
        );
    }

    // Layout constants
    const isVertical = direction === "TD";
    const nodeWidth = 260;
    const nodeHeight = 65;
    const gapX = isVertical ? 0 : 120;
    const gapY = isVertical ? 100 : 0;

    // Calculate positions
    const totalWidth = isVertical ? nodeWidth : nodes.length * (nodeWidth + gapX) - gapX;
    const totalHeight = isVertical ? nodes.length * (nodeHeight + gapY) - gapY : nodeHeight;
    const startX = (1920 - totalWidth) / 2;
    const startY = (1080 - totalHeight) / 2 - 30;

    const positions = nodes.map((_, i) => ({
        x: startX + (isVertical ? 0 : i * (nodeWidth + gapX)),
        y: startY + (isVertical ? i * (nodeHeight + gapY) : 0),
    }));

    return (
        <AbsoluteFill
            style={{
                background: "linear-gradient(135deg, #0f0c29 0%, #1a1a3e 50%, #24243e 100%)",
                fontFamily: "'Segoe UI', 'Inter', sans-serif",
            }}
        >
            {/* Title */}
            <div
                style={{
                    position: "absolute",
                    top: 50,
                    width: "100%",
                    textAlign: "center",
                    fontSize: 44,
                    fontWeight: 700,
                    color: "#ffffff",
                    opacity: interpolate(frame, [0, fps * 0.3], [0, 1], { extrapolateRight: "clamp" }),
                    textShadow: "0 4px 20px rgba(0,0,0,0.3)",
                }}
            >
                {segment.title || "Diagram"}
            </div>

            {/* Arrows */}
            {edges.map((edge, i) => {
                const fromIdx = nodes.findIndex((n) => n.id === edge.from);
                const toIdx = nodes.findIndex((n) => n.id === edge.to);
                if (fromIdx < 0 || toIdx < 0) return null;

                const from = positions[fromIdx];
                const to = positions[toIdx];

                const delay = fps * 0.3 + Math.min(fromIdx, toIdx) * fps * 0.4;
                const arrowOpacity = interpolate(frame, [delay + fps * 0.2, delay + fps * 0.5], [0, 1], {
                    extrapolateLeft: "clamp", extrapolateRight: "clamp",
                });

                if (isVertical) {
                    // Vertical arrow (top-down)
                    const midX = from.x + nodeWidth / 2;
                    const arrowTop = from.y + nodeHeight;
                    const arrowHeight = to.y - arrowTop;

                    return (
                        <div key={`edge-${i}`} style={{ opacity: arrowOpacity }}>
                            {/* Line */}
                            <div style={{
                                position: "absolute",
                                left: midX - 1.5,
                                top: arrowTop,
                                width: 3,
                                height: arrowHeight - 10,
                                background: "linear-gradient(180deg, #667eea, #764ba2)",
                                borderRadius: 2,
                            }} />
                            {/* Arrowhead */}
                            <div style={{
                                position: "absolute",
                                left: midX - 8,
                                top: to.y - 12,
                                width: 0, height: 0,
                                borderLeft: "8px solid transparent",
                                borderRight: "8px solid transparent",
                                borderTop: "12px solid #764ba2",
                            }} />
                        </div>
                    );
                } else {
                    // Horizontal arrow (left-right)
                    const arrowLeft = from.x + nodeWidth;
                    const midY = from.y + nodeHeight / 2;
                    const arrowWidth = to.x - arrowLeft;

                    return (
                        <div key={`edge-${i}`} style={{ opacity: arrowOpacity }}>
                            <div style={{
                                position: "absolute",
                                left: arrowLeft,
                                top: midY - 1.5,
                                width: arrowWidth - 10,
                                height: 3,
                                background: "linear-gradient(90deg, #667eea, #764ba2)",
                                borderRadius: 2,
                            }} />
                            <div style={{
                                position: "absolute",
                                left: to.x - 12,
                                top: midY - 8,
                                width: 0, height: 0,
                                borderTop: "8px solid transparent",
                                borderBottom: "8px solid transparent",
                                borderLeft: "12px solid #764ba2",
                            }} />
                        </div>
                    );
                }
            })}

            {/* Nodes */}
            {nodes.map((node, i) => {
                const pos = positions[i];
                const delay = fps * 0.3 + i * fps * 0.4;
                const nodeOpacity = interpolate(frame, [delay, delay + fps * 0.3], [0, 1], {
                    extrapolateLeft: "clamp", extrapolateRight: "clamp",
                });
                const nodeScale = interpolate(frame, [delay, delay + fps * 0.3], [0.8, 1], {
                    extrapolateLeft: "clamp", extrapolateRight: "clamp",
                });

                const borderRadius = node.shape === "round" ? 32 : node.shape === "diamond" ? 8 : 12;

                return (
                    <div
                        key={node.id}
                        style={{
                            position: "absolute",
                            left: pos.x,
                            top: pos.y,
                            width: nodeWidth,
                            height: nodeHeight,
                            opacity: nodeOpacity,
                            transform: `scale(${nodeScale})`,
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                            borderRadius,
                            background: "linear-gradient(135deg, rgba(102,126,234,0.3), rgba(118,75,162,0.3))",
                            border: "2px solid rgba(102,126,234,0.6)",
                            boxShadow: "0 8px 30px rgba(102,126,234,0.2), 0 0 20px rgba(102,126,234,0.1)",
                            backdropFilter: "blur(10px)",
                        }}
                    >
                        <span
                            style={{
                                fontSize: 22,
                                fontWeight: 600,
                                color: "#ffffff",
                                textAlign: "center",
                                padding: "0 16px",
                            }}
                        >
                            {node.label}
                        </span>
                    </div>
                );
            })}
        </AbsoluteFill>
    );
};
