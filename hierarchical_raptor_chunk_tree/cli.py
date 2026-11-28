"""CLI for Hierarchical RAPTOR Chunk Tree."""
import argparse
import json
from .core import RaptorTreeIndex


def main():
    parser = argparse.ArgumentParser(description="Build and query a RAPTOR chunk tree")
    parser.add_argument("--query", default="security oauth")
    args = parser.parse_args()

    idx = RaptorTreeIndex(branch_factor=2)
    idx.build([
        "OAuth 2.1 enforces PKCE S256.",
        "RFC 8707 binds resource audiences.",
        "Merkle trees verify receipts.",
        "AST slicers trim context.",
    ])
    hits = idx.retrieve(args.query, max_tokens=200)
    print(json.dumps([{"id": h.node_id, "level": h.level, "text": h.text} for h in hits], indent=2))


if __name__ == "__main__":
    main()
