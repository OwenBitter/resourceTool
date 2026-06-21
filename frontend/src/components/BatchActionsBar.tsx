import React, { useState } from 'react';
import {
  Button, Space, Modal, Select, message, Typography, Input,
} from 'antd';
import {
  TagsOutlined, DeleteOutlined, SwapOutlined, CloseOutlined,
  FolderOpenOutlined, CopyOutlined,
} from '@ant-design/icons';
import { batchTag, batchDelete, batchStatus, batchMove, batchCopy } from '../api';
import TagSelector from './TagSelector';

const { Text } = Typography;

interface BatchActionsBarProps {
  resource: 'books' | 'images' | 'movies';
  selectedIds: string[];
  onClear: () => void;
  onComplete: () => void;
  availableTags?: Array<{ name: string; count: number }>;
}

const STATUS_OPTIONS = ['new', 'organized', 'classified', 'archived'];

const BatchActionsBar: React.FC<BatchActionsBarProps> = ({
  resource,
  selectedIds,
  onClear,
  onComplete,
  availableTags,
}) => {
  const [tagModalOpen, setTagModalOpen] = useState(false);
  const [tagInput, setTagInput] = useState('');
  const [tagMode, setTagMode] = useState<'add' | 'remove'>('add');
  const [statusModalOpen, setStatusModalOpen] = useState(false);
  const [selectedStatus, setSelectedStatus] = useState('');
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [moveModalOpen, setMoveModalOpen] = useState(false);
  const [copyModalOpen, setCopyModalOpen] = useState(false);
  const [targetDir, setTargetDir] = useState('');

  if (selectedIds.length === 0) return null;

  const handleBatchTag = async () => {
    const tags = tagInput.split(',').map((t) => t.trim()).filter(Boolean);
    if (tags.length === 0) {
      message.warning('请输入标签');
      return;
    }
    setLoading(true);
    try {
      const params: any = { resource, ids: selectedIds };
      if (tagMode === 'add') params.add_tags = tags;
      else params.remove_tags = tags;
      const res = await batchTag(params);
      message.success(`已${tagMode === 'add' ? '添加' : '移除'}标签，影响 ${res.updated} 条记录`);
      setTagModalOpen(false);
      setTagInput('');
      onComplete();
    } catch {
      message.error('批量标签操作失败');
    } finally {
      setLoading(false);
    }
  };

  const handleBatchStatus = async () => {
    if (!selectedStatus) {
      message.warning('请选择状态');
      return;
    }
    setLoading(true);
    try {
      const res = await batchStatus(resource, selectedIds, selectedStatus);
      message.success(`已更新状态，影响 ${res.updated} 条记录`);
      setStatusModalOpen(false);
      setSelectedStatus('');
      onComplete();
    } catch {
      message.error('批量状态更新失败');
    } finally {
      setLoading(false);
    }
  };

  const handleBatchDelete = async () => {
    setLoading(true);
    try {
      const res = await batchDelete(resource, selectedIds);
      message.success(`已删除 ${res.deleted} 条记录`);
      setDeleteModalOpen(false);
      onClear();
      onComplete();
    } catch {
      message.error('批量删除失败');
    } finally {
      setLoading(false);
    }
  };

  const handleBatchMove = async () => {
    if (!targetDir.trim()) {
      message.warning('请输入目标目录');
      return;
    }
    setLoading(true);
    try {
      const res = await batchMove(resource, selectedIds, targetDir.trim());
      message.success(`已移动 ${res.moved} 个文件${res.errors?.length ? `，${res.errors.length} 个错误` : ''}`);
      setMoveModalOpen(false);
      setTargetDir('');
      onComplete();
    } catch {
      message.error('批量移动失败');
    } finally {
      setLoading(false);
    }
  };

  const handleBatchCopy = async () => {
    if (!targetDir.trim()) {
      message.warning('请输入目标目录');
      return;
    }
    setLoading(true);
    try {
      const res = await batchCopy(resource, selectedIds, targetDir.trim());
      message.success(`已复制 ${res.copied} 个文件${res.errors?.length ? `，${res.errors.length} 个错误` : ''}`);
      setCopyModalOpen(false);
      setTargetDir('');
      onComplete();
    } catch {
      message.error('批量复制失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {/* 浮动操作栏 */}
      <div
        style={{
          position: 'fixed',
          bottom: 0,
          left: 220,
          right: 0,
          background: '#fff',
          borderTop: '2px solid #19c8b9',
          padding: '12px 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          zIndex: 100,
          boxShadow: '0 -4px 16px rgba(90, 74, 58, 0.12)',
          borderRadius: '16px 16px 0 0',
        }}
      >
        <div>
          <Text strong style={{ color: '#19c8b9', fontSize: 15 }}>
            已选择 {selectedIds.length} 项
          </Text>
          <Button
            type="text"
            size="small"
            icon={<CloseOutlined />}
            onClick={onClear}
            style={{ marginLeft: 8, color: '#8a7a6a' }}
          />
        </div>
        <Space size={12}>
          <Button
            icon={<TagsOutlined />}
            onClick={() => setTagModalOpen(true)}
            style={{ borderRadius: 14 }}
          >
            批量标签
          </Button>
          <Button
            icon={<SwapOutlined />}
            onClick={() => setStatusModalOpen(true)}
            style={{ borderRadius: 14 }}
          >
            批量状态
          </Button>
          <Button
            icon={<FolderOpenOutlined />}
            onClick={() => { setMoveModalOpen(true); setTargetDir(''); }}
            style={{ borderRadius: 14 }}
          >
            批量移动
          </Button>
          <Button
            icon={<CopyOutlined />}
            onClick={() => { setCopyModalOpen(true); setTargetDir(''); }}
            style={{ borderRadius: 14 }}
          >
            批量复制
          </Button>
          <Button
            danger
            icon={<DeleteOutlined />}
            onClick={() => setDeleteModalOpen(true)}
            style={{ borderRadius: 14 }}
          >
            批量删除
          </Button>
        </Space>
      </div>

      {/* 标签弹窗 */}
      <Modal
        title={tagMode === 'add' ? '批量添加标签' : '批量移除标签'}
        open={tagModalOpen}
        onOk={handleBatchTag}
        onCancel={() => { setTagModalOpen(false); setTagInput(''); }}
        okText="确认"
        cancelText="取消"
        confirmLoading={loading}
      >
        <div style={{ marginBottom: 12 }}>
          <Space>
            <Button
              type={tagMode === 'add' ? 'primary' : 'default'}
              size="small"
              onClick={() => setTagMode('add')}
              style={{ borderRadius: 10 }}
            >
              添加
            </Button>
            <Button
              type={tagMode === 'remove' ? 'primary' : 'default'}
              size="small"
              onClick={() => setTagMode('remove')}
              style={{ borderRadius: 10 }}
            >
              移除
            </Button>
          </Space>
        </div>
        <TagSelector
          value={tagInput}
          onChange={setTagInput}
          availableTags={availableTags || []}
          placeholder={tagMode === 'add' ? '输入标签后按 Enter 添加' : '输入标签后按 Enter 移除'}
        />
        <div style={{ marginTop: 8, color: '#8a7a6a', fontSize: 12 }}>
          将对 {selectedIds.length} 条记录{tagMode === 'add' ? '添加' : '移除'}上述标签
        </div>
      </Modal>

      {/* 状态弹窗 */}
      <Modal
        title="批量更新状态"
        open={statusModalOpen}
        onOk={handleBatchStatus}
        onCancel={() => { setStatusModalOpen(false); setSelectedStatus(''); }}
        okText="确认"
        cancelText="取消"
        confirmLoading={loading}
      >
        <Select
          style={{ width: '100%', borderRadius: 12 }}
          placeholder="选择目标状态"
          value={selectedStatus || undefined}
          onChange={(v) => setSelectedStatus(v)}
          options={STATUS_OPTIONS.map((s) => ({
            value: s,
            label: s === 'new' ? '待整理' :
                   s === 'organized' ? '已整理' :
                   s === 'classified' ? '已分类' : '已归档',
          }))}
        />
        <div style={{ marginTop: 8, color: '#8a7a6a', fontSize: 12 }}>
          将对 {selectedIds.length} 条记录更新状态
        </div>
      </Modal>

      {/* 删除确认弹窗 */}
      <Modal
        title="确认批量删除"
        open={deleteModalOpen}
        onOk={handleBatchDelete}
        onCancel={() => setDeleteModalOpen(false)}
        okText="确认删除"
        cancelText="取消"
        okButtonProps={{ danger: true }}
        confirmLoading={loading}
      >
        <p style={{ color: '#5a4a3a' }}>
          确定要删除选中的 <strong>{selectedIds.length}</strong> 条记录吗？
        </p>
        <p style={{ color: '#ff4d4f', fontSize: 13 }}>源文件也将一同删除！此操作不可撤销！</p>
      </Modal>

      {/* 批量移动弹窗 */}
      <Modal
        title="批量移动文件"
        open={moveModalOpen}
        onOk={handleBatchMove}
        onCancel={() => { setMoveModalOpen(false); setTargetDir(''); }}
        okText="确认移动"
        cancelText="取消"
        confirmLoading={loading}
      >
        <div style={{ marginBottom: 8, color: '#5a4a3a' }}>
          将选中 <strong>{selectedIds.length}</strong> 个文件移动到：
        </div>
        <Input
          placeholder="目标目录路径，如 E:\Movies\Classified"
          value={targetDir}
          onChange={(e) => setTargetDir(e.target.value)}
          style={{ borderRadius: 12 }}
        />
        <div style={{ marginTop: 8, color: '#8a7a6a', fontSize: 12 }}>
          移动后 Excel 中的文件路径将自动更新
        </div>
      </Modal>

      {/* 批量复制弹窗 */}
      <Modal
        title="批量复制文件"
        open={copyModalOpen}
        onOk={handleBatchCopy}
        onCancel={() => { setCopyModalOpen(false); setTargetDir(''); }}
        okText="确认复制"
        cancelText="取消"
        confirmLoading={loading}
      >
        <div style={{ marginBottom: 8, color: '#5a4a3a' }}>
          将选中 <strong>{selectedIds.length}</strong> 个文件复制到：
        </div>
        <Input
          placeholder="目标目录路径，如 E:\Backup\Movies"
          value={targetDir}
          onChange={(e) => setTargetDir(e.target.value)}
          style={{ borderRadius: 12 }}
        />
        <div style={{ marginTop: 8, color: '#8a7a6a', fontSize: 12 }}>
          复制操作不修改 Excel 中的路径
        </div>
      </Modal>
    </>
  );
};

export default BatchActionsBar;
