import React, { useState } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { Layout, Menu, theme, Button } from 'antd';
import {
  HomeOutlined,
  BookOutlined,
  PictureOutlined,
  PlaySquareOutlined,
  ImportOutlined,
  SearchOutlined,
  TagsOutlined,
  CloudDownloadOutlined,
} from '@ant-design/icons';
import SearchDrawer from '../components/SearchDrawer';

const { Sider, Content, Header } = Layout;

const ResourceLayout: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { token } = theme.useToken();
  const [searchOpen, setSearchOpen] = useState(false);

  const menuItems = [
    { key: '/', icon: <HomeOutlined />, label: '仪表盘' },
    { type: 'divider' as const },
    { key: '/books', icon: <BookOutlined />, label: '图书管理' },
    { key: '/books/import', icon: <ImportOutlined />, label: '导入图书' },
    { type: 'divider' as const },
    { key: '/images', icon: <PictureOutlined />, label: '图片管理' },
    { key: '/images/import', icon: <ImportOutlined />, label: '导入图片' },
    { type: 'divider' as const },
    { key: '/movies', icon: <PlaySquareOutlined />, label: '电影管理' },
    { type: 'divider' as const },
    { key: '/tags', icon: <TagsOutlined />, label: '标签管理' },
    { key: '/backups', icon: <CloudDownloadOutlined />, label: '备份管理' },
  ];

  const selectedKey = location.pathname === '/' ? '/' :
    location.pathname.startsWith('/books') ? '/books' :
    location.pathname.startsWith('/images') ? '/images' :
    location.pathname.startsWith('/movies') ? '/movies' :
    location.pathname.startsWith('/tags') ? '/tags' :
    location.pathname.startsWith('/backups') ? '/backups' : '/';

  return (
    <Layout style={{ minHeight: '100vh', background: token.colorBgLayout }}>
      <Sider
        width={220}
        style={{
          background: '#f0ede6',
          borderRight: '1px solid #e8e0d8',
          paddingTop: 16,
        }}
      >
        <div style={{
          textAlign: 'center',
          padding: '16px 24px 24px',
          fontSize: 20,
          fontWeight: 700,
          color: token.colorPrimary,
          letterSpacing: -0.5,
        }}>
          🏝️ resourceTool
        </div>
        <Menu
          mode="inline"
          selectedKeys={[selectedKey]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{
            background: 'transparent',
            borderRight: 'none',
            fontSize: 15,
          }}
        />
      </Sider>
      <Layout>
        <Header style={{
          background: '#ffffff',
          borderBottom: '1px solid #e8e0d8',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 32px',
          height: 64,
        }}>
          <div style={{ fontSize: 16, fontWeight: 600, color: token.colorText }}>
            本地资源管理平台
          </div>
          <Button
            type="text"
            icon={<SearchOutlined style={{ fontSize: 18 }} />}
            onClick={() => setSearchOpen(true)}
            style={{ borderRadius: 14, color: '#8a7a6a' }}
          >
            跨类型搜索
          </Button>
        </Header>
        <Content style={{
          padding: 32,
          overflow: 'auto',
          background: token.colorBgLayout,
        }}>
          <Outlet />
        </Content>
      </Layout>

      <SearchDrawer open={searchOpen} onClose={() => setSearchOpen(false)} />
    </Layout>
  );
};

export default ResourceLayout;
