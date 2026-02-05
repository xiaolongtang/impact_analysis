import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";

import XGraph from "./components/XGraph";
import XInput from "./components/XInput";
import XSelect from "./components/XSelect";
import XTable from "./components/XTable";

type RendererProps = {
  content: string;
  onUiSubmit: (key: string, value: string) => void;
};

function getAttr(props: Record<string, unknown>, name: string): string | undefined {
  const camelName = name.replace(/-([a-z])/g, (_, c) => c.toUpperCase());
  return (props[name] as string) || (props[camelName] as string);
}

export default function XMarkdownRenderer({ content, onUiSubmit }: RendererProps) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      rehypePlugins={[rehypeRaw]}
      components={{
        "x-input": (props) => (
          <XInput
            dataKey={getAttr(props, "data-key")}
            label={getAttr(props, "data-label")}
            placeholder={getAttr(props, "data-placeholder")}
            submitText={getAttr(props, "data-submit-text")}
            onSubmit={onUiSubmit}
          />
        ),
        "x-select": (props) => (
          <XSelect
            dataKey={getAttr(props, "data-key")}
            label={getAttr(props, "data-label")}
            optionsJson={getAttr(props, "data-options")}
            submitText={getAttr(props, "data-submit-text")}
            onSubmit={onUiSubmit}
          />
        ),
        "x-graph": (props) => (
          <XGraph
            src={getAttr(props, "data-src") || ""}
            jsonUrl={getAttr(props, "data-json") || ""}
          />
        ),
        "x-table": (props) => (
          <XTable
            dataKey={getAttr(props, "data-key")}
            label={getAttr(props, "data-label")}
            rowsJson={getAttr(props, "data-rows")}
            submitText={getAttr(props, "data-submit-text")}
            onSubmit={onUiSubmit}
          />
        ),
      }}
    >
      {content}
    </ReactMarkdown>
  );
}
