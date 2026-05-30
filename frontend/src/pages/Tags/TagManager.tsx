import React, { useEffect, useState } from 'react';
import {
  Card, Row, Col, Tag, Typography, Input, Button, Space, message, Spin, Empty,
  Tooltip, Statistic, Modal, Popconfirm,
} from 'antd';
import {
  PlusOutlined, DeleteOutlined, EditOutlined, TagsOutlined, BookOutlined,
  PictureOutlined, PlaySquareOutlined, ReloadOutlined,
} from '@ant-design/icons';
import { fetchTagsUsage, addPredefinedTag, removePredefinedTag, renamePredefinedTag, deletePredefinedTagRecords } from '../../api';
import type { TagUsageItem } from '../../api';

const { Text, Title } = Typography;

const RESOURCE_LABELS: Record<string, { label: string; color: string; icon: React.ReactNode }> = {
  books: { label: '图书', color: '#19c8b9', icon: <BookOutlined /> },
  images: { label: '图片', color: '#f5a623', icon: <PictureOutlined /> },
  movies: { label: '电影', color: '#7bc67e', icon: <PlaySquareOutlined /> },
};

const TagManager: React.FC = () => {
  const [predefined, setPredefined] = useState<TagUsageItem[]>([]);
  const [custom, setCustom] = useState<TagUsageItem[]>([]);
  const [byResource, setByResource] = useState<Record<string, number>>({});
  const [totalTags, setTotalTags] = useState(0);
  const [loading, setLoading] = useState(true);
  const [newTag, setNewTag] = useState('');
  const [adding, setAdding] = useState(false);

  // 重命名
  const [renameVisible, setRenameVisible] = useState(false);
  const [renameOldName, setRenameOldName] = useState('');
  const [renameNewName, setRenameNewName] = useState('');
  const [renaming, setRenaming] = useState(false);

  // 删除（带记录清理）
  const [deleteVisible, setDeleteVisible] = useState(false);
  const [deleteTagName, setDeleteTagName] = useState('');
  const [deleteCleanRecords, setDeleteCleanRecords] = useState(true);
  const [deleting, setDeleting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await fetchTagsUsage();
      setPredefined(res.predefined);
      setCustom(res.custom);
      setByResource(res.by_resource);
      setTotalTags(res.total_tags);
    } catch {
      message.error('加载标签数据失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleAddTag = async () => {
    const tag = newTag.trim();
    if (!tag) {
      message.warning('请输入标签名称');
      return;
    }
    setAdding(true);
    try {
      await addPredefinedTag(tag);
      message.success(`已添加标签「${tag}」`);
      setNewTag('');
      loadData();
    } catch (e: any) {
      if (e?.response?.status === 409) {
        message.warning('标签已存在');
      } else {
        message.error('添加失败');
      }
    } finally {
      setAdding(false);
    }
  };

  const handleRemoveTag = async (tag: string) => {
    try {
      await removePredefinedTag(tag);
      message.success(`已移除标签「${tag}」`);
      loadData();
    } catch {
      message.error('移除失败');
    }
  };

  const handleRenameStart = (tag: string) => {
    setRenameOldName(tag);
    setRenameNewName(tag);
    setRenameVisible(true);
  };

  const handleRenameConfirm = async () => {
    const newName = renameNewName.trim();
    if (!newName) {
      message.warning('请输入新标签名称');
      return;
    }
    if (newName === renameOldName) {
      setRenameVisible(false);
      return;
    }
    setRenaming(true);
    try {
      const res = await renamePredefinedTag(renameOldName, newName);
      message.success(`已重命名「${renameOldName}」→「${newName}」(更新 ${res.updated_records} 条记录)`);
      setRenameVisible(false);
      loadData();
    } catch (e: any) {
      if (e?.response?.status === 409) {
        message.warning('新标签名已存在');
      } else {
        message.error('重命名失败');
      }
    } finally {
      setRenaming(false);
    }
  };

  const handleDeleteWithClean = async () => {
    setDeleting(true);
    try {
      const res = await deletePredefinedTagRecords(deleteTagName, deleteCleanRecords);
      message.success(`已删除标签「${deleteTagName}」(清理 ${res.cleaned_records} 条记录)`);
      setDeleteVisible(false);
      loadData();
    } catch {
      message.error('删除标签失败');
    } finally {
      setDeleting(false);
    }
  };

  const maxCount = Math.max(
    ...predefined.map((t) => t.count),
    ...custom.map((t) => t.count),
    1,
  );

  const renderTagBar = (item: TagUsageItem) => {
    const pct = Math.max((item.count / maxCount) * 100, 4);
    return (
      <div style={{ marginBottom: 8, display: 'flex', alignItems: 'center', gap: 8 }}>
        <Tag style={{ borderRadius: 8, minWidth: 70, textAlign: 'center', flexShrink: 0 }}>
          {item.name}
        </Tag>
        <div style={{
          flex: 1,
          height: 20,
          background: '#f0ece6',
          borderRadius: 10,
          overflow: 'hidden',
          position: 'relative',
        }}>
          <div style={{
            width: `${pct}%`,
            height: '100%',
            background: 'linear-gradient(90deg, #19c8b9, #7bc67e)',
            borderRadius: 10,
            transition: 'width 0.3s',
          }} />
        </div>
        <Tooltip
          title={
            <div>
              {Object.entries(item.per_resource).map(([rt, cnt]) => (
                <div key={rt}>{RESOURCE_LABELS[rt]?.label || rt}: {cnt}</div>
              ))}
            </div>
          }
        >
          <Text style={{ fontSize: 13, color: '#8a7a6a', minWidth: 30, textAlign: 'right', cursor: 'pointer' }}>
            {item.count}
          </Text>
        </Tooltip>
      </div>
    );
  };

  if (loading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />;

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <h1 className="page-title" style={{ marginBottom: 0 }}>标签管理</h1>
        <Button icon={<ReloadOutlined />} onClick={loadData} style={{ borderRadius: 14 }}>
          刷新
        </Button>
      </div>

      {/* 统计卡片 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={6}>
          <Card className="island-card" hoverable>
            <Statistic
              title="标签总数"
              value={totalTags}
              prefix={<TagsOutlined style={{ color: '#19c8b9' }} />}
              valueStyle={{ color: '#5a4a3a', fontWeight: 700 }}
            />
          </Card>
        </Col>
        {Object.entries(byResource).map(([rt, count]) => (
          <Col key={rt} xs={24} sm={6}>
            <Card className="island-card" hoverable>
              <Statistic
                title={`${RESOURCE_LABELS[rt]?.label || rt}标签`}
                value={count}
                prefix={RESOURCE_LABELS[rt]?.icon}
                valueStyle={{ color: '#5a4a3a', fontWeight: 700 }}
              />
            </Card>
          </Col>
        ))}
      </Row>

      {/* 预定义标签管理 */}
      <Card
        className="island-card"
        style={{ marginBottom: 24 }}
        title={<span style={{ fontWeight: 700 }}>预定义标签</span>}
        extra={
          <Space>
            <Input
              placeholder="输入新标签名称"
              value={newTag}
              onChange={(e) => setNewTag(e.target.value)}
              onPressEnter={handleAddTag}
              style={{ width: 180, borderRadius: 12 }}
              maxLength={20}
            />
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={handleAddTag}
              loading={adding}
              style={{ borderRadius: 14 }}
            >
              添加
            </Button>
          </Space>
        }
      >
        {predefined.length === 0 ? (
          <Empty description="暂无预定义标签" image={Empty.PRESENTED_IMAGE_SIMPLE} />
        ) : (
          predefined.map((item) => (
            <div key={item.name} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
              <div style={{ flex: 1 }}>{renderTagBar(item)}</div>
              <Tooltip title="重命名">
                <Button
                  type="text"
                  size="small"
                  icon={<EditOutlined />}
                  onClick={() => handleRenameStart(item.name)}
                  style={{ color: '#8a7a6a' }}
                />
              </Tooltip>
              <Tooltip title="删除标签（可同时清理记录）">
                <Button
                  type="text"
                  size="small"
                  danger
                  icon={<DeleteOutlined />}
                  onClick={() => {
                    setDeleteTagName(item.name);
                    setDeleteCleanRecords(true);
                    setDeleteVisible(true);
                  }}
                />
              </Tooltip>
            </div>
          ))
        )}
      </Card>

      {/* 自定义标签 */}
      {custom.length > 0 && (
        <Card
          className="island-card"
          title={<span style={{ fontWeight: 700 }}>自定义标签</span>}
        >
          {custom.map((item) => (
            <div key={item.name}>{renderTagBar(item)}</div>
          ))}
        </Card>
      )}

      {/* 重命名标签弹窗 */}
      <Modal
        title={`重命名标签「${renameOldName}」`}
        open={renameVisible}
        onOk={handleRenameConfirm}
        onCancel={() => setRenameVisible(false)}
        confirmLoading={renaming}
        okText="重命名"
        cancelText="取消"
      >
        <div style={{ margin: '16px 0' }}>
          <div style={{ marginBottom: 8, color: '#8a7a6a', fontSize: 13 }}>
            新标签名（将更新所有资源类型的记录）
          </div>
          <Input
            value={renameNewName}
            onChange={(e) => setRenameNewName(e.target.value)}
            onPressEnter={handleRenameConfirm}
            placeholder="输入新标签名称"
            style={{ borderRadius: 12 }}
            maxLength={20}
            autoFocus
          />
        </div>
      </Modal>

      {/* 删除标签弹窗（带记录清理选项） */}
      <Modal
        title={`删除标签「${deleteTagName}」`}
        open={deleteVisible}
        onOk={handleDeleteWithClean}
        onCancel={() => setDeleteVisible(false)}
        confirmLoading={deleting}
        okText="删除"
        cancelText="取消"
        okButtonProps={{ danger: true }}
      >
        <div style={{ margin: '16px 0' }}>
          <p style={{ color: '#8a7a6a', fontSize: 13 }}>
            将从预定义列表中移除「{deleteTagName}」
          </p>
          <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer', marginTop: 12 }}>
            <input
              type="checkbox"
              checked={deleteCleanRecords}
              onChange={(e) => setDeleteCleanRecords(e.target.checked)}
              style={{ width: 16, height: 16, cursor: 'pointer' }}
            />
            <span style={{ fontSize: 13, color: '#5a4a3a' }}>
              同时从所有资源记录中清理此标签
            </span>
          </label>
        </div>
      </Modal>
    </div>
  );
};

export default TagManager;
