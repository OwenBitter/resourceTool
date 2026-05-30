import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Table, Input, Tag, Button, Space, Select, Card, Row, Col, Modal, message, Tooltip,
} from 'antd';
import {
  SearchOutlined, DeleteOutlined, EyeOutlined, TagsOutlined, PlusOutlined,
} from '@ant-design/icons';
import { useBookStore } from '../../store/bookStore';
import BatchActionsBar from '../../components/BatchActionsBar';

const { confirm } = Modal;

const STATUS_COLORS: Record<string, string> = {
  new: 'processing',
  organized: 'success',
};

const FORMAT_COLORS: Record<string, string> = {
  txt: 'default',
  epub: 'blue',
  pdf: 'red',
  mobi: 'orange',
  azw3: 'purple',
  doc: 'cyan',
  docx: 'cyan',
};

const BookList: React.FC = () => {
  const navigate = useNavigate();
  const {
    books, total, page, per_page, loading, search,
    loadBooks, setSearch, removeBook, selectedIds,
    toggleSelect, selectAll, clearSelection,
  } = useBookStore();

  useEffect(() => {
    loadBooks();
  }, []);

  const handleDelete = (id: string) => {
    confirm({
      title: '确认删除',
      content: '确定要删除此图书记录吗？不会删除源文件。',
      onOk: () => removeBook(id),
      okButtonProps: { danger: true },
    });
  };

  const columns = [
    {
      title: '书名',
      dataIndex: 'title',
      key: 'title',
      width: 240,
      render: (title: string, record: any) => (
        <a onClick={() => navigate(`/books/${record.book_id}`)} style={{ fontWeight: 600 }}>
          {title || record.file_name}
        </a>
      ),
    },
    {
      title: '作者',
      dataIndex: 'author',
      key: 'author',
      width: 140,
    },
    {
      title: '格式',
      dataIndex: 'format',
      key: 'format',
      width: 80,
      render: (fmt: string) => (
        <Tag color={FORMAT_COLORS[fmt] || 'default'}>{fmt || '未知'}</Tag>
      ),
    },
    {
      title: '标签',
      dataIndex: 'tags',
      key: 'tags',
      ellipsis: true,
      render: (tags: string) => (
        tags ? tags.split(',').map((t) => (
          <Tag key={t} style={{ borderRadius: 8, marginBottom: 2 }}>{t.trim()}</Tag>
        )) : <span style={{ color: '#ccc' }}>-</span>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 90,
      render: (s: string) => (
        <Tag color={STATUS_COLORS[s] || 'default'}>{s || 'new'}</Tag>
      ),
    },
    {
      title: '添加时间',
      dataIndex: 'added_at',
      key: 'added_at',
      width: 160,
      render: (d: string) => d ? d.slice(0, 10) : '-',
    },
    {
      title: '操作',
      key: 'actions',
      width: 120,
      render: (_: any, record: any) => (
        <Space>
          <Tooltip title="查看详情">
            <Button type="text" icon={<EyeOutlined />}
              onClick={() => navigate(`/books/${record.book_id}`)} />
          </Tooltip>
          <Tooltip title="删除">
            <Button type="text" danger icon={<DeleteOutlined />}
              onClick={() => handleDelete(record.book_id)} />
          </Tooltip>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <h1 className="page-title" style={{ marginBottom: 0 }}>图书管理</h1>
        <Space>
          <Button type="primary" className="island-btn" icon={<PlusOutlined />}
            onClick={() => navigate('/books/import')}>
            导入图书
          </Button>
        </Space>
      </div>

      <Card className="island-card" style={{ marginBottom: 16 }}>
        <Row gutter={16} align="middle">
          <Col xs={24} sm={12} md={8}>
            <Input
              placeholder="搜索书名、作者..."
              prefix={<SearchOutlined />}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onPressEnter={() => loadBooks()}
              allowClear
              style={{ borderRadius: 14 }}
            />
          </Col>
          <Col>
            <Button type="primary" onClick={() => loadBooks()} style={{ borderRadius: 14 }}>
              搜索
            </Button>
          </Col>
        </Row>
      </Card>

      <Card className="island-card" bodyStyle={{ padding: 0 }}>
        <Table
          dataSource={books}
          columns={columns}
          rowKey="book_id"
          loading={loading}
          pagination={{
            current: page,
            total,
            pageSize: per_page,
            onChange: (p) => loadBooks({ page: p }),
            showTotal: (t) => `共 ${t} 本图书`,
            showSizeChanger: false,
          }}
          rowSelection={{
            selectedRowKeys: selectedIds,
            onSelect: (record) => toggleSelect(record.book_id),
            onSelectAll: (_, selectedRows) => selectAll(selectedRows.map((r) => r.book_id)),
          }}
          style={{ borderRadius: 16 }}
        />
      </Card>

      <BatchActionsBar
        resource="books"
        selectedIds={selectedIds}
        onClear={clearSelection}
        onComplete={() => { clearSelection(); loadBooks(); }}
      />
    </div>
  );
};

export default BookList;
