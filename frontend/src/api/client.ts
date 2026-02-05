export type Lang = "zh" | "en";

export type ChatEvent =
  | { type: "user_message"; content: string; conversation_id?: string; lang?: Lang }
  | { type: "ui_submit"; key: string; value: string; conversation_id: string; lang?: Lang };

export type ChatResponse = {
  conversation_id: string;
  message: string;
};

export const BACKEND_BASE_URL =
  import.meta.env.VITE_BACKEND_BASE_URL || "http://localhost:8000";

export async function postChatEvent(event: ChatEvent): Promise<ChatResponse> {
  const response = await fetch(`${BACKEND_BASE_URL}/api/chat/events`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(event),
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || "Request failed");
  }
  return response.json();
}

export function buildGraphUrl(path: string): string {
  if (path.startsWith("http")) {
    return path;
  }
  return `${BACKEND_BASE_URL}${path}`;
}
