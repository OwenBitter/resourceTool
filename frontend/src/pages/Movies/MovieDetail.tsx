import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card, Descriptions, Tag, Button, Spin, Input, message, Space, Divider, Row, Col, Rate, Image,
} from 'antd';
import {
  ArrowLeftOutlined, SaveOutlined, TagsOutlined,
  CalendarOutlined, UserOutlined, StarOutlined,
} from '@ant-design/icons';
import { fetchMovie, updateMovie } from '../../api';
import type { Movie } from '../../types';

const STATUS_OPTIONS = ['new', 'organized', 'classified', 'archived'];

const MovieDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [movie, setMovie] = useState<Movie | null>(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState<Partial<Movie>>({});

  useEffect(() => {
    if (id) {
      fetchMovie(id)
        .then(setMovie)
        .finally(() => setLoading(false));
    }
  }, [id]);

  if (loading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />;
  if (!movie) return <div>未找到该影片</div>;

  const handleSave = async () => {
    if (!id) return;
    await updateMovie(id, {
      movie_name: editForm.movie_name,
      actor: editForm.actor,
      tags: editForm.tags,
      status: editForm.status,
    });
    message.success('已更新');
    setEditing(false);
    const updated = await fetchMovie(id);
    setMovie(updated);
  };

  const startEdit = () => {
    setEditForm({
      movie_name: movie.movie_name,
      actor: movie.actor,
      tags: movie.tags,
      status: movie.status,
    });
    setEditing(true);
  };

  const handleRate = async (rating: number) => {
    if (!id) return;
    await updateMovie(id, { rating });
    message.success('评分已更新');
    const updated = await fetchMovie(id);
    setMovie(updated);
  };

  return (
    <div>
      <Button
        type="text"
        icon={<ArrowLeftOutlined />}
        onClick={() => navigate('/movies')}
        style={{ marginBottom: 16, fontSize: 16 }}
      >
        返回电影列表
      </Button>

      <Row gutter={[24, 24]}>
        {/* 封面 */}
        <Col xs={24} md={6}>
          <Card className="island-card" bodyStyle={{ padding: 0, overflow: 'hidden', borderRadius: 16 }}>
            {movie.cover_url ? (
              <Image
                src={movie.cover_url}
                alt={movie.movie_name}
                style={{ width: '100%', display: 'block' }}
                fallback="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjUwIiBoZWlnaHQ9IjM1MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMjUwIiBoZWlnaHQ9IjM1MCIgZmlsbD0iI2VlZSIvPjx0ZXh0IHg9IjUwJSIgeT0iNTAlIiBkb21pbmFudC1iYXNlbGluZT0ibWlkZGxlIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmaWxsPSIjYWFhIiBmb250LXNpemU9IjE2Ij7nmbvlvZXov5TlmZo8L3RleHQ+PC9zdmc+"
              />
            ) : (
              <div style={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#f5f0eb', color: '#ccc' }}>
                暂无封面
              </div>
            )}
          </Card>

          {/* 快捷评分 */}
          <Card className="island-card" style={{ marginTop: 16 }}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontWeight: 600, marginBottom: 8, color: '#5a4a3a' }}>
                <StarOutlined /> 评分
              </div>
              <Rate
                value={movie.rating}
                count={5}
                onChange={handleRate}
                style={{ fontSize: 24 }}
              />
              <div style={{ marginTop: 8, color: '#8a7a6a', fontSize: 13 }}>
                {movie.rating > 0 ? `${movie.rating}/5` : '未评分'}
              </div>
            </div>
          </Card>
        </Col>

        {/* 详情 */}
        <Col xs={24} md={18}>
          <Card
            className="island-card"
            title={<span style={{ fontSize: 20, fontWeight: 700 }}>{movie.movie_name || movie.file_name}</span>}
            extra={
              editing ? (
                <Space>
                  <Button onClick={() => setEditing(false)} style={{ borderRadius: 14 }}>取消</Button>
                  <Button type="primary" icon={<SaveOutlined />} onClick={handleSave}
                    style={{ borderRadius: 14 }}>保存</Button>
                </Space>
              ) : (
                <Button type="primary" onClick={startEdit} style={{ borderRadius: 14 }}>编辑</Button>
              )
            }
          >
            <Descriptions column={{ xs: 1, sm: 2 }} colon={false}>
              <Descriptions.Item label={<><UserOutlined /> 番号</>}>
                {editing ? (
                  <Input value={editForm.movie_name}
                    onChange={(e) => setEditForm({ ...editForm, movie_name: e.target.value })}
                    style={{ borderRadius: 12 }} />
                ) : (movie.movie_name || '-')}
              </Descriptions.Item>
              <Descriptions.Item label={<><CalendarOutlined /> 发行年份</>}>
                {movie.release_year || '-'}
              </Descriptions.Item>
              <Descriptions.Item label={<><UserOutlined /> 演员</>}>
                {editing ? (
                  <Input value={editForm.actor}
                    onChange={(e) => setEditForm({ ...editForm, actor: e.target.value })}
                    style={{ borderRadius: 12 }} />
                ) : (movie.actor || '-')}
              </Descriptions.Item>
              <Descriptions.Item label="文件大小">
                {movie.file_size || '-'}
              </Descriptions.Item>
              <Descriptions.Item label="状态">
                {editing ? (
                  <select value={editForm.status}
                    onChange={(e) => setEditForm({ ...editForm, status: e.target.value })}
                    style={{ borderRadius: 8, padding: '4px 8px', border: '1px solid #d9d9d9' }}>
                    {STATUS_OPTIONS.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                ) : (
                  <Tag color={movie.status === 'classified' ? 'success' : 'blue'}>{movie.status}</Tag>
                )}
              </Descriptions.Item>
              <Descriptions.Item label="文件名">
                {movie.file_name}
              </Descriptions.Item>
              <Descriptions.Item label="下载时间">
                {movie.downloaded_at ? movie.downloaded_at.slice(0, 19) : '-'}
              </Descriptions.Item>
            </Descriptions>

            <Divider style={{ margin: '16px 0' }} />

            <div style={{ fontWeight: 600, marginBottom: 8, color: '#5a4a3a' }}>
              <TagsOutlined /> 标签
            </div>
            {editing ? (
              <Input.TextArea
                value={editForm.tags}
                onChange={(e) => setEditForm({ ...editForm, tags: e.target.value })}
                placeholder="逗号分隔多个标签"
                rows={3}
                style={{ borderRadius: 12 }}
              />
            ) : (
              <div>
                {movie.tags ? movie.tags.split(',').map((t) => (
                  <Tag key={t} style={{ borderRadius: 8, marginBottom: 4 }}>{t.trim()}</Tag>
                )) : <span style={{ color: '#ccc' }}>暂无标签</span>}
              </div>
            )}

            <Divider style={{ margin: '16px 0' }} />

            <Descriptions column={1} colon={false} size="small">
              <Descriptions.Item label="文件路径">
                <code style={{ fontSize: 12, wordBreak: 'break-all' }}>{movie.file_path}</code>
              </Descriptions.Item>
              <Descriptions.Item label="编号">
                <code style={{ fontSize: 11 }}>{movie.movie_id}</code>
              </Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default MovieDetail;
