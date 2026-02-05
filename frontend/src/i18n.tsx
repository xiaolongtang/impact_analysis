import React, { createContext, useContext, useMemo, useState } from "react";
import { ConfigProvider } from "antd";
import enUS from "antd/locale/en_US";
import zhCN from "antd/locale/zh_CN";

type Messages = Record<string, string>;
export type Lang = "zh" | "en";

type I18nContextValue = {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: (key: string, params?: Record<string, string | number>) => string;
};

const MESSAGES: Record<Lang, Messages> = {
  zh: {
    "app.title": "数据模型影响分析",
    "app.language": "语言",
    "chat.placeholder": "输入：想查找一下 data model 的 impact analysis",
    "chat.send": "发送",
    "chat.sessionMissing": "会话未初始化，请先发送一条消息。",
    "chat.requestFailed": "请求失败：{message}",
    "ui.missingDataKey": "缺少 data-key",
    "ui.input.placeholder": "请输入",
    "ui.submit": "提交",
    "ui.select.placeholder": "请选择",
    "ui.noOptions": "没有可选的 Data Model",
    "ui.noGraph": "暂无图数据",
    "ui.graph.loading": "图加载中...",
    "ui.graph.failed": "图加载失败：{message}",
    "ui.graph.alt": "影响分析图",
  },
  en: {
    "app.title": "Data Model Impact Analysis",
    "app.language": "Language",
    "chat.placeholder": "Type: I want to check data model impact analysis",
    "chat.send": "Send",
    "chat.sessionMissing": "Session not initialized. Please send a message first.",
    "chat.requestFailed": "Request failed: {message}",
    "ui.missingDataKey": "Missing data-key",
    "ui.input.placeholder": "Please enter",
    "ui.submit": "Submit",
    "ui.select.placeholder": "Please select",
    "ui.noOptions": "No Data Model options",
    "ui.noGraph": "No graph data",
    "ui.graph.loading": "Loading graph...",
    "ui.graph.failed": "Graph load failed: {message}",
    "ui.graph.alt": "Impact graph",
  },
};

const I18nContext = createContext<I18nContextValue | undefined>(undefined);

function formatMessage(template: string, params?: Record<string, string | number>) {
  if (!params) {
    return template;
  }
  return template.replace(/\{(\w+)\}/g, (match, key) => {
    const value = params[key];
    return value === undefined ? match : String(value);
  });
}

function getDefaultLang(): Lang {
  if (typeof window === "undefined") {
    return "zh";
  }
  const saved = window.localStorage.getItem("lang");
  if (saved === "zh" || saved === "en") {
    return saved;
  }
  const browser = window.navigator.language.toLowerCase();
  return browser.startsWith("zh") ? "zh" : "en";
}

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>(() => getDefaultLang());

  const setLang = (next: Lang) => {
    setLangState(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("lang", next);
    }
  };

  const value = useMemo<I18nContextValue>(() => {
    const t = (key: string, params?: Record<string, string | number>) => {
      const base = MESSAGES[lang]?.[key] || MESSAGES.en[key] || key;
      return formatMessage(base, params);
    };
    return { lang, setLang, t };
  }, [lang]);

  return (
    <I18nContext.Provider value={value}>
      <ConfigProvider locale={lang === "en" ? enUS : zhCN}>{children}</ConfigProvider>
    </I18nContext.Provider>
  );
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) {
    throw new Error("useI18n must be used within I18nProvider");
  }
  return ctx;
}
