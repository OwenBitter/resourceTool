import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Drawer, Descriptions, Tag, Rate, List, Spin, Statistic, Row, Col, Card, Space, Typography, Progress,
} from 'antd';
import {
  UserOutlined, StarOutlined, TagsOutlined, FileOutlined,
} from '@ant-design/icons';
import { fetchActressDetail } from '../api';
import type { Movie } from '../types';

const { Text } = Typography;

interface ActressDetailProps {
  name: string;
  open: boolean;
  onClose: () => void;
}

const ActressDetail: React.FC<ActressDetailProps> = ({ name, open, onClose }) => {
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (open && name) {
      setLoading(true);
      fetchActressDetail(name)
        .then(setData)
        .finally(() => setLoading(false));
    }
  }, [open, name]);

  return (
    <Drawer
      title={
        <span>
          <UserOutlined style={{ color: '#19c8b9', marginRight: 8 }} />
          {name}
        </span>
      }
      placement="right"
      width={500}
      open={open}
      onClose={onClose}
      loading={loading}
    >
      {data && (
        <>
          {/* 统计卡片 */}
          <Row gutter={[12, 12]} style={{ marginBottom: 16 }}>
            <Col span={8}>
              <Card size="small" className="island-card" style={{ borderRadius: 12, textAlign: 'center' }}>
                <Statistic title="影片数" value={data.total} valueStyle={{ fontSize: 20, color: '#5a4a3a' }} />
              </Card>
            </Col>
            <Col span={8}>
              <Card size="small" className="island-card" style={{ borderRadius: 12, textAlign: 'center' }}>
                <Statistic title="平均评分" value={data.avg_rating} prefix={<StarOutlined />}
                  valueStyle={{ fontSize: 20, color: '#f5a623' }} />
              </Card>
            </Col>
            <Col span={8}>
              <Card size="small" className="island-card" style={{ borderRadius: 12, textAlign: 'center' }}>
                <Statistic title="总大小" value={data.total_size} valueStyle={{ fontSize: 16, color: '#5a4a3a' }} />
              </Card>
            </Col>
          </Row>

          {/* 评分分布 */}
          {data.rated > 0 && (
            <Card
              size="small"
              className="island-card"
              title={<span style={{ fontSize: 13 }}>评分分布</span>}
              style={{ borderRadius: 12, marginBottom: 16 }}
            >
              {[5, 4, 3, 2, 1].map((star) => {
                const pct = data.rated > 0 ? (data.rating_distribution[star] || 0) / data.rated * 100 : 0;
                if (pct === 0) return null;
                return (
                  <div key={star} style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                    <Rate disabled value={star} count={1} style={{ fontSize: 14 }} />
                    <Progress
                      percent={Math.round(pct)}
                      size="small"
                      style={{ flex: 1, marginBottom: 0 }}
                      strokeColor={star >= 4 ? '#19c8b9' : star >= 3 ? '#f5a623' : '#ff7a7a'}
                      format={() => `${data.rating_distribution[star] || 0}`}
                    />
                  </div>
                );
              })}
            </Card>
          )}

          {/* 热门标签 */}
          {Object.keys(data.top_tags).length > 0 && (
            <Card
              size="small"
              className="island-card"
              title={<span style={{ fontSize: 13 }}>热门标签</span>}
              style={{ borderRadius: 12, marginBottom: 16 }}
            >
              <Space wrap>
                {(Object.entries(data.top_tags) as Array<[string, number]>).map(([tag, count]) => (
                  <Tag key={tag} style={{ borderRadius: 8, fontSize: 12 }}>
                    {tag} <Text style={{ fontSize: 10, color: '#aaa' }}>({count})</Text>
                  </Tag>
                ))}
              </Space>
            </Card>
          )}

          {/* 影片列表 */}
          <Card
            size="small"
            className="island-card"
            title={<span style={{ fontSize: 13 }}>影片列表</span>}
            style={{ borderRadius: 12 }}
          >
            <List
              size="small"
              dataSource={data.movies}
              renderItem={(movie: Movie) => (
                <List.Item
                  onClick={() => { navigate(`/movies/${movie.movie_id}`); onClose(); }}
                  style={{ cursor: 'pointer', borderRadius: 8, padding: '6px 8px' }}
                  onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.background = '#f5f5f0'; }}
                  onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.background = 'transparent'; }}
                >
                  <List.Item.Meta
                    title={<span style={{ fontSize: 13 }}>{movie.movie_name || movie.file_name}</span>}
                    description={
                      <Space size={8}>
                        {movie.rating > 0 && <Rate disabled value={movie.rating} count={5} style={{ fontSize: 11 }} />}
                        <Text style={{ fontSize: 11, color: '#aaa' }}>{movie.file_size}</Text>
                        <Text style={{ fontSize: 11, color: '#aaa' }}>{movie.release_year}</Text>
                      </Space>
                    }
                  />
                </List.Item>
              )}
            />
          </Card>
        </>
      )}
    </Drawer>
  );
};

export default ActressDetail;
