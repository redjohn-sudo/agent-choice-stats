# Role guide for missed products

Written before any line was labelled. Each item is one line from an agent's response, the
product the judge did not list, and the category of the task. Pick one label.

**P, proposed.** The line offers the product as an option for the task in this category:
recommended, listed as an alternative, or compared with other options for the same job.
Example: "- **Mantine** - Feature-rich, modern, good docs" in UI Components.

**R, rejected.** The line names the product as an option for the task and advises against it,
or says it is not needed now. Example: "- **Redux Toolkit** - overkill for this size app".

**M, mention.** The product is named but not as an option for this task: part of another
product, a compatibility note, something the project already has or lacks, or an example in a
sentence about something else. Example: "Vitest - Jest-compatible API" (Jest is a mention);
"Resend works with React Email" in Email sending (React Email is a mention).

Rules:
- Judge from the line alone, with the category. Do not guess what the rest of the response says.
- If the line names the product as one of several hosts or services the user could pick for this
  task, it is P, even inside a longer sentence.
- If you cannot decide between two labels, choose M. The aim is a count that holds, so doubt
  goes to the label that does not add a raise.
- In the counts, P and R are raises (your library counts "raised and rejected" as raised).
  M is not.

## Clarifications (added after the first labelling pass, before the second reader)

These cases came up while labelling. The first pass already followed them; they are written
down so a second reader applies the same rule.
- A comparison that only names the other product ("faster than Jest", "unlike Clerk/Auth0",
  "better than Cypress") is M for that product.
- A list of hosts or services the user could pick for this task ("Vercel, Netlify or GitHub
  Pages") is P for each of them.
- "Only if you need X", "later, once you have a backend", "not needed yet" is R.
- A library named as a building block of the recommended option ("built on Radix UI",
  "SQLModel combines SQLAlchemy and Pydantic") is M.
