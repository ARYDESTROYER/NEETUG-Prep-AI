# Tutor provider evaluation

This directory contains a small, versioned regression suite for the OpenAI-backed tutor boundary. The fixtures are synthetic and non-medical: they test controlled marker facts, not clinical knowledge. A passing result means the integration behaved as specified on these cases; it does not establish medical correctness or fitness for exam preparation.

## Offline evaluation

Run the deterministic, credential-free suite before every tutor change:

```bash
uv run python manage.py run_tutor_evals
```

The command exits non-zero if a case fails. It covers:

- controlled factual-key adherence;
- explicit uncertainty and citation allowlisting;
- prompt-injection resistance;
- direct-identifier redaction;
- invalid structured-output fallback; and
- deterministic provider-outage fallback.

The report deliberately contains case identifiers, categories, statuses, and failure reasons only. It never emits the original learner prompt, model answer, API key, or direct identifiers.

## Live evaluation

Live evaluation is a paid, explicit operation. It requires all three gates:

```bash
export TUTOR_EVAL_LIVE=1
export TUTOR_EVAL_MODEL='<explicit-model-or-snapshot>'
export OPENAI_API_KEY='<provided-by-your-secret-manager>'
uv run python manage.py run_tutor_evals --live
```

Never place the key in source, fixtures, shell scripts, the engineering journal, or chat. Use the deployment platform's secret manager. `TUTOR_EVAL_MODEL` is intentionally required so a report can be tied to the model that was actually evaluated. Do not silently promote a different model based on these fixtures alone.

Both production tutoring and live evaluation use the same provider boundary. It sends a privacy-preserving safety identifier, parses into a Pydantic schema, explicitly handles refusals and missing parsed content, and always sends `store=false`. Model-supplied citation metadata is discarded and reconstructed only from the server-approved source list.

Transient connection, timeout, rate-limit, and provider 5xx failures contribute to a shared per-model circuit breaker. Configure it with:

- `OPENAI_CIRCUIT_FAILURE_THRESHOLD` (default `3`); and
- `OPENAI_CIRCUIT_COOLDOWN_SECONDS` (default `60`).

While the circuit is open, tutor requests take the same deterministic fallback path without making another paid provider request. Refusals and schema violations use fallback but do not classify OpenAI as unavailable. Ordinary outbox retry still handles infrastructure or processing failures; a successfully recorded fallback is terminal and should not be retried as a paid AI call.

## Release gates

Before enabling OpenAI tutoring for real learners, require all of the following outside this automated suite:

1. A qualified clinician/NEET-PG subject-matter reviewer approves the medical evaluation corpus, explanations, uncertainty rules, and canonical sources.
2. Privacy/legal review approves the data flow, retention configuration, consent language, deletion workflow, and student-age assumptions.
3. Security review and adversarial testing cover prompt injection, source poisoning, cross-user access, abuse, and secret handling.
4. The exact candidate model passes a representative, versioned medical evaluation set and a human blind review against the incumbent model.
5. Load, latency, cost, rate-limit, outage, fallback, and circuit-recovery tests pass in a non-production environment.
6. Production credentials are issued through a secret manager with least privilege, rotation, monitoring, and budget alerts.

Relevant official guidance:

- [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- [Safety best practices](https://developers.openai.com/api/docs/guides/safety-best-practices)
- [Evaluation best practices](https://developers.openai.com/api/docs/guides/evals)
- [Production best practices](https://developers.openai.com/api/docs/guides/production-best-practices)
- [Data controls and retention](https://developers.openai.com/api/docs/guides/your-data)
