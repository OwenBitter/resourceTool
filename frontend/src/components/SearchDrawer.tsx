import React, { useState, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Drawer, Input, List, Tag, Space, Typography, Spin, Empty, Rate, Divider,
} from 'antd';
import {
  SearchOutlined, BookOutlined, PictureOutlined, PlaySquareOutlined,
} from '@ant-design/icons';
import { searchAll } from '../api';
import type { SearchResult } from '../api';

const { Text } = Typography;

interface SearchDrawerProps {
  open: boolean;
  onClose: () => void;
}

const TYPE_CONFIG: Record<string, { icon: React.ReactNode; color: string; path: string }> = {
  book: { icon: <BookOutlined />, color: '#19c8b9', path: '/books' },
  image: { icon: <PictureOutlined />, color: '#f5a623', path: '/images' },
  movie: { icon: <PlaySquareOutlined />, color: '#7bc67e', path: '/movies' },
};

const SearchDrawer: React.FC<SearchDrawerProps> = ({ open, onClose }) => {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<{
    books: SearchResult[];
    images: SearchResult[];
    movies: SearchResult[];
    total: number;
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const timerRef = useRef<number | null>(null);

  const handleSearch = useCallback((q: string) => {
    setQuery(q);
    if (timerRef.current) {
      clearTimeout(timerRef.current);
    }
    if (!q.trim()) {
      setResults(null);
      return;
    }
    timerRef.current = window.setTimeout(async () => {
      setLoading(true);
      try {
        const res = await searchAll(q, 8);
        setResults(res);
      } catch {
        setResults(null);
      } finally {
        setLoading(false);
      }
    }, 300);
  }, []);

  const handleItemClick = (item: SearchResult) => {
    const cfg = TYPE_CONFIG[item.type];
    if (cfg) {
      navigate(`${cfg.path}/${item.id}`);
      onClose();
    }
  };

  const renderGroup = (title: string, items: SearchResult[], icon: React.ReactNode, color: string) => {
    if (!items || items.length === 0) return null;
    return (
      <div key={title} style={{ marginBottom: 16 }}>
        <div style={{ fontWeight: 600, fontSize: 14, color, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
          {icon}
          {title}
          <Text style={{ fontSize: 12, color: '#aaa', fontWeight: 400 }}>({items.length})</Text>
        </div>
        <List
          size="small"
          dataSource={items}
          renderItem={(item) => (
            <List.Item
              onClick={() => handleItemClick(item)}
              style={{
                cursor: 'pointer',
                borderRadius: 10,
                padding: '8px 12px',
                transition: 'background 0.2s',
              }}
              onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.background = '#f5f5f0'; }}
              onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.background = 'transparent'; }}
            >
              <List.Item.Meta
                title={
                  <span style={{ fontWeight: 500, fontSize: 14 }}>
                    {item.title}
                  </span>
                }
                description={
                  <Space size={4} wrap>
                    {item.subtitle && (
                      <Text style={{ fontSize: 12, color: '#8a7a6a' }}>{item.subtitle}</Text>
                    )}
                    {item.rating !== undefined && item.rating > 0 && (
                      <Rate disabled value={item.rating} count={5} style={{ fontSize: 11 }} />
                    )}
                    {item.tags && item.tags.split(',').slice(0, 2).map((t) => (
                      <Tag key={t} style={{ fontSize: 10, lineHeight: '16px', borderRadius: 6 }}>{t.trim()}</Tag>
                    ))}
                  </Space>
                }
              />
            </List.Item>
          )}
        />
      </div>
    );
  };

  return (
    <Drawer
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <SearchOutlined style={{ color: '#19c8b9' }} />
          <span>跨类型搜索</span>
        </div>
      }
      placement="right"
      width={420}
      open={open}
      onClose={onClose}
      styles={{ body: { padding: '16px 20px' } }}
    >
      <Input
        size="large"
        placeholder="搜索书名、文件名、演员、标签..."
        prefix={<SearchOutlined />}
        value={query}
        onChange={(e) => handleSearch(e.target.value)}
        autoFocus
        style={{ borderRadius: 14, marginBottom: 16 }}
        allowClear
      />

      {loading && (
        <div style={{ textAlign: 'center', padding: 40 }}>
          <Spin />
        </div>
      )}

      {!loading && query && !results?.total && (
        <Empty
          description="未找到匹配结果"
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          style={{ paddingTop: 40 }}
        />
      )}

      {results && results.total > 0 && (
        <div>
          <Text style={{ fontSize: 12, color: '#aaa', marginBottom: 12, display: 'block' }}>
            共找到 {results.total} 条结果
          </Text>
          {renderGroup('图书', results.books, TYPE_CONFIG.book.icon, TYPE_CONFIG.book.color)}
          {renderGroup('图片', results.images, TYPE_CONFIG.image.icon, TYPE_CONFIG.image.color)}
          {renderGroup('电影', results.movies, TYPE_CONFIG.movie.icon, TYPE_CONFIG.movie.color)}
        </div>
      )}

      {!query && !loading && (
        <div style={{ textAlign: 'center', padding: '60px 20px', color: '#ccc' }}>
          <SearchOutlined style={{ fontSize: 48, marginBottom: 12 }} />
          <div style={{ fontSize: 14 }}>输入关键词搜索所有资源类型</div>
        </div>
      )}
    </Drawer>
  );
};

export default SearchDrawer;
