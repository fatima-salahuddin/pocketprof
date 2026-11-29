# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Students** of a university class (FAST-NUCES Karachi pilot), between lectures and before deadlines, on phones and laptops in equal measure. Job: understand what was taught, find what a week covered, check an assignment brief, revise, and practise, without wondering whether the answer was made up.
- **Teachers** of those classes, on a laptop. Job: link a Google Classroom class, see exactly what was read, review and approve practice questions, calibrate how answers are phrased, and learn what students ask about.
- **Administrators**, on a laptop. Job: accounts and rosters, provisioning, configuration arms, evaluation runs, the audit log.
- **Evaluators** at the Final Year Project defence, watching a projected demo. They judge whether this is a credible, finished product.

## Product Purpose

PocketProf is a teacher-specific AI course assistant. It answers a student's question only from that class's own material on Google Classroom (slides, notes, assignment briefs, announcements), cites the exact slide, page or post, and says so when the material does not cover the question. Success: a student trusts an answer because they can open its source; a teacher trusts the tool because nothing reaches students that did not come from their material or their approval.

## Positioning

The answer and its evidence are one object. Every claim carries a numbered source that opens the passage it came from, and a refusal ("not in the class material") is a designed, first-class outcome rather than a failure. A general chatbot cannot truthfully claim either.

## Operating Context

- Google Classroom is the source of truth: posts, files, topics, class codes. Students join with the same class code.
- Teaching weeks structure everything: "what did we cover last week?", notes per week, practice per week.
- Three roles share one web app with role-specific home screens: student (classes, ask, notes, practice), teacher (classes, course management, teaching style), admin.
- Two answer modes: direct, and step by step (hints first, full answer one click away).
- Practice runs on a spaced schedule (Leitner boxes) with per-topic mastery that only the student sees.
- Teacher analytics are anonymous by design and suppressed below a minimum cohort.

## Capabilities and Constraints

- Built modules: M1 ingestion, M2 grounded assistant, M3 notes and PDF export, M4 practice, M5 style adaptation, M7 interaction design, M8 access control, M9 evaluation. M6 analytics is not started.
- Frontend: React 18, TypeScript (strict), Vite, React Router 6, one hand-written stylesheet, no UI library. Markdown is rendered to React elements, never innerHTML.
- Terminology to preserve: class, material, passage, source (S1, S2...), week, "Not in the class material", Direct answer, Step by step, sync, join code, arm.
- Status vocabulary: ready, syncing (shown as "Reading"), new ("Queued"), error ("Needs attention"), indexed, skipped, failed, withdrawn, running, done.
- The backend PDF exports (`backend/src/pocketprof/exports/pdf.py`) carry their own copy of the brand colours.

## Brand Commitments

- The name **PocketProf** is the only binding element of the previous identity (confirmed 16 Nov 2026). The previous cream-and-green look with serif headings and a "P" square mark is replaced in full.
- Voice already in the product copy and kept: plain, direct, honest about limits ("it says so"), second person, no hype.
- Must not read as: playful or childish; cold and corporate; a generic AI-startup look (purple gradients, glowing dark mode, sparkle icons); or a plain university portal.

## Evidence on Hand

- Evaluation baseline on the sample class (README): 97.5% answer-or-decline accuracy, 0% unsupported answers, citation presence and support 1.0, 1.3 s median latency (ds-v1, 40 queries, 21 Oct 2026).
- Seed demo accounts for student, teacher and admin in development and demo mode.
- No testimonials, customers, or pilot results exist yet; none may be invented.

## Product Principles

1. Evidence travels with the claim: a source is never more than one tap from the sentence it supports.
2. Declining is a feature: "not in the class material" is shown with the same care as an answer.
3. The teacher stays in control: nothing generated reaches students without the teacher's material or approval behind it.
4. The class is the unit: every screen is scoped to one class and its weeks.
5. Phones and laptops are equals: no screen is a second-class rendition of another.

## Accessibility & Inclusion

WCAG 2.1 AA: 4.5:1 text contrast, visible focus, keyboard access to every control, meaning never carried by colour alone (labels accompany every status), reduced-motion respected. Light and dark schemes both supported.
