// ---------- 1) DataModel ----------
UNWIND range(1, 300) AS i
CREATE (:DataModel {
  model_id: "DM" + toString(i),
  field_name: "field_" + toString(i % 40),
  name: "Data Model " + toString(i)
});

// ---------- 2) Transformation + 关系 ----------
UNWIND range(1, 600) AS i
WITH i,
     1 + (i % 300) AS sIdx,
     1 + ((i * 7) % 300) AS tIdx,
     (i % 2 = 0) AS directive
WITH i, sIdx,
     CASE WHEN tIdx = sIdx THEN (1 + ((i * 11) % 300)) ELSE tIdx END AS tIdx,
     directive
WITH i,
     "TR" + toString(i) AS tr_id,
     "DM" + toString(sIdx) AS source_id,
     "DM" + toString(tIdx) AS target_id,
     directive
MATCH (s:DataModel {model_id: source_id})
MATCH (t:DataModel {model_id: target_id})
CREATE (tr:Transformation {
  transformation_id: tr_id,
  directive: directive,
  source_model_id: source_id,
  target_model_id: target_id
})
CREATE (s)-[:HAS_SOURCE]->(tr)
CREATE (tr)-[:HAS_TARGET]->(t)
CREATE (s)-[:TRANSFORMS_TO {transformation_id: tr_id, directive: directive}]->(t);
