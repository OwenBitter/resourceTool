import React, { useState } from 'react';
import {
  Card, Button, Input, List, Tag, message, Steps, Result, Space, Alert, Typography, Statistic, Row, Col, Modal,
} from 'antd';
import {
  ArrowLeftOutlined, FileAddOutlined, ImportOutlined, CheckCircleOutlined,
  ScanOutlined, BookOutlined,
} from '@ant-design/icons';
import { importBooks, parseFilename } from '../../api';
import type { ImportResult, ParseResult } from '../../types';
import axios from 'axios';

const { TextArea } = Input;
const { Text } = Typography;

interface BookImportModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess?: () => void;
}

const BookImportModal: React.FC<BookImportModalProps> = ({ open, onClose, onSuccess }) => {
  const [step, setStep] = useState(0);
  const [mode, setMode] = useState<'manual' | 'scan'>('manual');
  const [filePaths, setFilePaths] = useState('');
  const [previewResults, setPreviewResults] = useState<{ path: string; parse: ParseResult }[]>([]);
  const [importResults, setImportResults] = useState<ImportResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [scanResult, setScanResult] = useState<any>(null);

  const handlePreview = async () => {
    const paths = filePaths.split('\n').map((p) => p.trim()).filter(Boolean);
    if (!paths.length) {
      message.warning('请输入文件路径');
      return;
    }
    setLoading(true);
    const results = [];
    for (const path of paths.slice(0, 20)) {
      try {
        const parse = await parseFilename(path);
        results.push({ path, parse });
      } catch {
        results.push({ path, parse: { title: '', author: '', volume: '', isbn: '', original: '', cleaned: '', clean_title: '', confidence: 0 } });
      }
    }
    setPreviewResults(results);
    setLoading(false);
    setStep(1);
  };

  const handleImport = async () => {
    const paths = previewResults.map((r) => r.path);
    setLoading(true);
    try {
      const results = await importBooks(paths);
      setImportResults(results);
      setStep(2);
      const imported = results.filter((r) => r.status !== 'error').length;
      message.success(`成功导入 ${imported} 本图书`);
      onSuccess?.();
    } catch {
      message.error('导入失败');
    }
    setLoading(false);
  };

  const handleScanAndImport = async () => {
    setLoading(true);
    setScanResult(null);
    try {
      const res = await axios.post('/api/books/scan-and-import');
      const data = res.data;
      setScanResult(data);
      message.success(`扫描完成: 导入 ${data.imported} 本, 更新 ${data.updated} 本`);
      onSuccess?.();
      setStep(2);
    } catch (e: any) {
      message.error('扫描导入失败: ' + (e?.response?.data?.error || e.message));
    }
    setLoading(false);
  };

  const resetAll = () => {
    setStep(0);
    setMode('manual');
    setFilePaths('');
    setPreviewResults([]);
    setImportResults([]);
    setScanResult(null);
  };

  return (
    <Modal
      width={800}
      footer={null}
      open={open}
      onCancel={onClose}
      destroyOnClose
      title="导入图书"
    >
      {/* 模式选择 */}
      {step === 0 && (
        <div style={{ marginBottom: 24 }}>
          <Row gutter={[16, 16]}>
            <Col xs={24} sm={12}>
              <Card
                className="island-card"
                hoverable
                style={{ cursor: 'pointer', border: mode === 'scan' ? '2px solid #19c8b9' : undefined }}
                onClick={() => setMode('scan')}
              >
                <Statistic
                  title="扫描目录导入"
                  value="一键导入"
                  prefix={<ScanOutlined style={{ color: '#19c8b9' }} />}
                  valueStyle={{ color: '#5a4a3a', fontWeight: 700, fontSize: 20 }}
                />
                <div style={{ marginTop: 12, color: '#8a7a6a', fontSize: 13 }}>
                  自动扫描配置目录（E:\小说、E:\BaiduNetdiskDownload），
                  智能解析文件名和目录分类，批量入库
                </div>
                <Button
                  type="primary"
                  size="large"
                  block
                  style={{ marginTop: 16, borderRadius: 14 }}
                  icon={<ScanOutlined />}
                  loading={loading}
                  onClick={(e) => { e.stopPropagation(); handleScanAndImport(); }}
                >
                  {loading ? '扫描中...' : '开始扫描导入'}
                </Button>
              </Card>
            </Col>
            <Col xs={24} sm={12}>
              <Card
                className="island-card"
                hoverable
                style={{ cursor: 'pointer', border: mode === 'manual' ? '2px solid #19c8b9' : undefined }}
                onClick={() => { setMode('manual'); setStep(0); }}
              >
                <Statistic
                  title="手动导入"
                  value="逐条导入"
                  prefix={<FileAddOutlined style={{ color: '#f5a623' }} />}
                  valueStyle={{ color: '#5a4a3a', fontWeight: 700, fontSize: 20 }}
                />
                <div style={{ marginTop: 12, color: '#8a7a6a', fontSize: 13 }}>
                  手动输入或粘贴文件路径列表，预览解析结果后逐条确认导入
                </div>
                <Button
                  size="large"
                  block
                  style={{ marginTop: 16, borderRadius: 14 }}
                  icon={<FileAddOutlined />}
                  onClick={(e) => { e.stopPropagation(); setMode('manual'); }}
                >
                  手动导入
                </Button>
              </Card>
            </Col>
          </Row>

          {mode === 'manual' && (
            <Card className="island-card" style={{ marginTop: 16 }}>
              <Alert
                message="提示"
                description="输入图书文件路径，每行一个。支持 txt/epub/pdf/mobi/azw3/doc/docx 格式。"
                type="info"
                showIcon
                style={{ borderRadius: 14, marginBottom: 16 }}
              />
              <TextArea
                rows={8}
                value={filePaths}
                onChange={(e) => setFilePaths(e.target.value)}
                placeholder={'/mnt/e/小说/仙侠-玄幻仙侠H/七情愚僧录.txt\n/mnt/e/小说/动漫-动漫同人H/我的狐仙女友.txt'}
                style={{ borderRadius: 14, fontFamily: 'monospace', fontSize: 13 }}
              />
              <Space style={{ marginTop: 16 }}>
                <Button type="primary" size="large" onClick={handlePreview} loading={loading}
                  className="island-btn" icon={<CheckCircleOutlined />}>
                  预览解析
                </Button>
              </Space>
            </Card>
          )}
        </div>
      )}

      {/* 手动导入：预览步骤 */}
      {step === 1 && !scanResult && (
        <Card className="island-card"
          title={<span style={{ fontWeight: 600 }}>解析预览（共 {previewResults.length} 个文件）</span>}>
          <List
            dataSource={previewResults}
            renderItem={(item) => (
              <List.Item>
                <div style={{ width: '100%' }}>
                  <div style={{ fontWeight: 600, fontSize: 13, color: '#8a7a6a', marginBottom: 4 }}>
                    {item.path}
                  </div>
                  <Space wrap>
                    <Tag color={item.parse.confidence > 0.7 ? 'success' : 'default'}>
                      置信度 {Math.round(item.parse.confidence * 100)}%
                    </Tag>
                    {item.parse.title && <Tag color="blue">书名: {item.parse.title}</Tag>}
                    {item.parse.author && <Tag color="green">作者: {item.parse.author}</Tag>}
                    {item.parse.volume && <Tag>卷: {item.parse.volume}</Tag>}
                    {(item.parse as any).category && <Tag color="geekblue">分类: {(item.parse as any).category}</Tag>}
                  </Space>
                </div>
              </List.Item>
            )}
          />
          <Space style={{ marginTop: 16 }}>
            <Button onClick={() => setStep(0)} style={{ borderRadius: 14 }}>返回修改</Button>
            <Button type="primary" size="large" onClick={handleImport} loading={loading}
              className="island-btn" icon={<ImportOutlined />}>
              确认导入
            </Button>
          </Space>
        </Card>
      )}

      {/* 完成步骤 */}
      {step === 2 && (
        <Card className="island-card">
          {scanResult ? (
            <>
              <Result
                status="success"
                title="扫描导入完成"
                subTitle={`发现 ${scanResult.total_found} 个文件，新增 ${scanResult.imported} 本，更新 ${scanResult.updated} 本`}
              />
              {scanResult.by_category && Object.keys(scanResult.by_category).length > 0 && (
                <Card className="island-card" title="分类分布" size="small" style={{ marginTop: 16 }}>
                  <Row gutter={[8, 8]}>
                    {Object.entries(scanResult.by_category).sort((a: any, b: any) => b[1] - a[1]).slice(0, 30).map(([cat, count]: [string, any]) => (
                      <Col key={cat}>
                        <Tag color="geekblue" style={{ fontSize: 13, padding: '2px 8px' }}>{cat}: {count}</Tag>
                      </Col>
                    ))}
                  </Row>
                </Card>
              )}
              {scanResult.errors > 0 && (
                <Alert type="warning" showIcon message={`${scanResult.errors} 个文件导入失败`}
                  description={scanResult.error_details?.slice(0, 5).map((e: any) => `${e.file}: ${e.error}`).join('\n')}
                  style={{ marginTop: 16, borderRadius: 12 }} />
              )}
            </>
          ) : (
            <Result
              status="success"
              title="导入完成"
              subTitle={`成功导入 ${importResults.filter((r) => r.status !== 'error').length} 本图书`}
            />
          )}
          <Space style={{ marginTop: 16, display: 'flex', justifyContent: 'center' }}>
            <Button type="primary" onClick={resetAll} className="island-btn">
              继续导入
            </Button>
            <Button onClick={onClose} style={{ borderRadius: 14 }}>
              查看图书列表
            </Button>
          </Space>
        </Card>
      )}
    </Modal>
  );
};

export default BookImportModal;
