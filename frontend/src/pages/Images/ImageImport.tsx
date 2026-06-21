import React, { useState } from 'react';
import {
  Card, Button, Input, List, Tag, message, Steps, Result, Space, Alert, Typography, Row, Col, Statistic, Modal, Table, Spin,
} from 'antd';
import {
  FileAddOutlined, ImportOutlined, CheckCircleOutlined,
  WarningOutlined, PictureOutlined,
} from '@ant-design/icons';
import { importImages, previewImportImages, fetchImageDuplicates } from '../../api';

const { TextArea } = Input;
const { Text, Title } = Typography;

interface PreviewItem {
  file_path: string;
  file_name: string;
  file_size?: number;
  width?: number;
  height?: number;
  camera?: string;
  taken_at?: string;
  md5?: string;
  phash?: string;
  is_duplicate?: boolean;
  status?: string;
  reason?: string;
}

interface ImportResultItem {
  file_path: string;
  file_name: string;
  width?: number;
  height?: number;
  md5?: string;
  status: string;
}

interface ImageImportModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess?: () => void;
}

const ImageImportModal: React.FC<ImageImportModalProps> = ({ open, onClose, onSuccess }) => {
  const [step, setStep] = useState(0);
  const [filePaths, setFilePaths] = useState('');
  const [previewResults, setPreviewResults] = useState<PreviewItem[]>([]);
  const [importResults, setImportResults] = useState<ImportResultItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [duplicatesModalOpen, setDuplicatesModalOpen] = useState(false);
  const [dupData, setDupData] = useState<any>(null);

  const resetState = () => {
    setStep(0);
    setFilePaths('');
    setPreviewResults([]);
    setImportResults([]);
  };

  const handleClose = () => {
    resetState();
    onClose();
  };

  const handlePreview = async () => {
    const paths = filePaths.split('\n').map((p) => p.trim()).filter(Boolean);
    if (!paths.length) {
      message.warning('请输入文件路径');
      return;
    }

    setLoading(true);
    try {
      const res = await previewImportImages(paths.slice(0, 50));
      setPreviewResults(res.results || []);
      setStep(1);
    } catch (e) {
      message.error('预览失败');
    }
    setLoading(false);
  };

  const handleImport = async () => {
    const paths = previewResults.map((r) => r.file_path);
    setLoading(true);
    try {
      const results = await importImages(paths);
      // 转换 API 返回类型为本地接口
      const mapped: ImportResultItem[] = results.map((r: any) => ({
        file_path: r.file_path,
        file_name: r.file_name,
        width: r.width,
        height: r.height,
        md5: r.md5,
        status: r.status || 'added',
      }));
      setImportResults(mapped);
      setStep(2);
      const imported = mapped.filter((r) => r.status !== 'error' && r.status !== 'skipped').length;
      const duplicates = mapped.filter((r) => r.status === 'duplicate').length;
      message.success(`成功导入 ${imported} 张图片${duplicates > 0 ? `，${duplicates} 张重复跳过` : ''}`);
    } catch {
      message.error('导入失败');
    }
    setLoading(false);
  };

  const handleCheckDuplicates = async () => {
    try {
      const data = await fetchImageDuplicates();
      setDupData(data);
      setDuplicatesModalOpen(true);
    } catch {
      message.error('获取去重数据失败');
    }
  };

  const handleImportDone = () => {
    resetState();
    onSuccess?.();
    onClose();
  };

  const duplicatesCount = previewResults.filter((r) => r.is_duplicate).length;
  const validResults = previewResults.filter((r) => r.status !== 'not_found' && r.status !== 'skipped');
  const newCount = previewResults.filter((r) => !r.is_duplicate && r.status !== 'not_found' && r.status !== 'skipped').length;

  return (
    <Modal
      title="导入图片"
      open={open}
      onCancel={handleClose}
      footer={null}
      width={800}
      destroyOnClose
    >
      <Steps
        current={step}
        style={{ marginBottom: 32 }}
        items={[
          { title: '输入文件路径', icon: <FileAddOutlined /> },
          { title: '预览分析结果', icon: <CheckCircleOutlined /> },
          { title: '完成导入', icon: <ImportOutlined /> },
        ]}
      />

      {step === 0 && (
        <div>
          <Card className="island-card">
            <Alert
              message="提示"
              description="输入图片文件路径，每行一个。支持 jpg/png/gif/webp/bmp/tiff 格式。系统会自动提取 EXIF 信息、计算哈希指纹。"
              type="info"
              showIcon
              style={{ borderRadius: 14, marginBottom: 16 }}
            />
            <TextArea
              rows={10}
              value={filePaths}
              onChange={(e) => setFilePaths(e.target.value)}
              placeholder={'C:\\Users\\...\\IMG_0001.jpg\nC:\\Users\\...\\风景照片.png\n'}
              style={{ borderRadius: 14, fontFamily: 'monospace', fontSize: 13 }}
            />
            <Space style={{ marginTop: 16 }}>
              <Button type="primary" size="large" onClick={handlePreview} loading={loading}
                className="island-btn" icon={<CheckCircleOutlined />}>
                预览分析
              </Button>
            </Space>
          </Card>

          <Card className="island-card" style={{ marginTop: 16 }}>
            <Space direction="vertical" style={{ width: '100%' }}>
              <div style={{ fontWeight: 600, color: '#5a4a3a' }}>快捷操作</div>
              <Button icon={<PictureOutlined />} onClick={handleCheckDuplicates}
                style={{ borderRadius: 14 }}>
                查看已有重复图片
              </Button>
            </Space>
          </Card>
        </div>
      )}

      {step === 1 && (
        <Card className="island-card"
          title={<span style={{ fontWeight: 600 }}>分析预览（共 {previewResults.length} 个文件）</span>}>
          {/* 统计卡片 */}
          <Row gutter={16} style={{ marginBottom: 16 }}>
            <Col span={8}>
              <Card size="small" style={{ borderRadius: 12, textAlign: 'center' }}>
                <Statistic title="总文件数" value={previewResults.length}
                  valueStyle={{ color: '#19c8b9', fontWeight: 700 }} />
              </Card>
            </Col>
            <Col span={8}>
              <Card size="small" style={{ borderRadius: 12, textAlign: 'center' }}>
                <Statistic title="新增" value={newCount}
                  valueStyle={{ color: '#7bc67e', fontWeight: 700 }} />
              </Card>
            </Col>
            <Col span={8}>
              <Card size="small" style={{ borderRadius: 12, textAlign: 'center' }}>
                <Statistic title="重复" value={duplicatesCount}
                  valueStyle={{ color: '#f5a623', fontWeight: 700 }} />
              </Card>
            </Col>
          </Row>

          <List
            dataSource={previewResults}
            renderItem={(item) => (
              <List.Item>
                <div style={{ width: '100%' }}>
                  <div style={{ fontWeight: 600, fontSize: 13, color: '#8a7a6a', marginBottom: 4 }}>
                    {item.file_path}
                  </div>
                  <Space wrap>
                    {item.is_duplicate ? (
                      <Tag color="warning" icon={<WarningOutlined />}>已存在（重复）</Tag>
                    ) : (
                      <Tag color="success">新增</Tag>
                    )}
                    {!!item.width && item.width > 0 && <Tag color="blue">{item.width}×{item.height}</Tag>}
                    {item.camera && <Tag color="green">{item.camera}</Tag>}
                    {item.taken_at && <Tag>{item.taken_at.slice(0, 10)}</Tag>}
                    <Tag>{item.file_name.split('.').pop()}</Tag>
                  </Space>
                </div>
              </List.Item>
            )}
          />
          <Space style={{ marginTop: 16 }}>
            <Button onClick={() => setStep(0)} style={{ borderRadius: 14 }}>返回修改</Button>
            <Button type="primary" size="large" onClick={handleImport} loading={loading}
              className="island-btn" icon={<ImportOutlined />}
              disabled={newCount === 0}>
              导入新增图片（{newCount} 张）
            </Button>
          </Space>
        </Card>
      )}

      {step === 2 && (
        <Card className="island-card">
          <Result
            status="success"
            title="导入完成"
            subTitle={`成功导入 ${importResults.filter((r) => r.status !== 'error' && r.status !== 'skipped').length} 张图片`}
            extra={
              <Space>
                <Button type="primary" onClick={() => { setStep(0); setFilePaths(''); setPreviewResults([]); setImportResults([]); }}
                  className="island-btn">
                  继续导入
                </Button>
                <Button onClick={handleImportDone} style={{ borderRadius: 14 }}>
                  完成
                </Button>
              </Space>
            }
          />
          {importResults.length > 0 && (
            <div style={{ marginTop: 16 }}>
              <Title level={5} style={{ color: '#5a4a3a' }}>导入详情</Title>
              <Table
                dataSource={importResults}
                columns={[
                  { title: '文件名', dataIndex: 'file_name', key: 'file_name' },
                  { title: '尺寸', key: 'size', render: (_: any, r: any) => r.width > 0 ? `${r.width}×${r.height}` : '-' },
                  { title: 'MD5', dataIndex: 'md5', key: 'md5', ellipsis: true },
                  { title: '状态', dataIndex: 'status', key: 'status',
                    render: (s: string) => {
                      const colors: Record<string, string> = { added: 'success', duplicate: 'warning', error: 'error', skipped: 'default' };
                      return <Tag color={colors[s] || 'default'}>{s}</Tag>;
                    },
                  },
                ]}
                rowKey="file_path"
                pagination={false}
                size="small"
              />
            </div>
          )}
        </Card>
      )}

      {/* 重复图片弹窗 */}
      <Modal
        title="已有重复图片检测"
        open={duplicatesModalOpen}
        onCancel={() => setDuplicatesModalOpen(false)}
        footer={null}
        width={700}
      >
        {dupData ? (
          <div>
            <Row gutter={16} style={{ marginBottom: 16 }}>
              <Col span={12}>
                <Card size="small" style={{ borderRadius: 12 }}>
                  <Statistic title="精确重复组" value={dupData.exact_count}
                    valueStyle={{ color: '#f5a623' }} />
                </Card>
              </Col>
              <Col span={12}>
                <Card size="small" style={{ borderRadius: 12 }}>
                  <Statistic title="相似重复对" value={dupData.similar_count}
                    valueStyle={{ color: '#19c8b9' }} />
                </Card>
              </Col>
            </Row>
            {dupData.exact?.length > 0 && (
              <div style={{ marginBottom: 16 }}>
                <Text strong>精确重复（MD5 一致）</Text>
                {dupData.exact.map((group: any, i: number) => (
                  <Card key={i} size="small" style={{ marginTop: 8, borderRadius: 12 }}>
                    <Text code style={{ fontSize: 11 }}>MD5: {group.md5}</Text>
                    {group.duplicates.map((d: any) => (
                      <div key={d.image_id} style={{ padding: '4px 0', fontSize: 12 }}>
                        {d.file_path}
                      </div>
                    ))}
                  </Card>
                ))}
              </div>
            )}
            {dupData.similar?.length > 0 && (
              <div>
                <Text strong>相似重复（感知哈希）</Text>
                {dupData.similar.slice(0, 10).map((pair: any, i: number) => (
                  <div key={i} style={{ marginTop: 8, padding: 8, background: '#faf8f5', borderRadius: 12, fontSize: 12 }}>
                    <Tag color="orange">距离: {pair.distance}</Tag>
                    <div style={{ marginTop: 4 }}>{pair.a.file_path}</div>
                    <div>{pair.b.file_path}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : <Spin />}
      </Modal>
    </Modal>
  );
};

export default ImageImportModal;
