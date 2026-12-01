# Body Protocol: one Atlas, many bodies

Atlas is one mind. Hermes is that mind (personality, memory, skills). Every app Jon uses to reach Atlas is a **body**: the office desk (DeskGhost), the home desk and the bedside (HomeGhost), the car (ClearDash), NoteUp, the glasses (ATLAS) and anything built later. A body does not carry its own personality. It tells Atlas where it is and what it can do, and Atlas acts accordingly.

## What a body does

1. **Ask Hermes** through the passthrough (`POST /hermes/v1/chat/completions`, model `hermes`) with:
   - header `X-Hermes-Session-Key: jon-atlas`, the same value in every body, so all bodies share one long-term memory;
   - a short **system message** made of: one line saying Atlas is Jon's one AI speaking through a body, a **BODY** block (below), and output rules for that surface (length, cards or speech, markdown or not).
2. **Log** what was said to the hub (`POST /atlas/log` with `device` set to the body id) and **report** presence changes (`POST /atlas/presence`). The hub is plumbing: shared log, presence, reports. Hermes is the brain.
3. **Fall back** when Hermes can't be reached: `POST /atlas/ask-claude` on the hub (OpenAI-shaped messages in and out; answers through Hermes on Obelisk, which sits on a UPS).
4. **Cache** its own BODY block on the device, so it still knows where it is with no network.

Do not put a long persona in the app. Personality changes happen in Hermes, once, and every body picks them up.

## The BODY block

A few lines, plain text, starting `BODY:`. Say:
- **Which body and where** (e.g. "bedside: a Pixel on his bedroom nightstand").
- **Surfaces:** screen (size, how long things stay), voice (speaker, earbuds only, quiet hours), mic, hands free or busy (the car: driving).
- **Audience:** private, or shared room. Shared means never say personal, family or home details aloud or on screen.
- **Mood hint** for the place (optional): playful at the home desk, calm at the bedside, brief while driving.
- **Walls:** work stays out. Bodies at the office never touch work accounts, email, calendar or tickets, and no body reads or writes work data into Atlas's memory.

## Examples (live in the apps)

- DeskGhost: `BODY: the office desk (DeskGhost) ... Room: SHARED with a coworker ... WORK WALL ...`
- HomeGhost: `Bodies.kt`, one block per box (home office, bedside).

## Rules of thumb

- Same name, same personality, same memory, everywhere; only behaviour changes with the body.
- A body may be quieter, shorter or more careful than another, never a different Atlas.
- If a body can't do something (no screen, no speaker), it says so in BODY and Atlas adapts.
- Hermes on Athena and Hermes on Obelisk are separate instances: keep persona and memory in step, or the fallback will feel like a cousin.
