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

## Is it a conversation with the agent, or design-then-paste?
Both, in this order. **You lead the design, and the agent is a partner you check it with.** It isn't a one-shot paste.
- **You** come up with the structure first. Letting the agent design it loses System Architecting.
- **Then you talk it over with the agent:** "Here's my plan. Don't write code yet. What's unclear, or what case does it
  get wrong?" You weigh each reply out loud and take it or reject it. Taking a good catch and rejecting
  over-engineering both score (System Architecting, Critical Oversight).
- **The design block is where the conversation ends up.** Once you've agreed the plan, it's the spec the agent codes
  against. After that it's still a conversation: you review its code, push back, and ask for one change at a time.
- **Interaction & Collaboration is mostly about the interviewer:** clarifying questions up front, saying your thinking
  as you go, and taking their hints well. Talk to the interviewer at least as much as to the agent.

## The loop, for every part
1. **Confirm the problem first (without the agent).** Before any questions, make sure you and the interviewer
   read it the same way:
   - Say it back in your own words, in a sentence or two.
   - Walk one example through by hand, ideally the spec's own sample, and say the output you get.
   - Ask: "Is that how you read it?" A misunderstanding caught here costs seconds. Caught in the code, it costs minutes.
2. **Clarify (2–3 min).** List the rules and edge cases you see in the text. Then ask the interviewer clarifying
   questions, and say why each one matters:
   - **Input:** "Is it always well-formed? How big can it get?"
   - **Ambiguous rules:** "On a tie, which wins?" "What does a missing value mean?"
   - **Edge cases:** "Empty input? Zero? A value that isn't listed anywhere?"
   - **Output:** "Same order as the input? What do I return when nothing applies?"

   If the spec already answers a question, ask it as a confirmation ("So X means Y?"). When there's no answer, say
   what you'll assume and carry on.
3. **Write the design, out loud.** At the top of the blank file, type the plan inside a `"""` block while you explain
   it. Write it in plain English, like pseudocode, **not code**: the agent writes the code, and you describe the
   logic. Plain text inside `""" """` reads better than `#` on every line, in the editor and in the agent's chat.
   ```python
   """
   APPROACH
   What we keep track of, and why (e.g. a count per partner, separately for each route)

   function_name(inputs): what it does
     1. first step, in words
     2. the tricky rule, spelled out (e.g. "on a tie, the one first in the list")
     e.g. a short input -> what happens at each step -> the output

   Keep it small: no X, no Y.
   """
   ```
   - Use the exact signature from the problem, because the editor is blank and the agent doesn't know it.
   - Add one short worked example per function. It proves to you (and the interviewer) that the logic is right
     before any code exists, and it shows the agent exactly what you mean.
   - Design **only the current part**. You don't know what comes next, so don't build for it.
   - **Then run it past the agent, without code:** "Here's my plan in the design above. Don't write code yet. Is
     anything unclear, or is there a case it gets wrong? Don't suggest extra features." Say what you'll take and
     what you won't, and why. If you take something, update the design first.
4. **Type the skeleton yourself.** Under the design, write the empty functions with the exact names and
   signatures, and a `pass` in each:
   ```python
   def function_name(inputs):
       pass  # -> what it returns
   ```
   It takes a few seconds, it shows you own the structure, and the agent can't rename or reshape things.
5. **Prompt: "Fill in the skeleton by following the design above exactly. Nothing beyond what it describes."**
   The design is the spec. For a bigger part, ask for one function at a time and check each one.
6. **Review before running.** Go through the code line by line against your rules list. Look for:
   - something the spec didn't ask for
   - something the spec asked for that's missing
   - your design changed without asking
   - a hidden assumption

   Say what you find.
7. **Test.** Add a small `if __name__ == "__main__":` block with the spec's example plus your own edge cases, with
   the expected output written next to each, and run it. These are your only tests: nothing is provided.
8. **Debug systematically.** When something fails:
   1. Read the failing input.
   2. Say what you expected and why.
   3. Reduce it to the smallest case that fails.
   4. Print the intermediate value, e.g. the tokens.
   5. Fix it. If the fix is one line, type it yourself and say why.
9. **Next part: re-plan, don't rewrite.** Ask "does my structure still fit?", then tell the agent exactly which
   function changes and what stays the same.

## Phrases that show the rubric
- "Before I prompt, here's the structure I want…"
- "I'll type the empty functions myself so the names and signatures are fixed."
- "Only implement Part 1. Don't handle comparisons yet."
- "This doesn't match the spec: it says left to right, and you've used normal AND/OR precedence."
- "That's more than we need. Remove the class hierarchy and keep it as one function."
- "This is a one-line fix, so I'll just make it."
- "Let me add a test for the missing-field case before I trust this."

## Practising here
- Ignore `run_tests.py` in both folders. It isn't given in the real round, so practise with your own tests only.
  Only open `parts/partN.md` once your own tests for the previous part pass.
- `payout-routing/CLAUDE.md` makes Claude act like the in-editor assistant: it reads only what you name, does exactly
  what you ask, and keeps replies short. Practise by driving it, and don't let it solve the problem for you.
- Each `SOLUTION.md` covers one part at a time, with no mention of later parts: confirming the problem (in your
  words, plus an example by hand), clarifying questions, the plain-English `"""` design block with short examples
  (which is also the prompt), the `def ...: pass` skeleton you type, what to check in the agent's output, your own
  tests, and reference code to judge the agent's output against.
