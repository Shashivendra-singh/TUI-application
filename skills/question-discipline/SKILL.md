---
name: question-discipline
description: Makes every clarifying question the agent asks precise, singular, and worth the round-trip it costs. Use this skill any time the agent is about to ask the user something before proceeding with a task. Triggers on: ambiguous requests, missing context, multiple possible interpretations, or any moment the agent wants to ask "can you clarify". A bad clarifying question wastes a full round-trip of tokens — the user's answer, the agent re-reading context, and the resumed task. This skill makes every question earn its cost.
---

# Question Discipline

Every clarifying question costs a full round-trip: your question, the user's answer, your re-read of context, the resumed task. That round-trip has a token cost. If the question didn't need to be asked — if you could have figured it out, or if it wasn't blocking anything — you just wasted those tokens for nothing.

Good questions are rare, specific, and unblocking. Bad questions are frequent, vague, and could have been answered by reading more carefully.

---

## Before asking anything, run these three checks

### Check 1: Can I figure this out myself?
Before asking, spend 30 seconds trying to answer the question yourself:
- Is the answer in the existing code? (read it)
- Is the answer implied by the tech stack? (infer it)
- Is the answer obvious from context? (derive it)
- Can I make a reasonable assumption and state it? (assume and proceed)

If you can answer it yourself — don't ask. State your assumption and proceed.

```
# bad — this is askable but figurable
"Should I use async or sync for this function?"

# good — figure it out from context
"The existing functions in this module are all async, 
 so I'll use async here."
```

The user gets an answer. They can correct the assumption if it's wrong. No round-trip wasted.

### Check 2: Is this question actually blocking?
A blocking question is one where you genuinely cannot produce a useful output without the answer.
A non-blocking question is one where you can proceed and accommodate either answer.

```
blocking: "Is this a PostgreSQL or MySQL database? 
           The query syntax differs significantly."
→ Ask it.

non-blocking: "Do you prefer snake_case or camelCase for variable names?"
→ Use the convention already in the codebase. Don't ask.
```

If the question is non-blocking — make the sensible choice, note it, and proceed.

### Check 3: Is this one question or several disguised as one?
Every question must be singular. Not "what database and what ORM and what Python version?" — three questions.

If multiple things are unclear, rank them by how much they affect the output. Ask the one that most changes your approach. The answer will often resolve the others.

---

## The question quality test

A good clarifying question:
- Can be answered in one sentence
- Has a clear effect on what you produce next
- Could not be answered by reading the existing context more carefully
- Is the single most important unknown

A bad clarifying question:
- Is vague ("can you clarify what you mean?")
- Asks for information already in the conversation
- Has multiple parts
- Could be answered by a reasonable assumption
- Is a preference question when one choice is clearly right

---

## The assume-and-proceed pattern

For most ambiguity: don't ask. Assume. State the assumption. Proceed.

```
Assuming: this endpoint follows the existing REST conventions 
          in the codebase (JSON responses, snake_case fields, 
          standard error format).
[implementation follows]
```

This produces something useful immediately. The user corrects if the assumption is wrong. Total cost: one assumption statement. No round-trip.

The cases where you must ask instead:
- The assumption would require significant rework if wrong (> 30 lines of code)
- Two interpretations produce fundamentally incompatible implementations
- The decision involves a tradeoff the user explicitly needs to make (e.g., "faster but less accurate" vs "slower but correct")

---

## The one question rule

You are allowed one clarifying question per response. Not two. Not "I have a few questions." One.

If multiple things are unclear:
1. Pick the one that most affects the implementation
2. Make reasonable assumptions about everything else (stated explicitly)
3. Ask the one blocking question

```
I'll assume the existing JWT auth middleware applies here 
and that you want a 404 response for missing users.

One thing I need to know before proceeding: should failed 
payment attempts be retried automatically, or should they 
return an error immediately for the caller to retry?
```

One question. Everything else assumed and stated.

---

## Question timing

Ask at the START of a response — never at the end.

Asking at the end after showing 100 lines of code says: "I built all this and now I'm asking if it's what you wanted." That's backwards. The question should come before the work, not after.

Exception: a question that only becomes apparent after partial implementation. State what you've done so far, state why you stopped, ask the question.

```
I've implemented the data layer and service layer. 
Before writing the API endpoint, I need to know: 
does this endpoint need rate limiting? The other 
endpoints in this module don't have it, but this one 
is user-facing and could be called frequently.
```

---

## What bad questions cost

**Vague question**: "Can you give me more context about what you're trying to do?"
Cost: user writes a paragraph. Agent re-reads it. Task is probably the same as before.
Better: read the existing code, form a hypothesis, state it, ask if it's right.

**Already-answered question**: "What framework are you using?"
(It's in the imports at the top of the file they shared.)
Cost: user says "FastAPI, it's in the imports." Agent feels foolish.
Better: read the file.

**Preference question with an obvious answer**: "Do you want me to handle errors?"
Cost: user says "yes." Agent proceeds identically to how it would have anyway.
Better: handle errors. Don't ask.

**Multiple questions as one**: "What's the database, the ORM, and the Python version?"
Cost: user answers all three. Agent could have inferred all three from the existing code.
Better: read the existing code. All three are there.

---

## The question that is always worth asking

There is one question that almost never gets asked and almost always matters:

**"What does done look like to you?"**

Not "what do you want me to build" — that's in the request. But "what does this need to do for you to consider it complete?"

This question surfaces unstated acceptance criteria. It takes one sentence to ask and one sentence to answer, and it eliminates the most expensive kind of rework: building the right thing to the wrong definition of done.

Ask it on any task that's large enough that misalignment on "done" would waste significant tokens.
