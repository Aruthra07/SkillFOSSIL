import json
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.knowledge import KnowledgeNode, KnowledgeRelationship


class GraphStore:
    """Knowledge graph query & traversal over KnowledgeNode/KnowledgeRelationship with optional Neo4j boundary."""

    def status_info(self) -> Dict[str, Any]:
        return {
            "provider": "neo4j" if settings.NEO4J_URI else "relational_knowledge_graph",
            "neo4j_configured": bool(settings.NEO4J_URI),
        }

    def get_subgraph(
        self,
        db: Session,
        center_node_id: Optional[str] = None,
        region: Optional[str] = None,
        node_type: Optional[str] = None,
        module: Optional[str] = None,
        query: Optional[str] = None,
        current_user_id: Optional[str] = None,
        depth: int = 2,
    ) -> Dict[str, Any]:
        vis_filter = (KnowledgeNode.visibility == "public")
        if current_user_id:
            vis_filter = (KnowledgeNode.visibility == "public") | (KnowledgeNode.owner_id == current_user_id)

        nodes_q = db.query(KnowledgeNode).filter(vis_filter)
        if region:
            nodes_q = nodes_q.filter(KnowledgeNode.region.ilike(f"%{region}%"))
        if node_type:
            nodes_q = nodes_q.filter(KnowledgeNode.node_type == node_type)
        if module:
            nodes_q = nodes_q.filter(KnowledgeNode.module == module)
        if query:
            nodes_q = nodes_q.filter(
                KnowledgeNode.label.ilike(f"%{query}%") | KnowledgeNode.summary.ilike(f"%{query}%")
            )

        if center_node_id:
            visited_ids = {center_node_id}
            frontier = {center_node_id}
            collected_edges: List[KnowledgeRelationship] = []
            for _ in range(max(1, min(depth, 3))):
                if not frontier:
                    break
                edges = (
                    db.query(KnowledgeRelationship)
                    .filter(
                        KnowledgeRelationship.source_node_id.in_(frontier)
                        | KnowledgeRelationship.target_node_id.in_(frontier)
                    )
                    .all()
                )
                next_frontier = set()
                for e in edges:
                    collected_edges.append(e)
                    for nid in (e.source_node_id, e.target_node_id):
                        if nid not in visited_ids:
                            visited_ids.add(nid)
                            next_frontier.add(nid)
                frontier = next_frontier
            nodes = db.query(KnowledgeNode).filter(KnowledgeNode.id.in_(visited_ids), vis_filter).all()
            allowed_ids = {n.id for n in nodes}
            edges = [
                e for e in {edge.id: edge for edge in collected_edges}.values()
                if e.source_node_id in allowed_ids and e.target_node_id in allowed_ids
            ]
        else:
            nodes = nodes_q.limit(60).all()
            allowed_ids = {n.id for n in nodes}
            edges = (
                db.query(KnowledgeRelationship)
                .filter(
                    KnowledgeRelationship.source_node_id.in_(allowed_ids),
                    KnowledgeRelationship.target_node_id.in_(allowed_ids),
                )
                .all()
                if allowed_ids
                else []
            )

        return {
            "nodes": [
                {
                    "id": n.id,
                    "node_type": n.node_type,
                    "module": n.module,
                    "ref_id": n.ref_id,
                    "label": n.label,
                    "region": n.region,
                    "summary": n.summary,
                    "metadata": json.loads(n.metadata_json or "{}"),
                }
                for n in nodes
            ],
            "edges": [
                {
                    "id": e.id,
                    "source": e.source_node_id,
                    "target": e.target_node_id,
                    "relationship_type": e.relationship_type,
                    "description": e.description,
                    "source_id": e.source_id,
                    "verification_label": e.verification_label,
                    "confidence": e.confidence,
                }
                for e in edges
            ],
        }


graph_store = GraphStore()
