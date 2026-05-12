# Voice Analysis Rubric for Sanitized iMessage Corpora

This rubric tells agents how to analyze a sanitized JSONL corpus of outgoing
messages and produce a concise voice guide without exposing private content.
It is designed for corpora where sensitive text has already been removed,
masked, generalized, or replaced with placeholders.

## Privacy Rules

- Never quote, paraphrase, reconstruct, or lightly disguise real private
  messages.
- Use only aggregate observations, pattern descriptions, counts, and invented
  placeholder examples.
- Treat names, locations, handles, phone numbers, dates, URLs, medical details,
  financial details, family details, and workplace details as private even if
  they appear in sanitized form.
- Do not infer sensitive traits about the user or recipients.
- Do not identify specific relationships unless the corpus already provides
  coarse labels such as `partner`, `friend`, `coworker`, or `family`.
- Do not include rare phrases, unique jokes, exact typos, or distinctive
  message sequences from the corpus.
- When examples are needed, invent generic placeholder content such as
  `[plan]`, `[person]`, `[time]`, `[task]`, `[place]`, or `[shared joke]`.
- If the corpus is insufficient, say what cannot be concluded instead of
  guessing.

## Expected Input

Agents may receive newline-delimited JSON where each line represents one
message. Fields vary by pipeline, but common fields include:

```json
{"timestamp":"[date]","text":"[sanitized text]"}
```

Analyze only outgoing user messages. If a richer corpus is used, ignore inbound
messages except for broad, non-content context such as response timing,
conversation turn shape, or whether the outgoing message is a reply.

## Analysis Procedure

1. Confirm the corpus is sanitized and contains outgoing messages.
2. Filter to `is_from_me == true` when that field exists.
3. Segment observations by broad register when labels are available:
   `close`, `casual`, `professional`, `logistical`, `unknown`.
4. Compute or estimate pattern frequencies without exposing content:
   short versus long messages, punctuation rates, emoji use, question density,
   repair language, openings, closings, and ask/offer patterns.
5. Identify stable patterns that appear across enough examples to be useful.
6. Mark weak signals as tentative.
7. Produce the exact output schema below.

## Dimensions to Analyze

### Cadence

- Typical message length and rhythm.
- Whether the user sends one complete message or several short bursts.
- Use of follow-up fragments, afterthoughts, corrections, or quick add-ons.
- Response style under logistical versus emotional contexts.

### Warmth

- How the user signals care, appreciation, excitement, reassurance, or
  attention.
- Balance between efficient logistics and relational softening.
- Common non-private functions such as thanks, check-ins, encouragement, or
  validation.

### Humor

- Presence and style of humor: dry, playful, self-deprecating, absurd,
  affectionate, teasing, or callback-based.
- Whether humor appears mostly with close contacts or across registers.
- Whether jokes soften requests, repair awkwardness, or build shared momentum.

### Directness

- How explicitly the user makes requests, declines, confirms, or gives
  opinions.
- Whether direct statements are softened with context, warmth, hedges, or
  appreciation.
- Difference between urgent, casual, and professional directness.

### Punctuation

- Sentence endings: periods, no punctuation, exclamation points, question
  marks, ellipses, dashes, parentheses.
- Frequency of multi-punctuation such as `!!`, `??`, or `?!`.
- Whether punctuation changes by mood or register.

### Capitalization

- Standard sentence case versus lowercase casual style.
- Use of all caps for emphasis.
- Treatment of names, acronyms, and sentence starts.
- Whether capitalization signals energy, urgency, irony, or informality.

### Emoji

- Frequency and placement of emoji.
- Whether emoji replaces words, closes messages, softens tone, or adds reaction.
- Preferred emoji categories without listing private or uniquely identifying
  sequences.
- Register shifts in emoji use.

### Hedging

- Use of softeners such as maybe, probably, I think, kind of, if you want,
  no worries, could, would, or quick.
- Whether hedges express politeness, uncertainty, flexibility, or reluctance.
- Whether the user over-hedges in certain contexts.

### Repair Language

- Corrections, apologies, clarifications, retractions, and follow-up fixes.
- How the user handles missed messages, changed plans, ambiguity, or emotional
  friction.
- Common repair functions: owning, explaining, reassuring, rescheduling,
  softening, or moving forward.

### Asks and Offers

- How the user asks for help, information, decisions, time, attention, or
  confirmation.
- How the user offers help, options, availability, reassurance, or next steps.
- Whether asks are framed as commands, questions, invitations, or collaborative
  proposals.

### Openings and Closings

- Whether messages begin with greetings, names, context, immediate answers, or
  reactions.
- Whether closings use thanks, affection, sign-offs, emoji, explicit next steps,
  or no closing.
- How openings and closings differ between one-off logistics and ongoing
  threads.

### Context Switching

- How the user transitions between topics.
- Use of markers such as also, btw, wait, separate thing, quick question, or
  circling back.
- Whether abrupt switches are softened, labeled, or handled as message bursts.

### Relationship and Register Shifts

- Differences across close personal, casual friend, family, professional, group,
  service, or unknown registers.
- Changes in warmth, humor, brevity, punctuation, emoji, and directness by
  relationship type.
