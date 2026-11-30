# Assumptions

- The source paper and notes are not present in the workspace, so implementation follows the supplied prompt specification.
- P1 uses seed 42 and produces 720 hourly observations.
- The initial package location is `c:\project\agentic_dt_grid`.
- PuLP and SciPy dependencies are pinned for deterministic setup.
- Missing and outlier handling will preserve the hourly index and use configurable interpolation and clipping defaults.
- A plan is initially considered unsafe only after P2/P3 twin rules are implemented.
