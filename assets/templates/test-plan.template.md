# Test plan for {{skill name}}

The target version and platform are {{version / platform / model}}. The main success condition is {{the business result the user can check}}.

| Case ID | Type | De-identified input or verbatim request | Reference answer and its source | Evidence or assertion |
| --- | --- | --- | --- | --- |
| {{ID}} | {{functional / trigger / boundary / regression}} | {{input path or request}} | {{the specific fact that separates right from wrong}} | {{artefact or raw observation path}} |

Record the neighbouring request most likely to trigger by mistake, one negative case that would produce a real business error, and the result allowed when input is missing. Add further scenarios according to risk.

## Run conditions

- The output directory, version and test-data fingerprints for this round are produced by the acceptance script.
- The models, tool permissions, inputs, number of runs and ordering used for comparison are {{as designed}}.
- Facts needing human verification, and the role responsible for them, are {{fact / role}}.
- The pass condition for a case, the failure that matters most, and anything unobservable are {{settled in advance}}.
