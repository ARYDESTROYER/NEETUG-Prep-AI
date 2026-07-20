/**
 * @typedef {{ type: "text" | "strong" | "emphasis", text: string }} InlineToken
 * @typedef {{ content: InlineToken[], children: TutorList[] }} TutorListItem
 * @typedef {{ type: "list", ordered: boolean, items: TutorListItem[] }} TutorList
 * @typedef {{ type: "paragraph", content: InlineToken[] } | TutorList} MarkdownBlock
 * @typedef {{ depth: number, ordered: boolean, content: InlineToken[] }} FlatListItem
 */

/**
 * Parse the deliberately small Markdown subset accepted from tutor replies.
 * HTML and links are never interpreted; React renders every token as escaped text.
 *
 * @param {string} value
 * @returns {InlineToken[]}
 */
export function parseTutorInline(value) {
  const tokens = [];
  const pattern = /(\*\*([^*\n]+)\*\*|__([^_\n]+)__|\*([^*\n]+)\*|_([^_\n]+)_)/g;
  let cursor = 0;
  for (const match of value.matchAll(pattern)) {
    const index = match.index ?? 0;
    if (index > cursor) tokens.push({ type: "text", text: value.slice(cursor, index) });
    if (match[2] !== undefined || match[3] !== undefined) {
      tokens.push({ type: "strong", text: match[2] ?? match[3] });
    } else {
      tokens.push({ type: "emphasis", text: match[4] ?? match[5] ?? "" });
    }
    cursor = index + match[0].length;
  }
  if (cursor < value.length) tokens.push({ type: "text", text: value.slice(cursor) });
  return tokens.length > 0 ? tokens : [{ type: "text", text: value }];
}

/**
 * Turn indentation into a semantic list tree. Depth jumps are clamped to one
 * level at a time so malformed provider output cannot produce orphaned lists.
 *
 * @param {FlatListItem[]} flatItems
 * @returns {TutorList[]}
 */
function buildTutorLists(flatItems) {
  /** @type {TutorList[]} */
  const roots = [];
  /** @type {Array<{ list: TutorList, lastItem: TutorListItem | null }>} */
  const stack = [];

  for (const flatItem of flatItems) {
    let depth = Math.min(flatItem.depth, stack.length);
    while (depth > 0 && !stack[depth - 1]?.lastItem) depth -= 1;
    if (stack.length > depth + 1) stack.length = depth + 1;

    let context = stack[depth];
    if (!context || context.list.ordered !== flatItem.ordered) {
      const list = { type: /** @type {const} */ ("list"), ordered: flatItem.ordered, items: [] };
      const parent = depth > 0 ? stack[depth - 1]?.lastItem : null;
      if (parent) {
        parent.children.push(list);
      } else {
        depth = 0;
        roots.push(list);
      }
      context = { list, lastItem: null };
      stack[depth] = context;
      stack.length = depth + 1;
    }

    const item = { content: flatItem.content, children: [] };
    context.list.items.push(item);
    context.lastItem = item;
  }

  return roots;
}

/**
 * @param {string} value
 * @returns {MarkdownBlock[]}
 */
export function parseTutorMarkdown(value) {
  // Some model responses place Markdown bullets inline after prose despite being asked for
  // line-separated lists. Normalize only the unambiguous ` - **Bold lead**` form; ordinary
  // medical hyphens and minus signs remain untouched.
  const normalizedValue = value
    .replace(/\r\n?/g, "\n")
    .replace(/[ \t]+-\s+(?=(?:\*\*|__))/g, "\n- ");
  const lines = normalizedValue.trim().split("\n");
  if (lines.length === 1 && lines[0] === "") return [];

  const blocks = [];
  let paragraph = [];
  /** @type {FlatListItem[]} */
  let listItems = [];

  function flushParagraph() {
    const text = paragraph.join(" ").trim();
    if (text) blocks.push({ type: "paragraph", content: parseTutorInline(text) });
    paragraph = [];
  }

  function flushList() {
    if (listItems.length) blocks.push(...buildTutorLists(listItems));
    listItems = [];
  }

  for (const rawLine of lines) {
    const line = rawLine.trimEnd();
    if (!line.trim()) {
      flushParagraph();
      flushList();
      continue;
    }

    const listMatch = line.match(/^(\s*)([-+*]|\d+\.)\s+(.+)$/);
    if (listMatch) {
      flushParagraph();
      listItems.push({
        depth: Math.min(3, Math.floor(listMatch[1].replace(/\t/g, "  ").length / 2)),
        ordered: /\d+\./.test(listMatch[2]),
        content: parseTutorInline(listMatch[3].trim()),
      });
      continue;
    }

    flushList();
    paragraph.push(line.trim().replace(/^#{1,6}\s+/, ""));
  }

  flushParagraph();
  flushList();
  return blocks;
}
