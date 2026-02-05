from __future__ import annotations

import argparse
from pathlib import Path


def generate_seed(models: int, transformations: int, field_mod: int) -> str:
    return f"""// ---------- 1) DataModel ----------
UNWIND range(1, {models}) AS i
CREATE (:DataModel {{
  model_id: \"DM\" + toString(i),
  field_name: \"field_\" + toString(i % {field_mod}),
  name: \"Data Model \" + toString(i)
}});

// ---------- 2) Transformation + 关系 ----------
UNWIND range(1, {transformations}) AS i
WITH i,
     1 + (i % {models}) AS sIdx,
     1 + ((i * 7) % {models}) AS tIdx,
     (i % 2 = 0) AS directive
WITH i, sIdx,
     CASE WHEN tIdx = sIdx THEN (1 + ((i * 11) % {models})) ELSE tIdx END AS tIdx,
     directive
WITH i,
     \"TR\" + toString(i) AS tr_id,
     \"DM\" + toString(sIdx) AS source_id,
     \"DM\" + toString(tIdx) AS target_id,
     directive
MATCH (s:DataModel {{model_id: source_id}})
MATCH (t:DataModel {{model_id: target_id}})
CREATE (tr:Transformation {{
  transformation_id: tr_id,
  directive: directive,
  source_model_id: source_id,
  target_model_id: target_id
}})
CREATE (s)-[:HAS_SOURCE]->(tr)
CREATE (tr)-[:HAS_TARGET]->(t)
CREATE (s)-[:TRANSFORMS_TO {{transformation_id: tr_id, directive: directive}}]->(t);
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", type=int, default=300)
    parser.add_argument("--transformations", type=int, default=600)
    parser.add_argument("--field-mod", type=int, default=40)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "seed.cypher")
    args = parser.parse_args()

    content = generate_seed(args.models, args.transformations, args.field_mod)
    args.output.write_text(content, encoding="utf-8")
    print(f"Seed written to {args.output}")


if __name__ == "__main__":
    main()
