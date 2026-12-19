"""Read-only, free-text-free projection of persisted local workflow records.

This is not an append-only or tamper-evident ledger. Current states can change.
Actor flags mean stored subject attribution, not independently verified humans.
"""
KINDS = ("case_created", "draft_created", "draft_reviewed", "case_reviewed")
MAX_OFFSET = 10000

PROJECTION = """
WITH review_counts AS (
 SELECT case_id,COUNT(*) AS n FROM demo_history WHERE kind='demo_review' GROUP BY case_id
), records AS (
 SELECT 'case:'||c.id AS event_key,c.id AS case_id,'case_created' AS kind,
 c.created_at AS recorded_at,NULL AS revision,c.state AS current_state,NULL AS decision,
 CASE WHEN a.subject IS NULL THEN 0 ELSE 1 END AS actor_recorded,NULL AS separate_review
 FROM demo_case c LEFT JOIN demo_case_actor a ON a.case_id=c.id
 UNION ALL
 SELECT 'draft:'||d.case_id||':'||d.revision,d.case_id,'draft_created',d.created_at,d.revision,
 d.state,NULL,CASE WHEN a.subject IS NULL THEN 0 ELSE 1 END,NULL
 FROM demo_draft d LEFT JOIN demo_draft_actor a ON a.case_id=d.case_id AND a.revision=d.revision
 UNION ALL
 SELECT 'draft_review:'||r.case_id||':'||r.revision,r.case_id,'draft_reviewed',r.at,r.revision,
 d.state,r.decision,CASE WHEN a.subject IS NULL THEN 0 ELSE 1 END,
 CASE WHEN a.subject IS NULL OR ca.subject IS NULL OR da.subject IS NULL THEN NULL
      WHEN a.subject=ca.subject OR a.subject=da.subject THEN 0 ELSE 1 END
 FROM demo_draft_decision r JOIN demo_draft d ON d.case_id=r.case_id AND d.revision=r.revision
 LEFT JOIN demo_review_actor a ON a.case_id=r.case_id AND a.kind='draft' AND a.revision=r.revision
 LEFT JOIN demo_case_actor ca ON ca.case_id=r.case_id
 LEFT JOIN demo_draft_actor da ON da.case_id=r.case_id AND da.revision=r.revision
 UNION ALL
 SELECT 'case_review:'||h.id,h.case_id,'case_reviewed',h.at,NULL,c.state,NULL,
 CASE WHEN a.subject IS NULL THEN 0 ELSE 1 END,
 CASE WHEN a.subject IS NULL OR ca.subject IS NULL THEN NULL
      WHEN a.subject=ca.subject THEN 0 ELSE 1 END
 FROM demo_history h JOIN demo_case c ON c.id=h.case_id
 JOIN review_counts counts ON counts.case_id=h.case_id
 LEFT JOIN demo_review_actor a ON a.case_id=h.case_id AND a.kind='case' AND a.revision=0 AND counts.n=1
 LEFT JOIN demo_case_actor ca ON ca.case_id=h.case_id
 WHERE h.kind='demo_review'
)
"""


def workflow_audit(database, *, kind=None, case_id=None, limit=25, offset=0):
    if kind is not None and kind not in KINDS:
        raise ValueError("Unsupported workflow record kind")
    if not 1 <= limit <= 100 or not 0 <= offset <= MAX_OFFSET:
        raise ValueError("Audit page is outside the local bounds")
    if database.kind != "sqlite":
        raise NotImplementedError("Workflow audit projection is implemented for SQLite only")
    conditions, parameters = [], []
    if kind:
        conditions.append("kind=?"); parameters.append(kind)
    if case_id:
        conditions.append("case_id=?"); parameters.append(case_id)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    # Explicit read transaction keeps count and page in one SQLite snapshot.
    with database.connect() as connection:
        connection.execute("BEGIN")
        total = connection.execute(PROJECTION + "SELECT COUNT(*) FROM records" + where, parameters).fetchone()[0]
        rows = connection.execute(PROJECTION + "SELECT * FROM records" + where +
                                  " ORDER BY recorded_at DESC,event_key DESC LIMIT ? OFFSET ?",
                                  [*parameters, limit, offset]).fetchall()
    records = []
    for row in rows:
        item = dict(row)
        item["actor_recorded"] = bool(item["actor_recorded"])
        item["separate_review"] = None if item["separate_review"] is None else bool(item["separate_review"])
        records.append(item)
    more = offset + len(records) < total
    has_more = more and offset + limit <= MAX_OFFSET
    return {"classification": "private_local_workflow_projection", "records": records,
            "filters": {"kind": kind, "case_id": case_id},
            "pagination": {"total": total, "returned": len(records), "limit": limit, "offset": offset,
                           "next_offset": offset + limit if has_more else None,
                           "window_exhausted": more and not has_more},
            "scope": "Selected persisted workflow records, not an immutable ledger or complete security log. States are current, not event-time snapshots. Export covers this page only.",
            "attribution_scope": "Stored subject attribution only; no human identity proof. Ambiguous case-review history is left unattributed.",
            "human_identity_established": False, "free_text_included": False}
