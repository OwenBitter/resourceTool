import type { ThemeConfig } from 'antd';

/** animal-island-ui 风格主题配色 */
export const islandTheme: ThemeConfig = {
  token: {
    colorPrimary: '#19c8b9',
    colorInfo: '#19c8b9',
    colorSuccess: '#7bc67e',
    colorWarning: '#f5a623',
    colorError: '#e8685a',
    colorBgLayout: '#f8f8f0',
    colorBgContainer: '#ffffff',
    colorText: '#5a4a3a',
    colorTextSecondary: '#8a7a6a',
    colorBorder: '#e8e0d8',
    borderRadius: 16,
    borderRadiusLG: 24,
    borderRadiusSM: 12,
    fontFamily: '"Nunito", "Noto Sans SC", -apple-system, sans-serif',
    fontSize: 14,
    controlHeight: 40,
    boxShadow: '0 4px 16px rgba(90, 74, 58, 0.08)',
    boxShadowSecondary: '0 8px 32px rgba(90, 74, 58, 0.12)',
  },
  components: {
    Layout: {
      headerBg: '#ffffff',
      headerHeight: 64,
      bodyBg: '#f8f8f0',
      siderBg: '#f0ede6',
    },
    Card: {
      paddingLG: 20,
    },
    Button: {
      borderRadiusLG: 20,
      controlHeight: 40,
    },
    Table: {
      borderRadiusLG: 16,
    },
    Modal: {
      borderRadiusLG: 24,
    },
    Input: {
      borderRadius: 14,
    },
  },
};
