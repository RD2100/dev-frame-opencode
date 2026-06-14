# Paper CLI Status Matrix

Date: 2026-06-15

This matrix keeps three status layers separate:

- Workflow status: whether the paper run machinery completed, paused, or failed.
- Acceptance status: the paper review gate result.
- Artifact verdict: whether an audit ZIP, checkpoint, or chain can be verified.

Only acceptance status `accepted` can be treated as final paper acceptance. A
workflow status of `completed`, a schema validation pass, or an artifact
verification pass is not enough.

| Command | User-visible purpose | Primary status | Final acceptance boundary |
|---|---|---|---|
| `paper create` | Create a run directory and initial state | `created` | Never final acceptance |
| `paper run` | Execute an existing run | workflow `status` plus `acceptance_status` | `completed` is not final unless `acceptance_status=accepted` |
| `paper resume` | Apply a human decision and continue | workflow `status`, decision, `acceptance_status` | `approved` is not final acceptance by itself |
| `paper status` | Inspect one run | workflow `status`, `acceptance_status`, final acceptance label | final acceptance is `yes` only for `accepted` |
| `paper list` | Scan runs | workflow `status` and blocking count | list output is inventory, not review authority |
| `paper go` | Create and run in one command | workflow `status` plus `acceptance_status` | `completed` is not final unless `acceptance_status=accepted` |
| `paper ledger` | Inspect issue ledger | ledger clear/not clear | `CLEAR` is not final acceptance |
| `paper evidence` | Inspect evidence manifest | manifest status/privacy summary | manifest status is not final acceptance |
| `paper validate` | Validate acceptance result schema | schema validity plus acceptance status | `Validation PASSED` means well-formed only |
| `paper report` | Generate closeout report | run status, acceptance, final label, artifact hashes, redacted reviewer pack boundary | report generation and reviewer pack generation are not final acceptance |
| `paper audit` | Build and verify audit bundle | audit verdict and operational verdict | audit pass is not final acceptance |
| `paper verify` | Verify audit ZIP/sidecar | ZIP trust/verdict | ZIP verified is not final acceptance |
| `paper checkpoint` | Export or verify chain checkpoint | checkpoint verdict/hash | checkpoint valid is not final acceptance |
| `paper verify-chain` | Verify anchor log chain | chain integrity/trust | chain valid is not final acceptance |

Reviewer rule: if `human_required`, `blocked`, `needs_more_evidence`, or
`accepted_with_limitation` appears anywhere in the acceptance layer, the result
must not be promoted to final acceptance by CLI summaries, reports, or artifact
verification output. The `reviewer_pack` section is intentionally
non-authoritative: it points to evidence and privacy boundaries, while
`agent_acceptance_final_verdict` remains the final verdict source.
