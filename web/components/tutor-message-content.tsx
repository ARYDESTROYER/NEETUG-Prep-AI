import { Fragment, type ReactNode } from "react";
import { parseTutorMarkdown } from "@/lib/safe-markdown";

type InlineToken = {
  type: "text" | "strong" | "emphasis";
  text: string;
};

type TutorListItem = {
  content: InlineToken[];
  children: TutorList[];
};

type TutorList = {
  type: "list";
  ordered: boolean;
  items: TutorListItem[];
};

function InlineContent({ tokens }: { tokens: InlineToken[] }) {
  return tokens.map((token, index): ReactNode => {
    if (token.type === "strong") return <strong key={index}>{token.text}</strong>;
    if (token.type === "emphasis") return <em key={index}>{token.text}</em>;
    return <Fragment key={index}>{token.text}</Fragment>;
  });
}

function TutorList({ list }: { list: TutorList }) {
  const List = list.ordered ? "ol" : "ul";
  return (
    <List>
      {list.items.map((item, itemIndex) => (
        <li key={itemIndex}>
          <InlineContent tokens={item.content} />
          {item.children.map((child, childIndex) => (
            <TutorList key={childIndex} list={child} />
          ))}
        </li>
      ))}
    </List>
  );
}

export function TutorMessageContent({ content }: { content: string }) {
  const blocks = parseTutorMarkdown(content);
  return (
    <div className="tutor-message-content">
      {blocks.map((block, index) => {
        if (block.type === "list") {
          return <TutorList key={index} list={block} />;
        }
        return <p key={index}><InlineContent tokens={block.content} /></p>;
      })}
    </div>
  );
}
