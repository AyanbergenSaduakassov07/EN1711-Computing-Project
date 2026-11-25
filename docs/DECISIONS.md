# SpatialStudio — Decisions

| ID | Decision | Why | Alternatives rejected |
|---|---|---|---|
| D-01 | Data model = nested dicts/lists, same shape as the JSON file | No conversion layer; easiest to explain and test | Dataclasses (extra to_dict/from_dict code), classes |
| D-02 | 6 source modules | Each has a clear job and enough code to justify a file | 9 modules (constants/validation too thin) |
| D-03 | Validation returns a list of messages; mutating functions raise `ValueError` | UI shows all problems at once; no custom exception hierarchy | Custom exceptions, bool return without reasons |
| D-04 | No terminal fallback | Duplicates every workflow, no extra points; revisit only if demo machine lacks Tk | Parallel CLI |
| D-05 | Clash tolerance EPSILON = 1e-9 m applied to overlap width and length separately | Touching rooms with float noise stay non-clashing; far below real precision | Area tolerance (unit mismatch), rounding inputs (hides data) |
| D-06 | O(n²) pairwise check with `itertools.combinations` | Rooms per floor are tens, not thousands; trivially verifiable | Sweep line, R-tree (unneeded, harder to explain) |
| D-07 | Report summed room area + total pairwise overlap; no union area | Correct and honest; union needs a much harder algorithm | "Summed − overlaps" (wrong with ≥ 3 overlapping rooms) |
| D-08 | Overlapping spaces are valid data | Users must be able to see and fix clashes | Rejecting overlaps on input |
| D-09 | Space ID `F{level}-S{nnn}`, generated as max + 1 on that floor | Readable, unique because levels never change | UUIDs (unreadable), global counter stored in file (extra state) |
| D-10 | Atomic save: temp file in same folder + `os.replace` | Old design survives a crash mid-write; 5 lines | Direct overwrite |
| D-11 | One matplotlib `Figure` owned by the app, cleared per redraw; draw functions take an `Axes` | No leaks or stray windows; draw code testable with Agg | `plt.figure()` per view |
| D-12 | 3D storey height 3.0 m, labelled as an assumption | Height is not in the spec's data | Store a height per floor (scope creep) |
| D-13 | In-place edits with validate-before-apply; load returns a fresh dict | Simple for the developer to follow; still no partial updates or state loss | Fully immutable model (more copying code to explain) |
| D-14 | unittest, not pytest | Specified; stdlib | pytest |
| D-15 | Clash check re-runs after every change | Instant at this size; results never stale | Manual-only runs |
