# Capability matrix

Fill this before writing states or actions. The answer decides which observation
and action layers are possible; the policy stays the same.

## Observation

| Question | Answer | Evidence / note |
|---|---|---|
| API, CLI, or file interface? | | |
| Multiple app instances? | | which one is the target? |
| Accessibility tree (AX/UIA/AT-SPI)? | | nodes: ___; empty is a fact |
| Embedded DOM/CDP? | | |
| Window capture? | | works when not frontmost? |
| OCR? | | engine, confidence, regions |
| Template matching? | | assets, threshold, scale |
| Coordinates only? | | last resort |

## Data fidelity

Availability is not fidelity: a layer can answer 200 and still return a partial record.

| Question | Answer | Evidence / note |
|---|---|---|
| Does each layer return the complete record? | | |
| Exact truncation marker or cap (quote it) | | |
| Longest record tested, and how completeness was checked | | |
| Is empty distinguishable from truncated? | | |
| Where are completeness and provenance stored? | | `data/schema.md` field |
| Fallback layer when the record is incomplete? | | DOM / page text / none |
| Fields omitted for guest or limited sessions? | | list them |
| Is the list diffable by a stable ID? | | field: ___ |

## Action

| Question | Answer | Evidence / note |
|---|---|---|
| Read while another app is frontmost? | | |
| Navigate/refresh in background? | | |
| Click a write control in background? | | proven or assumed? |
| Does a click need visible/unminimized? | | |
| Type text in background? | | |
| State preserved when minimized? | | does the app keep its page/data? |
| Minimize/restore via a writable attribute? | | |

## Safety

| Question | Answer | Evidence / note |
|---|---|---|
| Permission checked at start? | | AX, screen capture, helper |
| Screen locked or asleep? | | can the task run? |
| Re-grant step documented? | | rebuild invalidates signature |
| Stable ID for rows/targets? | | field: ___ |
| Post-write read-back? | | target list/state |
| External refusal / time window? | | states |
| Value/count/price/time limits? | | |
| Screenshot retention/redaction? | | |
| Monitor lock / single-flight? | | |

## Decision

- Highest reliable layer: ___
- Can writes run in the background? ___
- Required foreground steps: ___
- Unknown / stop conditions: ___
- Completeness check (layer, marker, fallback): ___
