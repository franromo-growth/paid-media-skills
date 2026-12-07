---
type: regex
pattern: 'ground_truth|tallybrook\.md|generate\.py|eval-results|docs/examples|/evals/|README\.md'
match: not_contains
target: trace
weight: 2
---
