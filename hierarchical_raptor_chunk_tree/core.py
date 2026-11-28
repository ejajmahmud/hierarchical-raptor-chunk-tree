"""Builds multi-level extractive summary trees and performs collapsed retrieval."""
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List


_TOK_RE = re.compile(r"[a-z0-9_]+")


def _vec(text: str) -> Dict[str, float]:
    counts = Counter(_TOK_RE.findall(text.lower()))
    norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
    return {k: v / norm for k, v in counts.items()}


def _cos(a: Dict[str, float], b: Dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(k, 0.0) for k, v in a.items())


@dataclass
class RaptorNode:
    node_id: str
    level: int
    text: str
    tokens: int
    children: List[str] = field(default_factory=list)
    vector: Dict[str, float] = field(default_factory=dict)


class RaptorTreeIndex:
    """Multi-level extractive RAPTOR tree with collapsed budget-aware retrieval."""

    def __init__(self, branch_factor: int = 4):
        if branch_factor < 2:
            raise ValueError("branch_factor must be >= 2")
        self.branch_factor = branch_factor
        self.nodes: Dict[str, RaptorNode] = {}

    def build(self, passages: List[str]) -> List[RaptorNode]:
        self.nodes.clear()
        current_level: List[RaptorNode] = []
        for i, p in enumerate(passages):
            nid = f"L0_{i}"
            node = RaptorNode(
                node_id=nid,
                level=0,
                text=p.strip(),
                tokens=max(1, (len(p) + 3) // 4),
                vector=_vec(p),
            )
            self.nodes[nid] = node
            current_level.append(node)

        lvl = 1
        while len(current_level) > 1:
            next_level: List[RaptorNode] = []
            for idx, start in enumerate(range(0, len(current_level), self.branch_factor)):
                group = current_level[start:start + self.branch_factor]
                summary = self._extractive_summary(group)
                nid = f"L{lvl}_{idx}"
                p_node = RaptorNode(
                    node_id=nid,
                    level=lvl,
                    text=summary,
                    tokens=max(1, (len(summary) + 3) // 4),
                    children=[c.node_id for c in group],
                    vector=_vec(summary),
                )
                self.nodes[nid] = p_node
                next_level.append(p_node)
            current_level = next_level
            lvl += 1
        return list(self.nodes.values())

    @staticmethod
    def _extractive_summary(group: List[RaptorNode]) -> str:
        # Pick highest-centrality sentence from each child up to concise summary
        parts = []
        for c in group:
            first_sent = c.text.split(".")[0].strip()
            if first_sent:
                parts.append(first_sent + ".")
        return " ".join(parts)

    def retrieve(self, query: str, max_tokens: int = 400, top_k: int = 5) -> List[RaptorNode]:
        q_vec = _vec(query)
        ranked = sorted(
            self.nodes.values(),
            key=lambda n: (_cos(q_vec, n.vector), -n.level),
            reverse=True,
        )
        selected: List[RaptorNode] = []
        used = 0
        for node in ranked:
            if len(selected) >= top_k:
                break
            if used + node.tokens > max_tokens and selected:
                continue
            selected.append(node)
            used += node.tokens
        return selected
