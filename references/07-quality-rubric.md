# Scoring and evidence

`score_skill.py` returns a reproducible static score, the reasoning behind each band and any validation errors. Structure, description, reference material, execution instructions, script checks, usability and maintainability add up to 100. Weights and the pass line come from the configuration. A structural error blocks a pass outright; the report keeps both the errors and every deduction.

## Evidence and what it can support

| Source | Conclusion it supports |
| --- | --- |
| Static validation, scoring, bulk audit | The entry point, platform fields, scripts and document structure have been checked. |
| Archived acceptance run | The artefacts stored with the package satisfy the listed assertions. |
| This round's independent input, output and run record | For this version, these inputs and this environment, the function meets the verified conditions. |
| Client observation, same-input baseline | For the platform and samples tested, the actual selection, output correctness, elapsed time and difference are recorded. |

When reporting on your own work, give the product version, the environment, the commands, the sample count and the failing items. When reviewing someone else's published quality, use the dimensions and weights they have already agreed. A high score, or a single clean run, cannot cover a dimension with no evidence. A negative case should catch an error with real consequences: a total that differs, a missing fact quietly filled in, a pending item marked complete. Keep the failing cases, and re-test after the fix.
