import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { parseTutorInline, parseTutorMarkdown } from "../lib/safe-markdown.js";

test("tutor markdown becomes paragraphs, lists, and emphasis without raw markers", () => {
  const blocks = parseTutorMarkdown(
    "The decisive feature is **anaphylaxis**.\n\nWhy B is insufficient:\n- Treats *wheeze* only\n  - Does not reverse **shock**",
  );

  assert.deepEqual(blocks, [
    {
      type: "paragraph",
      content: [
        { type: "text", text: "The decisive feature is " },
        { type: "strong", text: "anaphylaxis" },
        { type: "text", text: "." },
      ],
    },
    {
      type: "paragraph",
      content: [{ type: "text", text: "Why B is insufficient:" }],
    },
    {
      type: "list",
      ordered: false,
      items: [
        {
          content: [
            { type: "text", text: "Treats " },
            { type: "emphasis", text: "wheeze" },
            { type: "text", text: " only" },
          ],
          children: [
            {
              type: "list",
              ordered: false,
              items: [
                {
                  content: [
                    { type: "text", text: "Does not reverse " },
                    { type: "strong", text: "shock" },
                  ],
                  children: [],
                },
              ],
            },
          ],
        },
      ],
    },
  ]);
  assert.doesNotMatch(JSON.stringify(blocks), /\*\*/);
});

test("tutor parser never interprets provider HTML or markdown links", () => {
  const unsafe = '<img src=x onerror="alert(1)"> [click](javascript:alert(1))';
  assert.deepEqual(parseTutorInline(unsafe), [{ type: "text", text: unsafe }]);
  assert.deepEqual(parseTutorMarkdown(unsafe), [
    { type: "paragraph", content: [{ type: "text", text: unsafe }] },
  ]);
});

test("empty tutor replies produce no display blocks", () => {
  assert.deepEqual(parseTutorMarkdown(" \n\n "), []);
});

test("mixed ordered and unordered indentation remains a semantic list tree", () => {
  assert.deepEqual(parseTutorMarkdown("- First clue\n  1. Check A\n  2. Check B\n- Second clue"), [
    {
      type: "list",
      ordered: false,
      items: [
        {
          content: [{ type: "text", text: "First clue" }],
          children: [
            {
              type: "list",
              ordered: true,
              items: [
                {
                  content: [{ type: "text", text: "Check A" }],
                  children: [],
                },
                {
                  content: [{ type: "text", text: "Check B" }],
                  children: [],
                },
              ],
            },
          ],
        },
        {
          content: [{ type: "text", text: "Second clue" }],
          children: [],
        },
      ],
    },
  ]);
});

test("dense inline bold-led bullets are normalized without splitting medical hyphens", () => {
  const blocks = parseTutorMarkdown(
    "This is life-threatening. - **First-line:** Give epinephrine. - **Why not B:** It treats wheeze only.",
  );

  assert.equal(blocks.length, 2);
  assert.deepEqual(blocks[0], {
    type: "paragraph",
    content: [{ type: "text", text: "This is life-threatening." }],
  });
  assert.equal(blocks[1].type, "list");
  assert.equal(blocks[1].items.length, 2);
  assert.equal(blocks[1].items[0].content[0].text, "First-line:");
  assert.equal(blocks[1].items[1].content[0].text, "Why not B:");
});

test("assistant styling and list rendering match the API role and semantic tree", () => {
  const component = readFileSync(new URL("../components/tutor-message-content.tsx", import.meta.url), "utf8");
  const styles = readFileSync(new URL("../app/globals.css", import.meta.url), "utf8");

  assert.match(styles, /\.thread-message\.assistant[^\n]*border-left-color: var\(--teal\)/);
  assert.match(styles, /\.thread-message\.learner[^\n]*border-left-color: var\(--coral\)/);
  assert.match(component, /<li key=\{itemIndex\}>[\s\S]*?<TutorList key=\{childIndex\} list=\{child\} \/>[\s\S]*?<\/li>/);
  assert.doesNotMatch(component, /tutor-list-depth/);
  assert.doesNotMatch(styles, /tutor-list-depth/);
});
