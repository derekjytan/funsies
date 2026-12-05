# AI-assisted coding round

**The real round:** HackerRank, with an AI agent in the editor (expected: GPT-5.6 Terra). The editor starts
**blank**: no skeleton, no class or function stub. **The agent writes the code. You design, direct, review and
test it.** Practice problems: [rule-parser/](rule-parser/) and [payout-routing/](payout-routing/), each with a
`SOLUTION.md`.

## What's graded, and what earns it
| Rubric | What the interviewer wants to see you do |
|---|---|
| **System Architecting** | Decide the structure yourself before prompting. Give the agent names, data structures and limits. Push back when it over-engineers. |
| **Critical Oversight** | Read every line it writes against the spec. Call out wrong assumptions, extra features and logic bugs out loud. Type small fixes yourself. |
| **Correctness & Debugging** | Write your own test cases from the spec before trusting anything. When a test fails, find out why step by step instead of asking the agent to "fix it". |
| **Interaction & Collaboration** | Say what you're thinking, ask the interviewer good questions, and take feedback well. |

## The loop, for every part
1. **Read and clarify (2–3 min, without the agent).** Say the problem back in a sentence. List the rules and edge
   cases you see in the text. Ask the interviewer about anything ambiguous.
2. **Design first, out loud.** Decide the data structures, the functions and what each one returns. Say it in two or
   three sentences before writing a prompt.
3. **Prompt with constraints.** Give the exact signature (the editor is blank, so the agent doesn't know it), your
   names and your approach. Say what **not** to do: "Only this part. No eval/regex. No extra classes. No input
   validation." Ask for one piece at a time.
4. **Review before running.** Go through the code line by line against your rules list. Look for:
   - something the spec didn't ask for
   - something the spec asked for that's missing
   - your design changed without asking
   - a hidden assumption

   Say what you find.
5. **Test.** Add a small `if __name__ == "__main__":` block with the spec's example plus your own edge cases, with
   the expected output written next to each. Run it, then run the provided tests.
6. **Debug systematically.** When something fails:
   1. Read the failing input.
   2. Say what you expected and why.
   3. Reduce it to the smallest case that fails.
   4. Print the intermediate value, e.g. the tokens.
   5. Fix it. If the fix is one line, type it yourself and say why.
7. **Next part: re-plan, don't rewrite.** Ask "does my structure still fit?", then tell the agent exactly which
   function changes and what stays the same.

## Phrases that show the rubric
- "Before I prompt, here's the structure I want…"
- "Only implement Part 1. Don't handle comparisons yet."
- "This doesn't match the spec: it says left to right, and you've used normal AND/OR precedence."
- "That's more than we need. Remove the class hierarchy and keep it as one function."
- "This is a one-line fix, so I'll just make it."
- "Let me add a test for the missing-field case before I trust this."

## Practising here
- The tests run with `python3 run_tests.py N` for Parts 1..N. Only open `parts/partN.md` once the previous part passes.
- `payout-routing/CLAUDE.md` makes Claude act like the in-editor assistant: it reads only what you name, does exactly
  what you ask, and keeps replies short. Practise by driving it, and don't let it solve the problem for you.
- Each `SOLUTION.md` has, for every part: what to clarify, the design to say out loud, a prompt to give the agent,
  what to check in its output, your own tests, and reference code to judge the agent's output against.
