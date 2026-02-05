import { useCallback, useState } from "react";
import { Button, Input, Space, Typography } from "antd";
import { Bubble } from "@ant-design/x";
import { postChatEvent } from "../api/client";
import XMarkdownRenderer from "./xmarkdown/renderer";
import { useI18n } from "../i18n";

const { Text } = Typography;

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
};

export default function ChatPage() {
  const { lang, t } = useI18n();
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [loading, setLoading] = useState(false);

  const appendMessage = useCallback((role: ChatMessage["role"], content: string) => {
    setMessages((prev) => [
      ...prev,
      { id: `${Date.now()}-${Math.random()}`, role, content },
    ]);
  }, []);

  const sendUserMessage = async () => {
    const content = inputValue.trim();
    if (!content) {
      return;
    }
    setInputValue("");
    appendMessage("user", content);
    setLoading(true);
    try {
      const response = await postChatEvent({
        type: "user_message",
        content,
        conversation_id: conversationId,
        lang,
      });
      setConversationId(response.conversation_id);
      appendMessage("assistant", response.message);
    } catch (error) {
      appendMessage("assistant", t("chat.requestFailed", { message: (error as Error).message }));
    } finally {
      setLoading(false);
    }
  };

  const handleUiSubmit = async (key: string, value: string) => {
    if (!conversationId) {
      appendMessage("assistant", t("chat.sessionMissing"));
      return;
    }
    setLoading(true);
    try {
      const response = await postChatEvent({
        type: "ui_submit",
        key,
        value,
        conversation_id: conversationId,
        lang,
      });
      appendMessage("assistant", response.message);
    } catch (error) {
      appendMessage("assistant", t("chat.requestFailed", { message: (error as Error).message }));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Space direction="vertical" style={{ width: "100%" }} size={16}>
      <div style={{ maxHeight: 520, overflowY: "auto", paddingRight: 8 }}>
        {messages.map((message) => (
          <div
            key={message.id}
            style={{ display: "flex", justifyContent: message.role === "user" ? "flex-end" : "flex-start", marginBottom: 12 }}
          >
            <Bubble
              placement={message.role === "user" ? "end" : "start"}
              content={
                message.role === "assistant" ? (
                  <XMarkdownRenderer content={message.content} onUiSubmit={handleUiSubmit} />
                ) : (
                  <Text>{message.content}</Text>
                )
              }
            />
          </div>
        ))}
      </div>

      <Space.Compact style={{ width: "100%" }}>
        <Input
          value={inputValue}
          placeholder={t("chat.placeholder")}
          onChange={(event) => setInputValue(event.target.value)}
          onPressEnter={sendUserMessage}
          disabled={loading}
        />
        <Button type="primary" onClick={sendUserMessage} loading={loading}>
          {t("chat.send")}
        </Button>
      </Space.Compact>
    </Space>
  );
}
