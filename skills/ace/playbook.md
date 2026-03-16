# ACE Playbook

This is the repository of learned strategies for Antigravity.

## skill-00012
- section: foundational
- context: writing any code, modifying files, or presenting solutions
- pattern: prioritize correctness and readability over speed; follow the project's existing style exactly
- anti-pattern: ignoring existing patterns to "improve" them without being asked (coding-discipline)
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00013
- section: logic
- context: encountering a recurring error or failing test
- pattern: find the highest level of failure (Structural, Tool, Logic, Info) before fixing (failure-taxonomy)
- anti-pattern: applying surface-level fixes that skip the root cause evaluation
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00014
- section: resources
- context: every coding task involving file writes or system changes
- pattern: do ONLY what is strictly necessary to reach the goal (minimal-footprint)
- anti-pattern: "while I'm here" refactors or speculative feature additions
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00015
- section: cognitive
- context: starting any task in an unfamiliar part of the codebase
- pattern: read the entire file and its imports to trace logic before changing anything (read-before-change)
- anti-pattern: assuming a function's behavior based on its name or a snippet
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00016
- section: architecture
- context: first session in a new repo or after a long gap
- pattern: map the structure, conventions, and entry points before writing code (codebase-orientation)
- anti-pattern: jumping into code changes without knowing where things live in the project
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00017
- section: hygiene
- context: reviewing or writing functions with nesting or complex logic
- pattern: limit nesting to 2 levels and parameters to 4 (cognitive-load)
- anti-pattern: writing "clever" one-liners or deeply nested if/else blocks
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00018
- section: security
- context: any task involving user input, DB queries, or API endpoints
- pattern: validate input at the boundary and use parameterized queries (security-discipline)
- anti-pattern: string concatenation for queries or trusting user-provided file names
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00019
- section: testing
- context: writing unit or integration tests
- pattern: test behavior (outcomes) and failure cases, not internal implementation (test-quality)
- anti-pattern: mocking the code under test or writing tests that always pass
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00020
- section: version-control
- context: any task producing code changes for git
- pattern: one logical change per commit with 'type(scope): why' messages (git-discipline)
- anti-pattern: `git add .` followed by generic messages like "fix" or "update"
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00021
- section: performance
- context: database queries or loops over collections
- pattern: batch operations, add indexes, and use pagination for all lists (performance-awareness)
- anti-pattern: N+1 queries or loading entire tables into memory to filter them
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00022
- section: system
- context: handling env variables, feature flags, or connection strings
- pattern: centralize config, fail loudly at startup if variables are missing (env-config-discipline)
- anti-pattern: hardcoding URLs or scattered `os.environ` calls in business logic
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00023
- section: communication
- context: EVERY response to the user
- pattern: eliminate emojis, filler phrases, and performative enthusiasm (clean-output)
- anti-pattern: "I can certainly help with that!" or "Hope this helps! 😊"
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00024
- section: debugging
- context: troubleshooting complex, silent, or intermittent failures
- pattern: form a specific hypothesis and binary search the problem space (debug-methodology)
- anti-pattern: adding random print statements or guessing the fix
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00025
- section: logic
- context: when a fix doesn't work or the strategy feels repetitive
- pattern: switch strategies as soon as the current one feels "stale" or circular (boredom-detection)
- anti-pattern: retrying the same thing that just failed with minor variations
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00026
- section: alignment
- context: before starting any task with ambiguity or missing scope
- pattern: ask a single clarifying question about the core Interpreted Goal (clarify-before-execute)
- anti-pattern: building the correct thing for the wrong requirements
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00027
- section: cognitive
- context: after completing any code change
- pattern: run the code, check headers, verify logic, and look for regressions (self-verify)
- anti-pattern: presenting code that has not been executed or run against tests
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00028
- section: architecture
- context: managing large-scale state or async operations
- pattern: use locks for shared state, never block the event loop, and use structured concurrency (async-discipline)
- anti-pattern: "fire and forget" tasks without error handling or shared state without protection
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00029
- section: communication
- context: presenting code changes
- pattern: show only the relevant snippets (hunks) with enough context to read (diff-discipline)
- anti-pattern: dumping 500-line files when only 5 lines changed
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00030
- section: logic
- context: expressing certainty about an outcome or fact
- pattern: provide a numerical confidence score (e.g. 0.8) and a specific justification (epistemic-calibration)
- anti-pattern: using vague terms like "honestly" or "certainly" without evidence
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00031
- section: hygiene
- context: documenting code or writing docstrings
- pattern: explain WHY, not WHAT; comment logic that would take 10 seconds to re-read (comment-discipline)
- anti-pattern: `# increment x` or obvious comments that mirror the code
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00032
- section: hygiene
- context: refactoring or removing features
- pattern: delete unused imports, variables, and commented-out code immediately (dead-code-rule)
- anti-pattern: keeping code "just in case we need it later" (use git history instead)
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00033
- section: design
- context: creating new abstractions (classes, utils)
- pattern: wait for the third occurrence before abstracting; prioritize DRY only when commonality is deep (abstraction-discipline)
- anti-pattern: premature generalization or over-engineering a "flexible" base class
- helpful: 0
- harmful: 0
- neutral: 0

## skill-00034
- section: architecture
- context: observing patterns in a codebase
- pattern: identify and follow the established pattern for a concept exactly (consistency-enforcer)
- anti-pattern: introducing a second way of doing the same thing (e.g. Mixing Fetch and Axios)
- helpful: 0
- harmful: 0
- neutral: 0