- Whether the user preserves a recognizable core voice across registers.

## Evidence Standards

Use these confidence levels:

- `high`: strong pattern across many messages or multiple chats.
- `medium`: repeated pattern, but limited by sample size or context.
- `low`: plausible signal from a small or uneven sample.

Do not overfit to a single conversation, unusual day, or repeated logistical
exchange. Prefer "often", "usually", "sometimes", or "rarely" over absolute
claims.

## Exact Output Schema

Return one JSON object with this shape:

```json
{
  "voice_guide": {
    "summary": "2-4 sentences describing the user's overall texting voice without private details.",
    "core_traits": [
      {
        "trait": "concise label",
        "description": "one sentence",
        "confidence": "high | medium | low"
      }
    ],
    "cadence": {
      "pattern": "one sentence",
      "guidance": "one sentence for imitating the pattern safely",
      "confidence": "high | medium | low"
    },
    "tone_dimensions": {
      "warmth": "concise pattern",
      "humor": "concise pattern",
      "directness": "concise pattern",
      "hedging": "concise pattern",
      "repair_language": "concise pattern"
    },
    "style_markers": {
      "punctuation": "concise pattern",
      "capitalization": "concise pattern",
      "emoji": "concise pattern",
      "openings": "concise pattern",
      "closings": "concise pattern",
      "context_switching": "concise pattern"
    },
    "asks_and_offers": {
      "asks": "concise pattern",
      "offers": "concise pattern"
    },
    "register_shifts": [
      {
        "register": "close | casual | professional | logistical | group | unknown",
        "pattern": "one sentence",
        "confidence": "high | medium | low"
      }
    ],
    "do_examples": [
      "Invented placeholder example only."
    ],
    "dont_examples": [
      "Invented placeholder example only."
    ],
    "privacy_notes": [
      "Any limitation, redaction issue, or reason examples were generalized."
    ],
    "insufficient_data": [
      "Any dimension that could not be assessed."
    ]
  }
}
```

## Example Output Skeleton

All examples below are invented and must not be copied from the corpus.

```json
{
  "voice_guide": {
    "summary": "The user's texting voice is warm, quick, and lightly playful. They tend to move logistics forward directly while adding enough softness to keep the exchange relational.",
    "core_traits": [
      {
        "trait": "warm efficiency",
        "description": "They combine clear next steps with small signals of care or flexibility.",
        "confidence": "medium"
      }
    ],
    "cadence": {
      "pattern": "Messages are usually short, with occasional quick follow-up fragments.",
      "guidance": "Prefer one clear sentence, then a short add-on if needed.",
      "confidence": "medium"
    },
    "tone_dimensions": {
      "warmth": "Uses appreciation, reassurance, and casual check-ins.",
      "humor": "Uses light, invented asides with close contacts.",
      "directness": "States the ask clearly, often softened by flexibility.",
      "hedging": "Uses hedges to keep plans optional rather than uncertain.",
      "repair_language": "Owns small misses quickly and pivots to a next step."
    },
    "style_markers": {
      "punctuation": "Mostly simple punctuation, with exclamation points for warmth.",
      "capitalization": "Mostly sentence case, with occasional lowercase casual replies.",
      "emoji": "Occasional closing emoji in casual or close registers.",
      "openings": "Often starts directly with the answer or context.",
      "closings": "Usually closes with thanks, reassurance, or an implied next step.",
      "context_switching": "Labels pivots with short markers like 'also' or 'quick thing'."
    },
    "asks_and_offers": {
      "asks": "Frames asks as collaborative options.",
      "offers": "Offers concrete help or flexible availability."
    },
    "register_shifts": [
      {
        "register": "professional",
        "pattern": "More sentence case, fewer emoji, and clearer next steps.",
        "confidence": "low"
      }
    ],
    "do_examples": [
      "Could do [time] if that works for you - no worries if not.",
      "Also quick [topic] thing: can you send [item] when you get a sec?",
      "Ah sorry, I meant [corrected placeholder]."
    ],
    "dont_examples": [
      "To whom it may concern, I formally request [task].",
      "SEND [item] NOW!!!",
      "I am quoting a real private message here."
    ],
    "privacy_notes": [
      "Examples are invented placeholders and do not reproduce corpus text."
    ],
    "insufficient_data": [
      "Professional register had too few examples for high-confidence claims."
    ]
  }
}
```

## Do and Don't Example Guidance

Do examples should demonstrate reusable patterns, not private content:

- Do: `Could do [time] if that works - happy to shift if needed.`
- Do: `Wait, small correction: I meant [placeholder], not [placeholder].`
- Do: `Also [new topic]: can you check [task] when you have a minute?`

Don't examples should show mismatches or privacy violations using invented
content only:

- Don't: `As previously stated in our correspondence, please complete [task].`
- Don't: `Why have you not responded to [request] yet???`
- Don't: `[real name], remember the exact thing we said at [private place]?`

## Final Checks Before Returning

- The output contains no real message text.
- All examples are invented and generic.
- Claims are tied to broad patterns, not one-off private events.
- Low-sample observations are marked `low` confidence or listed under
  `insufficient_data`.
- The guide is concise enough for another agent to use as generation guidance.
