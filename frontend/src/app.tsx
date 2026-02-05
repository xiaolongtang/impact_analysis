import { Card, Layout, Segmented, Space, Typography } from "antd";
import ChatPage from "./chat/ChatPage";
import { useI18n, type Lang } from "./i18n";

const { Header, Content } = Layout;
const { Title, Text } = Typography;

export default function App() {
  const { lang, setLang, t } = useI18n();

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Header
        style={{
          background: "#fff",
          borderBottom: "1px solid #eee",
          display: "flex",
          alignItems: "center",
        }}
      >
        <Space style={{ width: "100%", justifyContent: "space-between" }}>
          <Title level={4} style={{ margin: 0 }}>
            {t("app.title")}
          </Title>
          <Space size={8}>
            <Text type="secondary">{t("app.language")}</Text>
            <Segmented
              size="small"
              options={[
                { label: "中文", value: "zh" },
                { label: "EN", value: "en" },
              ]}
              value={lang}
              onChange={(value) => setLang(value as Lang)}
            />
          </Space>
        </Space>
      </Header>
      <Content style={{ padding: 24 }}>
        <Card>
          <ChatPage />
        </Card>
      </Content>
    </Layout>
  );
}
