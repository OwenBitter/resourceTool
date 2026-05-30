import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card, Descriptions, Tag, Button, Spin, Input, message, Space, Divider, Row, Col, Image,
} from 'antd';
import {
  ArrowLeftOutlined, SaveOutlined, TagsOutlined, CameraOutlined,
  EnvironmentOutlined, CalendarOutlined,
} from '@ant-design/icons';
import { fetchImage, updateImage } from '../../api';
import type { Image as ImageType } from '../../types';

const ImagePreview: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [image, setImage] = useState<ImageType | null>(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState<Partial<ImageType>>({});

  useEffect(() => {
    if (id) {
      fetchImage(id)
        .then(setImage)
        .finally(() => setLoading(false));
    }
  }, [id]);

  if (loading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />;
  if (!image) return <div>未找到该图片</div>;

  const handleSave = async () => {
    if (!id) return;
    await updateImage(id, editForm);
    message.success('已更新');
    setEditing(false);
    const updated = await fetchImage(id);
    setImage(updated);
  };

  const startEdit = () => {
    setEditForm({
      file_name: image.file_name,
      tags: image.tags,
    });
    setEditing(true);
  };

  const gpsCoords = image.gps ? image.gps.split(',').map((c) => parseFloat(c)).filter((n) => !isNaN(n)) : [];
  const hasGps = gpsCoords.length === 2;

  return (
    <div>
      <Button
        type="text"
        icon={<ArrowLeftOutlined />}
        onClick={() => navigate('/images')}
        style={{ marginBottom: 16, fontSize: 16 }}
      >
        返回图片列表
      </Button>

      <Row gutter={[24, 24]}>
        {/* 左侧：图片预览 */}
        <Col xs={24} md={14}>
          <Card className="island-card" bodyStyle={{ padding: 12 }}>
            {image.thumb_url ? (
              <Image
                src={`/api/images/${id}/file`}
                alt={image.file_name}
                style={{ width: '100%', borderRadius: 16 }}
                fallback="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAwIiBoZWlnaHQ9IjMwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iNDAwIiBoZWlnaHQ9IjMwMCIgZmlsbD0iI2VlZSIvPjx0ZXh0IHg9IjUwJSIgeT0iNTAlIiBkb21pbmFudC1iYXNlbGluZT0ibWlkZGxlIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmaWxsPSIjYWFhIiBmb250LXNpemU9IjE2Ij7mmoLml6A8L3RleHQ+PC9zdmc+"
              />
            ) : (
              <div style={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#f5f0eb', color: '#ccc', fontSize: 48 }}>
                无法加载图片
              </div>
            )}
          </Card>
        </Col>

        {/* 右侧：元数据 */}
        <Col xs={24} md={10}>
          <Card
            className="island-card"
            title={<span style={{ fontSize: 16, fontWeight: 700 }}>{image.file_name}</span>}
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
            <Descriptions column={1} colon={false} size="small">
              <Descriptions.Item label="文件名">
                {editing ? (
                  <Input value={editForm.file_name}
                    onChange={(e) => setEditForm({ ...editForm, file_name: e.target.value })}
                    style={{ borderRadius: 12 }} />
                ) : image.file_name}
              </Descriptions.Item>
              <Descriptions.Item label="文件大小">{image.file_size ? `${(Number(image.file_size) / 1024 / 1024).toFixed(2)} MB` : '-'}</Descriptions.Item>
              <Descriptions.Item label="尺寸">
                {image.width > 0 ? `${image.width} × ${image.height} px` : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="添加时间">
                {image.added_at ? image.added_at.slice(0, 10) : '-'}
              </Descriptions.Item>
            </Descriptions>

            <Divider style={{ margin: '12px 0' }} />

            <div style={{ fontWeight: 600, marginBottom: 8, color: '#5a4a3a' }}>
              <CameraOutlined /> 相机信息
            </div>
            <Descriptions column={1} colon={false} size="small">
              <Descriptions.Item label="相机型号">{image.camera || '-'}</Descriptions.Item>
              <Descriptions.Item label="拍摄时间">
                {image.taken_at ? (
                  <span><CalendarOutlined /> {image.taken_at.slice(0, 19)}</span>
                ) : '-'}
              </Descriptions.Item>
              <Descriptions.Item label="GPS 坐标">
                {hasGps ? (
                  <span>
                    <EnvironmentOutlined /> {gpsCoords[0]}, {gpsCoords[1]}
                  </span>
                ) : '-'}
              </Descriptions.Item>
            </Descriptions>

            <Divider style={{ margin: '12px 0' }} />

            <div style={{ fontWeight: 600, marginBottom: 8, color: '#5a4a3a' }}>
              <TagsOutlined /> 标签
            </div>
            {editing ? (
              <Input
                value={editForm.tags}
                onChange={(e) => setEditForm({ ...editForm, tags: e.target.value })}
                placeholder="逗号分隔多个标签"
                style={{ borderRadius: 12 }}
              />
            ) : (
              <div>
                {image.tags ? image.tags.split(',').map((t) => (
                  <Tag key={t} style={{ borderRadius: 8, marginBottom: 4 }}>{t.trim()}</Tag>
                )) : <span style={{ color: '#ccc' }}>暂无标签</span>}
              </div>
            )}

            <Divider style={{ margin: '12px 0' }} />

            <div style={{ fontWeight: 600, marginBottom: 8, color: '#5a4a3a' }}>指纹信息</div>
            <Descriptions column={1} colon={false} size="small">
              <Descriptions.Item label="MD5">
                <code style={{ fontSize: 11 }}>{image.md5 || '-'}</code>
              </Descriptions.Item>
              <Descriptions.Item label="感知哈希">
                <code style={{ fontSize: 11 }}>{image.phash || '-'}</code>
              </Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default ImagePreview;
