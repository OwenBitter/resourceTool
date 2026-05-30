import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card, Button, Input, List, Tag, message, Steps, Result, Space, Alert, Typography,
} from 'antd';
import {
  ArrowLeftOutlined, FileAddOutlined, ImportOutlined, CheckCircleOutlined,
} from '@ant-design/icons';
import { importBooks, parseFilename } from '../../api';
import type { ImportResult, ParseResult } from '../../types';

const { TextArea } = Input;
const { Text } = Typography;

const BookImport: React.FC = () => {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [filePaths, setFilePaths] = useState('');
  const [previewResults, setPreviewResults] = useState<{ path: string; parse: ParseResult }[]>([]);
  const [importResults, setImportResults] = useState<ImportResult[]>([]);
  const [loading, setLoading] = useState(false);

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
        results.push({ path, parse: { title: '', author: '', volume: '', isbn: '', original: '', cleaned: '', confidence: 0 } });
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
    } catch {
      message.error('导入失败');
    }
    setLoading(false);
  };

  return (
    <div>
      <Button
        type="text"
        icon={<ArrowLeftOutlined />}
        onClick={() => navigate('/books')}
        style={{ marginBottom: 16, fontSize: 16 }}
      >
        返回图书列表
      </Button>

      <h1 className="page-title">导入图书</h1>

      <Steps
        current={step}
        style={{ marginBottom: 32 }}
        items={[
          { title: '输入文件路径', icon: <FileAddOutlined /> },
          { title: '预览解析结果', icon: <CheckCircleOutlined /> },
          { title: '完成导入', icon: <ImportOutlined /> },
        ]}
      />

      {step === 0 && (
        <Card className="island-card">
          <Alert
            message="提示"
            description="输入图书文件路径，每行一个。支持 txt/epub/pdf/mobi/azw3/doc/docx 格式。"
            type="info"
            showIcon
            style={{ borderRadius: 14, marginBottom: 16 }}
          />
          <TextArea
            rows={10}
            value={filePaths}
            onChange={(e) => setFilePaths(e.target.value)}
            placeholder={'C:\\Users\\...\\三体全集.txt\nC:\\Users\\...\\百年孤独.epub\n'}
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

      {step === 1 && (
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

      {step === 2 && (
        <Card className="island-card">
          <Result
            status="success"
            title="导入完成"
            subTitle={`成功导入 ${importResults.filter((r) => r.status !== 'error').length} 本图书`}
            extra={
              <Space>
                <Button type="primary" onClick={() => { setStep(0); setFilePaths(''); setPreviewResults([]); setImportResults([]); }}
                  className="island-btn">
                  继续导入
                </Button>
                <Button onClick={() => navigate('/books')} style={{ borderRadius: 14 }}>
                  查看图书列表
                </Button>
              </Space>
            }
          />
        </Card>
      )}
    </div>
  );
};

export default BookImport;
