import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Input, Button, Space, Card, Row, Col, Tag, Modal, message, Tooltip, Image, Spin, Select,
} from 'antd';
import {
  SearchOutlined, DeleteOutlined, EyeOutlined, PlusOutlined,
  TagsOutlined, PictureOutlined,
} from '@ant-design/icons';
import { useImageStore } from '../../store/imageStore';
import { validateImagePaths } from '../../api';
import BatchActionsBar from '../../components/BatchActionsBar';
import ImageImportModal from './ImageImport';

const { confirm } = Modal;

const FORMAT_COLORS: Record<string, string> = {
  jpg: 'blue',
  jpeg: 'blue',
  png: 'orange',
  gif: 'purple',
  webp: 'cyan',
  bmp: 'green',
  tiff: 'red',
  tif: 'red',
};

const ImageGallery: React.FC = () => {
  const navigate = useNavigate();
  const {
    images, total, page, per_page, loading, search,
    loadImages, setSearch, removeImage, selectedIds,
    toggleSelect, selectAll, clearSelection,
  } = useImageStore();

  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [pathValidating, setPathValidating] = useState(false);

  useEffect(() => {
    loadImages();
  }, []);

  const handleDelete = (id: string) => {
    confirm({
      title: '确认删除',
      content: '确定要删除此图片记录吗？不会删除源文件。',
      onOk: () => removeImage(id),
      okButtonProps: { danger: true },
    });
  };

  const handleValidatePaths = async () => {
    setPathValidating(true);
    try {
      const res = await validateImagePaths();
      if (res.missing_count === 0) {
        message.success(`所有 ${res.total} 个文件路径均有效`);
      } else {
        Modal.warning({
          title: '文件路径验证结果',
          content: (
            <div>
              <p>有效: {res.valid} / {res.total}</p>
              <p style={{ color: '#ff4d4f' }}>丢失: {res.missing_count}</p>
              {res.missing.slice(0, 20).map((m) => (
                <div key={m.image_id} style={{ fontSize: 12, marginBottom: 4 }}>
                  {m.file_name}: {m.file_path || '无路径'}
                </div>
              ))}
              {res.missing.length > 20 && <div>...还有 {res.missing.length - 20} 个</div>}
            </div>
          ),
          okText: '知道了',
        });
      }
    } catch {
      message.error('验证失败');
    } finally {
      setPathValidating(false);
    }
  };

  const getFileExt = (name: string) => {
    const ext = name.split('.').pop()?.toLowerCase() || '';
    return ext;
  };

  const formatDate = (d: string) => d ? d.slice(0, 10) : '-';

  const getThumbUrl = (img: any) => {
    return img.thumb_url || '';
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <h1 className="page-title" style={{ marginBottom: 0 }}>图片管理</h1>
        <Space>
          <Button icon={<SearchOutlined />} loading={pathValidating}
            onClick={handleValidatePaths} className="island-btn">
            验证路径
          </Button>
          <Button
            type={viewMode === 'grid' ? 'primary' : 'default'}
            onClick={() => setViewMode('grid')}
            style={{ borderRadius: 14 }}
          >
            网格视图
          </Button>
          <Button
            type={viewMode === 'list' ? 'primary' : 'default'}
            onClick={() => setViewMode('list')}
            style={{ borderRadius: 14 }}
          >
            列表视图
          </Button>
          <Button type="primary" className="island-btn" icon={<PlusOutlined />}
            onClick={() => setImportModalOpen(true)}>
            导入图片
          </Button>
        </Space>
      </div>

      {/* 搜索栏 */}
      <Card className="island-card" style={{ marginBottom: 16 }}>
        <Row gutter={16} align="middle">
          <Col xs={24} sm={12} md={8}>
            <Input
              placeholder="搜索文件名、相机型号..."
              prefix={<SearchOutlined />}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onPressEnter={() => loadImages()}
              allowClear
              style={{ borderRadius: 14 }}
            />
          </Col>
          <Col>
            <Button type="primary" onClick={() => loadImages()} style={{ borderRadius: 14 }}>
              搜索
            </Button>
          </Col>
        </Row>
      </Card>

      {/* 网格视图 */}
      {viewMode === 'grid' && (
        <Spin spinning={loading}>
          {images.length === 0 ? (
            <Card className="island-card">
              <div style={{ textAlign: 'center', padding: 60, color: '#aaa' }}>
                <PictureOutlined style={{ fontSize: 48, marginBottom: 16 }} />
                <p>暂无图片数据</p>
                <Button type="primary" onClick={() => setImportModalOpen(true)}
                  className="island-btn">导入图片</Button>
              </div>
            </Card>
          ) : (
            <>
              <Row gutter={[16, 16]}>
                {images.map((img) => {
                  const isSelected = selectedIds.includes(img.image_id);
                  const ext = getFileExt(img.file_name);
                  return (
                    <Col key={img.image_id} xs={12} sm={8} md={6} lg={4}>
                      <Card
                        className="island-card"
                        hoverable
                        style={{
                          borderRadius: 16,
                          overflow: 'hidden',
                          border: isSelected ? '2px solid #19c8b9' : '1px solid #e8e0d8',
                        }}
                        bodyStyle={{ padding: 0 }}
                        onClick={() => {
                          if (isSelected) {
                            toggleSelect(img.image_id);
                          } else {
                            selectAll([...selectedIds, img.image_id]);
                          }
                        }}
                        onDoubleClick={() => navigate(`/images/${img.image_id}`)}
                        cover={
                          img.thumb_url ? (
                            <Image
                              src={img.thumb_url}
                              alt={img.file_name}
                              style={{
                                height: 160,
                                objectFit: 'cover',
                                borderRadius: '16px 16px 0 0',
                              }}
                              preview={false}
                              fallback="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgZmlsbD0iI2VlZSIvPjx0ZXh0IHg9IjUwJSIgeT0iNTAlIiBkb21pbmFudC1iYXNlbGluZT0ibWlkZGxlIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmaWxsPSIjYWFhIiBmb250LXNpemU9IjE0Ij7mmoLml6A8L3RleHQ+PC9zdmc+"
                            />
                          ) : (
                            <div style={{
                              height: 160,
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              background: '#f5f0eb',
                              color: '#ccc',
                              fontSize: 32,
                            }}>
                              <PictureOutlined />
                            </div>
                          )
                        }
                      >
                        <div style={{ padding: '8px 12px 12px' }}>
                          <div style={{
                            fontSize: 12,
                            fontWeight: 600,
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap',
                            marginBottom: 4,
                          }}>
                            {img.file_name}
                          </div>
                          <Space size={4}>
                            <Tag color={FORMAT_COLORS[ext] || 'default'} style={{ fontSize: 10, lineHeight: '16px' }}>
                              {ext}
                            </Tag>
                            {img.width > 0 && (
                              <span style={{ fontSize: 11, color: '#8a7a6a' }}>
                                {img.width}×{img.height}
                              </span>
                            )}
                          </Space>
                          <div style={{ marginTop: 4, display: 'flex', justifyContent: 'space-between' }}>
                            <span style={{ fontSize: 11, color: '#aaa' }}>{formatDate(img.added_at)}</span>
                            <Space size={0}>
                              <Tooltip title="查看详情">
                                <Button type="text" size="small" icon={<EyeOutlined />}
                                  onClick={(e) => { e.stopPropagation(); navigate(`/images/${img.image_id}`); }} />
                              </Tooltip>
                              <Tooltip title="删除">
                                <Button type="text" size="small" danger icon={<DeleteOutlined />}
                                  onClick={(e) => { e.stopPropagation(); handleDelete(img.image_id); }} />
                              </Tooltip>
                            </Space>
                          </div>
                        </div>
                      </Card>
                    </Col>
                  );
                })}
              </Row>
              <div style={{ textAlign: 'right', marginTop: 16 }}>
                <span style={{ color: '#8a7a6a', fontSize: 13 }}>
                  共 {total} 张图片
                </span>
              </div>
            </>
          )}
        </Spin>
      )}

      {/* 列表视图 */}
      {viewMode === 'list' && (
        <Card className="island-card" bodyStyle={{ padding: 0 }}>
          <Spin spinning={loading}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #e8e0d8', background: '#faf8f5' }}>
                  <th style={{ padding: '12px 16px', textAlign: 'left', width: 40 }}>
                    <input type="checkbox"
                      onChange={(e) => {
                        if (e.target.checked) selectAll(images.map((i) => i.image_id));
                        else clearSelection();
                      }}
                      checked={selectedIds.length === images.length && images.length > 0}
                    />
                  </th>
                  <th style={{ padding: '12px 16px', textAlign: 'left', color: '#5a4a3a' }}>预览</th>
                  <th style={{ padding: '12px 16px', textAlign: 'left', color: '#5a4a3a' }}>文件名</th>
                  <th style={{ padding: '12px 16px', textAlign: 'left', color: '#5a4a3a' }}>尺寸</th>
                  <th style={{ padding: '12px 16px', textAlign: 'left', color: '#5a4a3a' }}>相机</th>
                  <th style={{ padding: '12px 16px', textAlign: 'left', color: '#5a4a3a' }}>拍摄时间</th>
                  <th style={{ padding: '12px 16px', textAlign: 'left', color: '#5a4a3a' }}>标签</th>
                  <th style={{ padding: '12px 16px', textAlign: 'left', color: '#5a4a3a' }}>操作</th>
                </tr>
              </thead>
              <tbody>
                {images.map((img) => (
                  <tr key={img.image_id} style={{ borderBottom: '1px solid #f0ece6' }}>
                    <td style={{ padding: '8px 16px' }}>
                      <input type="checkbox"
                        checked={selectedIds.includes(img.image_id)}
                        onChange={() => toggleSelect(img.image_id)}
                      />
                    </td>
                    <td style={{ padding: '8px 16px' }}>
                      {img.thumb_url ? (
                        <Image
                          src={img.thumb_url}
                          alt={img.file_name}
                          width={48}
                          height={48}
                          style={{ borderRadius: 8, objectFit: 'cover' }}
                          preview={false}
                        />
                      ) : (
                        <div style={{ width: 48, height: 48, background: '#f0ece6', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#ccc' }}>
                          <PictureOutlined />
                        </div>
                      )}
                    </td>
                    <td style={{ padding: '8px 16px', maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      <a onClick={() => navigate(`/images/${img.image_id}`)} style={{ fontWeight: 500 }}>
                        {img.file_name}
                      </a>
                    </td>
                    <td style={{ padding: '8px 16px', color: '#8a7a6a', fontSize: 13 }}>
                      {img.width > 0 ? `${img.width}×${img.height}` : '-'}
                    </td>
                    <td style={{ padding: '8px 16px', color: '#8a7a6a', fontSize: 13 }}>
                      {img.camera || '-'}
                    </td>
                    <td style={{ padding: '8px 16px', color: '#8a7a6a', fontSize: 13 }}>
                      {img.taken_at ? img.taken_at.slice(0, 10) : '-'}
                    </td>
                    <td style={{ padding: '8px 16px', maxWidth: 150 }}>
                      {img.tags ? img.tags.split(',').map((t) => (
                        <Tag key={t} style={{ borderRadius: 8, fontSize: 11 }}>{t.trim()}</Tag>
                      )) : <span style={{ color: '#ddd' }}>-</span>}
                    </td>
                    <td style={{ padding: '8px 16px' }}>
                      <Space size={0}>
                        <Tooltip title="查看详情">
                          <Button type="text" size="small" icon={<EyeOutlined />}
                            onClick={() => navigate(`/images/${img.image_id}`)} />
                        </Tooltip>
                        <Tooltip title="删除">
                          <Button type="text" size="small" danger icon={<DeleteOutlined />}
                            onClick={() => handleDelete(img.image_id)} />
                        </Tooltip>
                      </Space>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {images.length === 0 && (
              <div style={{ textAlign: 'center', padding: 40, color: '#aaa' }}>暂无数据</div>
            )}
          </Spin>
          {total > 0 && (
            <div style={{ textAlign: 'right', padding: '12px 16px', color: '#8a7a6a' }}>
              共 {total} 张图片
            </div>
          )}
        </Card>
      )}

      <BatchActionsBar
        resource="images"
        selectedIds={selectedIds}
        onClear={clearSelection}
        onComplete={() => { clearSelection(); loadImages(); }}
      />

      <ImageImportModal
        open={importModalOpen}
        onClose={() => setImportModalOpen(false)}
        onSuccess={() => { loadImages(); }}
      />
    </div>
  );
};

export default ImageGallery;
