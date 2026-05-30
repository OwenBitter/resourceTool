import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card, Descriptions, Tag, Button, Spin, Input, message, Space, Divider,
} from 'antd';
import { ArrowLeftOutlined, SaveOutlined, TagsOutlined } from '@ant-design/icons';
import { fetchBook, updateBook } from '../../api';
import type { Book } from '../../types';

const BookDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [book, setBook] = useState<Book | null>(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState<Partial<Book>>({});

  useEffect(() => {
    if (id) {
      fetchBook(id)
        .then(setBook)
        .finally(() => setLoading(false));
    }
  }, [id]);

  if (loading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />;
  if (!book) return <div>未找到该图书</div>;

  const handleSave = async () => {
    if (!id) return;
    await updateBook(id, editForm);
    message.success('已更新');
    setEditing(false);
    const updated = await fetchBook(id);
    setBook(updated);
  };

  const startEdit = () => {
    setEditForm({
      title: book.title,
      author: book.author,
      publisher: book.publisher,
      category: book.category,
      isbn: book.isbn,
      tags: book.tags,
    });
    setEditing(true);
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

      <Card
        className="island-card"
        title={<span style={{ fontSize: 20, fontWeight: 700 }}>{book.title || book.file_name}</span>}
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
          <Descriptions.Item label="书名">
            {editing ? (
              <Input value={editForm.title} onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
                style={{ borderRadius: 12 }} />
            ) : (book.title || '-')}
          </Descriptions.Item>
          <Descriptions.Item label="作者">
            {editing ? (
              <Input value={editForm.author} onChange={(e) => setEditForm({ ...editForm, author: e.target.value })}
                style={{ borderRadius: 12 }} />
            ) : (book.author || '-')}
          </Descriptions.Item>
          <Descriptions.Item label="ISBN">
            {editing ? (
              <Input value={editForm.isbn} onChange={(e) => setEditForm({ ...editForm, isbn: e.target.value })}
                style={{ borderRadius: 12 }} />
            ) : (book.isbn || '-')}
          </Descriptions.Item>
          <Descriptions.Item label="出版社">
            {editing ? (
              <Input value={editForm.publisher} onChange={(e) => setEditForm({ ...editForm, publisher: e.target.value })}
                style={{ borderRadius: 12 }} />
            ) : (book.publisher || '-')}
          </Descriptions.Item>
          <Descriptions.Item label="分类">
            {editing ? (
              <Input value={editForm.category} onChange={(e) => setEditForm({ ...editForm, category: e.target.value })}
                style={{ borderRadius: 12 }} />
            ) : (book.category || '-')}
          </Descriptions.Item>
          <Descriptions.Item label="格式">
            <Tag color="blue">{book.format || '未知'}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="文件名">{book.file_name}</Descriptions.Item>
          <Descriptions.Item label="文件路径">
            <code style={{ fontSize: 12, wordBreak: 'break-all' }}>{book.file_path}</code>
          </Descriptions.Item>
          <Descriptions.Item label="状态">
            <Tag>{book.status || 'new'}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="添加时间">{book.added_at ? book.added_at.slice(0, 10) : '-'}</Descriptions.Item>
        </Descriptions>

        <Divider />

        <div>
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
              {book.tags ? book.tags.split(',').map((t) => (
                <Tag key={t} style={{ borderRadius: 8, marginBottom: 4 }}>{t.trim()}</Tag>
              )) : <span style={{ color: '#ccc' }}>暂无标签</span>}
            </div>
          )}
        </div>
      </Card>
    </div>
  );
};

export default BookDetail;
