# Sources behind the design

The package structure follows the [Agent Skills open specification](https://agentskills.io/specification). Cross-platform compatibility is recorded separately for the official reference validator and for each target host. Platform-specific display, implicit selection and script permissions depend on the client concerned.

The comparison method follows [Anthropic's Skill Creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator). In an isolated workspace, give the same model the same input with no skill, with the old version, and with the new one, then compare observable results. Store the input, output, version, elapsed time and the basis for the judgement each time; the formal report gives sample counts. Results from different models or different permissions are labelled separately.
