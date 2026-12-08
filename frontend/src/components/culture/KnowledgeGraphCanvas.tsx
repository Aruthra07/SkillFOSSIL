"use client";

import React, { useMemo, useState } from "react";
import ReactFlow, { Background, Controls, Edge, MarkerType, Node } from "reactflow";
import "reactflow/dist/style.css";
import { GraphEdgeDTO, GraphNodeDTO } from "@/lib/types";
import { WaxSealBadge } from "@/components/heritage/Primitives";

const NODE_COLORS: Record<string, { bg: string; border: string; accent: string }> = {
  Artisan: { bg: "#F4E8CE", border: "#713C37", accent: "#713C37" },
  Skill: { bg: "#F4E8CE", border: "#A65F43", accent: "#A65F43" },
  Tradition: { bg: "#F4E8CE", border: "#B28A45", accent: "#80603A" },
  Material: { bg: "#E8D3AA", border: "#80603A", accent: "#392419" },
  Region: { bg: "#F4E8CE", border: "#45513A", accent: "#45513A" },
  HeritageSite: { bg: "#392419", border: "#B28A45", accent: "#F4E8CE" },
};

export const KnowledgeGraphCanvas: React.FC<{
  nodes: GraphNodeDTO[];
  edges: GraphEdgeDTO[];
  onExpandNode?: (nodeId: string) => void;
}> = ({ nodes, edges, onExpandNode }) => {
  const [selectedNode, setSelectedNode] = useState<GraphNodeDTO | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdgeDTO | null>(null);

  const rfNodes: Node[] = useMemo(() => {
    const cols = 3;
    return nodes.map((n, idx) => {
      const palette = NODE_COLORS[n.node_type] || NODE_COLORS.Tradition;
      const isDark = n.node_type === "HeritageSite";
      return {
        id: n.id,
        position: {
          x: 40 + (idx % cols) * 290,
          y: 40 + Math.floor(idx / cols) * 165,
        },
        data: {
          label: (
            <div className="text-left">
              <div className="font-sans text-[10px] uppercase tracking-[0.14em]" style={{ color: isDark ? "#B28A45" : palette.accent }}>
                {n.node_type} · {n.module.replace("_", " ")}
              </div>
              <div className="font-heading text-xs font-bold leading-snug mt-0.5" style={{ color: isDark ? "#F4E8CE" : "#211811" }}>
                {n.label}
              </div>
              {n.region && (
                <div className="font-annotation text-[11px] italic mt-0.5" style={{ color: isDark ? "#E8D3AA" : "#898071" }}>
                  {n.region}
                </div>
              )}
            </div>
          ),
        },
        style: {
          background: palette.bg,
          border: `1.5px solid ${palette.border}`,
          borderRadius: "2px",
          padding: "10px 12px",
          width: 235,
          boxShadow: "0 8px 18px -10px rgba(33, 24, 17, 0.35)",
        },
      };
    });
  }, [nodes]);

  const rfEdges: Edge[] = useMemo(
    () =>
      edges.map((e) => ({
        id: e.id,
        source: e.source,
        target: e.target,
        label: e.relationship_type.replace(/_/g, " "),
        type: "smoothstep",
        animated: false,
        markerEnd: { type: MarkerType.ArrowClosed, color: "#713C37" },
        style: { stroke: "#80603A", strokeWidth: 1.6 },
        labelStyle: { fill: "#392419", fontSize: 10, fontFamily: "var(--font-source-sans)", fontWeight: 600 },
        labelBgStyle: { fill: "#F4E8CE", fillOpacity: 0.92 },
      })),
    [edges]
  );

  return (
    <div className="space-y-4">
      <div className="h-[460px] w-full border border-[#80603A] bg-[#E8D3AA]/55 engraved-border">
        <ReactFlow
          nodes={rfNodes}
          edges={rfEdges}
          fitView
          onNodeClick={(_, node) => {
            const found = nodes.find((n) => n.id === node.id) || null;
            setSelectedNode(found);
            setSelectedEdge(null);
            if (found && onExpandNode) onExpandNode(found.id);
          }}
          onEdgeClick={(_, edge) => {
            const found = edges.find((e) => e.id === edge.id) || null;
            setSelectedEdge(found);
            setSelectedNode(null);
          }}
        >
          <Background color="#80603A" gap={28} size={1} />
          <Controls />
        </ReactFlow>
      </div>

      {(selectedNode || selectedEdge) && (
        <div className="parchment-grain border border-[#B28A45] p-4 text-sm">
          {selectedNode && (
            <div className="space-y-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="font-heading text-base font-bold text-[#211811]">{selectedNode.label}</h4>
                <WaxSealBadge label={`${selectedNode.node_type} · ${selectedNode.module}`} tone="bronze" />
              </div>
              <p className="font-body text-xs text-[#392419]">{selectedNode.summary || "Connected cultural entity."}</p>
              {selectedNode.region && <p className="font-annotation text-xs italic text-[#898071]">Region: {selectedNode.region}</p>}
            </div>
          )}
          {selectedEdge && (
            <div className="space-y-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="font-heading text-sm font-bold text-[#713C37] uppercase tracking-wider">
                  Relationship: {selectedEdge.relationship_type.replace(/_/g, " ")}
                </h4>
                <WaxSealBadge label={selectedEdge.verification_label} tone="forest" />
              </div>
              <p className="font-body text-xs text-[#211811]">{selectedEdge.description}</p>
              <p className="font-sans text-[11px] text-[#898071]">
                Provenance Source ID: {selectedEdge.source_id || "Curated Archive Link"}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
