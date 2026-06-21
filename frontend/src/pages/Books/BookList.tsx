import React, { useEffect, useState, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Table, Collapse, Input, Tag, Button, Space, Select, Card, Row, Col, Modal, message, Tooltip,
} from 'antd';
import {
  SearchOutlined, DeleteOutlined, EyeOutlined, PlusOutlined, EditOutlined,
  FolderOpenOutlined, ClusterOutlined,
} from '@ant-design/icons';
import { useBookStore } from '../../store/bookStore';
import { validateBookPaths, findAndCollectBooks, renameBookFile, parseFilename, renameNewBooks, scanAndImportBooks, browseDirectory } from '../../api';
import type { FindCollectItem } from '../../api';
import BatchActionsBar from '../../components/BatchActionsBar';
import BookImportModal from './BookImport';
import type { Book } from '../../types';

const { confirm } = Modal;
const { Panel } = Collapse;

const STATUS_COLORS: Record<string, string> = {
  new: 'processing',
  organized: 'success',
  新增: 'volcano',
};

const FORMAT_COLORS: Record<string, string> = {
  txt: 'default', epub: 'blue', pdf: 'red',
  mobi: 'orange', azw3: 'purple', doc: 'cyan', docx: 'cyan',
};

const PER_CATEGORY_PAGE_SIZE = 20;

const BookList: React.FC = () => {
  const navigate = useNavigate();
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [pathValidating, setPathValidating] = useState(false);
  const [activeCategories, setActiveCategories] = useState<string[]>([]);
  const [catPages, setCatPages] = useState<Record<string, number>>({});

  // 归集新书弹窗
  const [collectModalOpen, setCollectModalOpen] = useState(false);
  const [collectLoading, setCollectLoading] = useState(false);
  const [collectItems, setCollectItems] = useState<FindCollectItem[]>([]);
  const [collectConfirming, setCollectConfirming] = useState(false);
  const [renameApplied, setRenameApplied] = useState(false);
  const [renameNewLoading, setRenameNewLoading] = useState(false);
  const [overwritePaths, setOverwritePaths] = useState<Set<string>>(new Set());
  // 目标目录选择
  const [targetDir, setTargetDir] = useState<string>('');
  const [dirBrowserOpen, setDirBrowserOpen] = useState(false);
  const [dirBrowserPath, setDirBrowserPath] = useState('');
  const [dirBrowserItems, setDirBrowserItems] = useState<any[]>([]);
  const [dirBrowserLoading, setDirBrowserLoading] = useState(false);
  // 归集后自动扫描
  const [scanningAfterCollect, setScanningAfterCollect] = useState(false);
  const {
    books, total, loading, search, category,
    loadBooks, setSearch, setCategory, removeBook, selectedIds,
    toggleSelect, selectAll, clearSelection,
  } = useBookStore();

  // 全量加载（首次）
  useEffect(() => {
    loadBooks({ per_page: 2000, sort_by: 'category' });
  }, []);

  const handleDelete = (id: string) => {
    confirm({
      title: '确认删除',
      content: '确定要删除此图书吗？源文件也将一同删除。',
      onOk: () => removeBook(id),
      okButtonProps: { danger: true },
    });
  };

  const handleValidatePaths = async () => {
    setPathValidating(true);
    try {
      const res = await validateBookPaths();
      if (res.missing_count === 0) {
        message.success(`所有 ${res.total} 个文件路径均有效`);
      } else {
        Modal.warning({
          title: '文件路径验证结果',
          content: (
            <div>
              <p>有效: {res.valid} / {res.total}</p>
              <p style={{ color: '#ff4d4f' }}>丢失: {res.missing_count}</p>
              {res.missing.slice(0, 20).map((m: any) => (
                <div key={m.book_id} style={{ fontSize: 12, marginBottom: 4 }}>
                  {m.title || m.file_name}: {m.file_path || '无路径'}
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

  // 归集新书：预览
  const handleCollectPreview = async (customTargetDir?: string) => {
    setCollectLoading(true);
    try {
      const res = await findAndCollectBooks(true, undefined, undefined, customTargetDir || targetDir || undefined);
      const items: FindCollectItem[] = (res.results || []).map((r: any) => {
        const rawName = r.file_name || '';
        const ext = rawName.includes('.') ? '.' + rawName.split('.').pop()! : '';
        const clean = r.clean_title || r.title || rawName.replace(/\.[^.]+$/, '') || '';
        return {
          file_name: rawName,
          title: r.title || '',
          clean_title: r.clean_title || r.title || '',
          new_name: clean + ext,
          is_duplicate: r.is_duplicate || false,
          can_overwrite: r.can_overwrite || false,
          existing_size: r.existing_size || 0,
          size: r.size || 0,
          duplicate_type: r.duplicate_type || null,
          target_path: r.moved_to || '',
          file_path: r.file_path || '',
          status: r.status || 'preview',
          imported: false,
          updated_existing: r.updated_existing || false,
        };
      });
      setCollectItems(items);
      setRenameApplied(false);
      setCollectModalOpen(true);
      if (items.length === 0) {
        message.info('没有找到需要归集的新书');
      }
    } catch (e: any) {
      const errData = e?.response?.data;
      if (errData?.need_target_dir) {
        // 需要用户选择目标目录
        setDirBrowserPath('C:\\');
        setDirBrowserOpen(true);
        loadDirBrowser('C:\\');
      } else {
        message.error('查找新书预览失败: ' + (errData?.error || e?.message || ''));
      }
    } finally {
      setCollectLoading(false);
    }
  };

  // 目录浏览器
  const loadDirBrowser = async (path: string) => {
    setDirBrowserLoading(true);
    setDirBrowserPath(path);
    try {
      const items = await browseDirectory(path);
      setDirBrowserItems(items || []);
    } catch {
      message.error('无法浏览目录');
      setDirBrowserItems([]);
    } finally {
      setDirBrowserLoading(false);
    }
  };

  const handleDirSelect = (dir: string) => {
    setTargetDir(dir);
    setDirBrowserOpen(false);
    // 重新执行预览（使用选中的目标目录）
    handleCollectPreview(dir);
  };

  // 归集新书：应用重命名
  const handleApplyRenames = async () => {
    const renames: Record<string, string> = {};
    collectItems.forEach((item) => {
      // 跳过重复且用户未勾选覆盖的项
      if (item.is_duplicate && !overwritePaths.has(item.file_path)) return;
      if (item.new_name && item.new_name !== item.file_name) {
        renames[item.file_name] = item.new_name;
      }
    });
    if (Object.keys(renames).length === 0) {
      message.info('文件名无需修改，跳过重命名步骤');
      setRenameApplied(true);
      return;
    }
    setRenameNewLoading(true);
    try {
      const res = await renameNewBooks(renames);
      if (res.ok_count > 0) {
        message.success(`已重命名 ${res.ok_count} 个文件`);
        // 重命名成功后重新预览（dry run），获取最新的去重状态
        const fresh = await findAndCollectBooks(true);
        const freshItems: FindCollectItem[] = (fresh.results || []).map((r: any) => {
          const rawName = r.file_name || '';
          const ext = rawName.includes('.') ? '.' + rawName.split('.').pop()! : '';
          const clean = r.clean_title || r.title || rawName.replace(/\.[^.]+$/, '') || '';
          // 保留用户编辑过的 new_name（如需）
          const prev = collectItems.find((p) => p.file_path === r.file_path);
          return {
            file_name: rawName,
            title: r.title || '',
            clean_title: r.clean_title || r.title || '',
            new_name: prev?.new_name || clean + ext,
            is_duplicate: r.is_duplicate || false,
            can_overwrite: r.can_overwrite || false,
            existing_size: r.existing_size || 0,
            size: r.size || 0,
            duplicate_type: r.duplicate_type || null,
            target_path: r.moved_to || '',
            file_path: r.file_path || '',
            status: r.status || 'preview',
            imported: false,
            updated_existing: r.updated_existing || false,
          };
        });
        setCollectItems(freshItems);
        setRenameApplied(true);
        // 如果有 item 经重命名后不再是 duplicate，给个提示
        const resolved = freshItems.filter((f) => {
          const wasDup = collectItems.find((p) => p.file_path === f.file_path)?.is_duplicate;
          return wasDup && !f.is_duplicate;
        });
        if (resolved.length > 0) {
          message.success(`${resolved.length} 个文件通过重命名解决冲突`);
        }
      }
      if (res.ok_count < res.total) {
        const errors = res.results.filter((r) => r.status !== 'ok').map((r) => `${r.old_name} → ${r.new_name}: ${r.error}`).join('; ');
        message.warning(`${res.ok_count}/${res.total} 成功，失败: ${errors}`);
      }
    } catch (e: any) {
      message.error('重命名失败: ' + (e?.message || ''));
    } finally {
      setRenameNewLoading(false);
    }
  };

  // 归集新书：确认执行（文件已重命名，直接归集）
  const handleCollectConfirm = async () => {
    setCollectConfirming(true);
    try {
      const res = await findAndCollectBooks(false, undefined, Array.from(overwritePaths), targetDir || undefined);
      const imported = (res.results || []).filter((r: any) => r.imported).length;
      const skipped = (res.results || []).filter((r: any) => r.status === 'duplicate_skipped' || r.status === 'error').length;
      message.success(`归集完成！导入 ${imported}，跳过 ${skipped}`);
      setCollectModalOpen(false);
      setCollectItems([]);
      setOverwritePaths(new Set());

      // 归集后自动扫描 BaiduNetdiskDownload 是否有新增图书
      setScanningAfterCollect(true);
      try {
        const scanRes = await scanAndImportBooks();
        if (scanRes.imported > 0) {
          message.success(`扫描到 ${scanRes.imported} 本新增图书`);
        }
      } catch {
        // 扫描失败不影响主流程
      } finally {
        setScanningAfterCollect(false);
      }

      loadBooks({ per_page: 2000, sort_by: 'category' });
    } catch {
      message.error('归集新书执行失败');
    } finally {
      setCollectConfirming(false);
    }
  };

  const formatSize = (bytes: number | undefined | null) => {
    const n = bytes || 0;
    if (n <= 0) return '?';
    if (n >= 1048576) return `${(n / 1048576).toFixed(1)} MB`;
    if (n >= 1024) return `${(n / 1024).toFixed(1)} KB`;
    return `${n} B`;
  };

  // 切换覆盖状态
  const toggleOverwrite = (filePath: string) => {
    setOverwritePaths((prev) => {
      const next = new Set(prev);
      if (next.has(filePath)) next.delete(filePath);
      else next.add(filePath);
      return next;
    });
  };

  // 更新单个归集项的新文件名
  const handleCollectRename = (filePath: string, newName: string) => {
    setCollectItems((prev) =>
      prev.map((item) =>
        item.file_path === filePath ? { ...item, new_name: newName } : item
      )
    );
  };

  // 重命名弹窗
  const [renameModalOpen, setRenameModalOpen] = useState(false);
  const [renameTarget, setRenameTarget] = useState<Book | null>(null);
  const [renameValue, setRenameValue] = useState('');
  const [renameLoading, setRenameLoading] = useState(false);

  const handleRenameOpen = async (record: Book) => {
    setRenameTarget(record);
    setRenameValue(record.file_name || '');
    setRenameModalOpen(true);
    // 异步解析文件名，用正则过滤后的结果作为默认值
    try {
      const parsed = await parseFilename(record.file_name || '');
      const clean = parsed.clean_title || parsed.cleaned || parsed.title || record.file_name || '';
      const ext = record.file_name?.includes('.') ? '.' + record.file_name.split('.').pop()! : '';
      const nameWithoutExt = record.file_name?.replace(/\.[^.]+$/, '') || '';
      setRenameValue(clean === nameWithoutExt ? record.file_name! : clean + ext);
    } catch {
      // 解析失败则保留原始文件名
    }
  };

  const handleRenameConfirm = async () => {
    if (!renameTarget || !renameValue.trim()) return;
    const newName = renameValue.trim();
    if (newName === renameTarget.file_name) {
      setRenameModalOpen(false);
      return;
    }
    setRenameLoading(true);
    try {
      const res = await renameBookFile(renameTarget.book_id, newName);
      message.success(`已重命名为 ${res.new_name}`);
      setRenameModalOpen(false);
      loadBooks({ per_page: 2000, sort_by: 'category' });
    } catch (e: any) {
      message.error('重命名失败: ' + (e?.response?.data?.error || e?.message || ''));
    } finally {
      setRenameLoading(false);
    }
  };

  // 新增图书（BaiduNetdiskDownload）
  const newBooks = useMemo(() =>
    books.filter((b) => b.category === 'BaiduNetdiskDownload'),
    [books]
  );

  // 按分类分组（排除新增图书）
  const grouped = useMemo(() => {
    const groups: Record<string, Book[]> = {};
    const filtered = category
      ? books.filter((b) => b.category === category)
      : books;
    filtered.forEach((b) => {
      if (b.category === 'BaiduNetdiskDownload') return;
      const cat = b.category || '未分类';
      if (!groups[cat]) groups[cat] = [];
      groups[cat].push(b);
    });
    return groups;
  }, [books, category]);

  const sortedCats = useMemo(() =>
    Object.entries(grouped).sort(([a], [b]) => a.localeCompare(b)),
    [grouped]
  );

  // 分类筛选下拉选项（全部数据提取，排除新增图书）
  const categoryOptions = useMemo(() => {
    const cats = new Set<string>();
    books.forEach((b) => {
      if (b.category && b.category !== 'BaiduNetdiskDownload') cats.add(b.category);
    });
    return Array.from(cats).sort();
  }, [books]);

  // 单个分类内的列
  const columns = useMemo(() => [
    {
      title: '书名',
      dataIndex: 'title',
      key: 'title',
      render: (title: string, record: Book) => (
        <a onClick={() => navigate(`/books/${record.book_id}`)} style={{ fontWeight: 600 }}>
          {title || record.file_name}
        </a>
      ),
    },
    {
      title: '文件大小',
      dataIndex: 'file_size',
      key: 'file_size',
      width: 100,
      render: (size: string) => {
        if (!size) return '-';
        const num = parseInt(size, 10);
        if (isNaN(num)) return size;
        if (num >= 1048576) return `${(num / 1048576).toFixed(1)} MB`;
        if (num >= 1024) return `${(num / 1024).toFixed(1)} KB`;
        return `${num} B`;
      },
    },
    {
      title: '格式',
      dataIndex: 'format',
      key: 'format',
      width: 60,
      render: (fmt: string) => (
        <Tag color={FORMAT_COLORS[fmt] || 'default'}>{fmt || '未知'}</Tag>
      ),
    },
    {
      title: '标签',
      dataIndex: 'tags',
      key: 'tags',
      render: (tags: string) => tags ? tags.split(',').map((t: string) => (
        <Tag key={t} style={{ borderRadius: 8, marginBottom: 2, fontSize: 11 }}>{t.trim()}</Tag>
      )) : <span style={{ color: '#ccc' }}>-</span>,
    },
    {
      title: '添加时间',
      dataIndex: 'added_at',
      key: 'added_at',
      width: 100,
      render: (d: string) => d ? d.slice(0, 10) : '-',
    },
    {
      title: '操作',
      key: 'actions',
      width: 120,
      render: (_: any, record: Book) => (
        <Space>
          <Tooltip title="查看详情">
            <Button type="text" icon={<EyeOutlined />}
              onClick={() => navigate(`/books/${record.book_id}`)} />
          </Tooltip>
          <Tooltip title="重命名">
            <Button type="text" icon={<EditOutlined />}
              onClick={() => handleRenameOpen(record)}
              style={{ color: '#19c8b9' }} />
          </Tooltip>
          <Tooltip title="删除">
            <Button type="text" danger icon={<DeleteOutlined />}
              onClick={() => handleDelete(record.book_id)} />
          </Tooltip>
        </Space>
      ),
    },
  ], [navigate, handleRenameOpen]);

  const handleCatPageChange = useCallback((cat: string, p: number) => {
    setCatPages((prev) => ({ ...prev, [cat]: p }));
  }, []);

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <h1 className="page-title" style={{ marginBottom: 0 }}>
          图书管理
          <span style={{ fontSize: 14, color: '#8a7a6a', fontWeight: 400, marginLeft: 12 }}>
            共 {total} 本 / {sortedCats.length} 个分类
            {newBooks.length > 0 && (
              <Tag color="volcano" style={{ marginLeft: 8, borderRadius: 8 }}>{newBooks.length} 本新书</Tag>
            )}
          </span>
        </h1>
        <Space>
          <Button icon={<ClusterOutlined />} loading={collectLoading}
            onClick={() => handleCollectPreview()} className="island-btn">
            归集新书
          </Button>
          <Button icon={<SearchOutlined />} loading={pathValidating}
            onClick={handleValidatePaths} className="island-btn">
            验证路径
          </Button>
          <Button type="primary" className="island-btn" icon={<PlusOutlined />}
            onClick={() => setImportModalOpen(true)}>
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
              onPressEnter={() => loadBooks({ search: search, per_page: 2000, sort_by: 'category' })}
              allowClear
              style={{ borderRadius: 14 }}
            />
          </Col>
          <Col>
            <Select
              placeholder="分类筛选"
              value={category || undefined}
              onChange={(v) => setCategory(v || '')}
              allowClear
              style={{ width: 160, borderRadius: 14 }}
              options={categoryOptions.map((c) => ({ value: c, label: c }))}
            />
          </Col>
          <Col>
            <Button type="primary" onClick={() => loadBooks({ search, per_page: 2000, sort_by: 'category' })}
              style={{ borderRadius: 14 }}>
              搜索
            </Button>
          </Col>
        </Row>
      </Card>

      {/* ─── 新增图书（BaiduNetdiskDownload）────────────────────────── */}
      {newBooks.length > 0 && (
        <Card
          className="island-card"
          style={{ marginBottom: 16, borderLeft: '3px solid #ff4d4f' }}
          title={
            <Space>
              <ClusterOutlined style={{ color: '#ff4d4f' }} />
              <span style={{ fontWeight: 700 }}>新增图书</span>
              <Tag color="volcano" style={{ borderRadius: 8 }}>{newBooks.length} 本</Tag>
            </Space>
          }
          extra={
            <Button icon={<ClusterOutlined />} loading={collectLoading}
              onClick={() => handleCollectPreview()} size="small" style={{ borderRadius: 10 }}>              归集新书
            </Button>
          }
        >
          <Table
            dataSource={newBooks}
            columns={[
              {
                title: '文件名',
                dataIndex: 'file_name',
                key: 'file_name',
                ellipsis: true,
                render: (name: string, record: Book) => (
                  <a onClick={() => navigate(`/books/${record.book_id}`)} style={{ fontWeight: 600 }}>
                    {name}
                  </a>
                ),
              },
              {
                title: '格式',
                dataIndex: 'format',
                key: 'format',
                width: 60,
                render: (fmt: string) => (
                  <Tag color={FORMAT_COLORS[fmt] || 'default'}>{fmt || '未知'}</Tag>
                ),
              },
              {
                title: '状态',
                dataIndex: 'status',
                key: 'status',
                width: 80,
                render: (s: string) => (
                  <Tag color={STATUS_COLORS[s] || 'default'}>{s || '新增'}</Tag>
                ),
              },
              {
                title: '操作',
                key: 'actions',
                width: 120,
                render: (_: any, record: Book) => (
                  <Space>
                    <Tooltip title="重命名">
                      <Button type="text" icon={<EditOutlined />}
                        onClick={() => handleRenameOpen(record)}
                        style={{ color: '#19c8b9' }} />
                    </Tooltip>
                    <Tooltip title="删除">
                      <Button type="text" danger icon={<DeleteOutlined />}
                        onClick={() => handleDelete(record.book_id)} />
                    </Tooltip>
                  </Space>
                ),
              },
            ]}
            rowKey="book_id"
            size="small"
            pagination={false}
          />
        </Card>
      )}

      {/* ─── 分类列表 ──────────────────────────────────────────────── */}
      <Collapse
        ghost
        expandIconPosition="end"
        activeKey={activeCategories}
        onChange={(keys) => setActiveCategories(keys as string[])}
      >
        {sortedCats.map(([catName, items]) => {
          const cp = catPages[catName] || 1;
          const start = (cp - 1) * PER_CATEGORY_PAGE_SIZE;
          const paged = items.slice(start, start + PER_CATEGORY_PAGE_SIZE);

          return (
            <Panel
              key={catName}
              header={
                <Space>
                  <FolderOpenOutlined style={{ color: '#19c8b9' }} />
                  <span style={{ fontWeight: 700, fontSize: 15 }}>{catName}</span>
                  <Tag color="geekblue" style={{ borderRadius: 10 }}>{items.length} 本</Tag>
                </Space>
              }
              style={{ marginBottom: 8, border: '1px solid #e8e0d8', borderRadius: 16, background: '#fff' }}
            >
              <Table
                dataSource={paged}
                columns={columns}
                rowKey="book_id"
                pagination={{
                  current: cp,
                  pageSize: PER_CATEGORY_PAGE_SIZE,
                  total: items.length,
                  onChange: (p) => handleCatPageChange(catName, p),
                  size: 'small',
                  showSizeChanger: false,
                }}
                size="small"
                rowSelection={{
                  selectedRowKeys: selectedIds,
                  onSelect: (record) => toggleSelect(record.book_id),
                  onSelectAll: (_, selectedRows) => selectAll(selectedRows.map((r) => r.book_id)),
                }}
                style={{ borderRadius: 12 }}
              />
            </Panel>
          );
        })}
      </Collapse>

      {/* 归集新书弹窗 */}
      <Modal
        title={
          <Space>
            <ClusterOutlined style={{ color: '#19c8b9' }} />
            <span>归集新书</span>
            {!renameApplied ? (
              <Tag color="processing" style={{ borderRadius: 8, marginLeft: 8 }}>步骤 1：重命名</Tag>
            ) : (
              <Tag color="success" style={{ borderRadius: 8, marginLeft: 8 }}>步骤 2：归集</Tag>
            )}
          </Space>
        }
        open={collectModalOpen}
        onCancel={() => { setCollectModalOpen(false); setCollectItems([]); }}
        width={1500}
        footer={[
          <Button key="cancel" onClick={() => { setCollectModalOpen(false); setCollectItems([]); }}>
            取消
          </Button>,
          <Button key="targetdir" icon={<FolderOpenOutlined />}
            onClick={() => { setDirBrowserPath(targetDir || 'C:\\'); setDirBrowserOpen(true); loadDirBrowser(targetDir || 'C:\\'); }}>
            {targetDir ? '变更目录' : '选择目录'}
          </Button>,
          !renameApplied ? (
            <Button key="rename" type="primary" icon={<EditOutlined />}
              loading={renameNewLoading}
              onClick={handleApplyRenames}
              disabled={collectItems.length === 0 || collectItems.every((i) => i.is_duplicate && !overwritePaths.has(i.file_path))}>
              应用重命名
            </Button>
          ) : (
            <Button key="apply" type="primary" danger
              loading={collectConfirming}
              onClick={handleCollectConfirm}
              disabled={collectItems.length === 0}>
              确认归集 ({collectItems.length} 个文件)
            </Button>
          ),
        ]}
      >
        {/* 目标目录信息条 */}
        {(targetDir || collectItems.some(i => i.target_path)) && (
          <div style={{
            marginBottom: 12, padding: '6px 12px',
            background: targetDir ? '#fff7e6' : '#f6ffed',
            borderRadius: 10, fontSize: 12, color: '#666',
          }}>
            📁 归集目标：<code style={{ color: targetDir ? '#fa8c16' : '#52c41a' }}>
              {targetDir || '自动检测'}
            </code>
            {scanningAfterCollect && (
              <span style={{ marginLeft: 16, color: '#1890ff' }}>🔄 扫描新增图书...</span>
            )}
          </div>
        )}

        {collectItems.length > 0 ? (
          <Table
            dataSource={collectItems}
            columns={[
              {
                title: '文件名',
                dataIndex: 'file_name',
                key: 'file_name',
                ellipsis: true,
                width: 350,
              },
              {
                title: '新文件名',
                dataIndex: 'new_name',
                key: 'new_name',
                width: 300,
                render: (v: string, record: FindCollectItem) => (
                  <Input
                    size="small"
                    value={record.new_name || v}
                    onChange={(e) => handleCollectRename(record.file_path, e.target.value)}
                    style={{ borderRadius: 8, borderColor: renameApplied ? '#52c41a' : undefined }}
                    disabled={renameApplied}
                  />
                ),
              },
              {
                title: '匹配结果',
                dataIndex: 'is_duplicate',
                key: 'is_duplicate',
                width: 200,
                render: (_: boolean, record: FindCollectItem) => {
                  // 用户已勾选覆盖
                  if (record.is_duplicate && overwritePaths.has(record.file_path)) {
                    return (
                      <div>
                        <Tag color="warning" style={{ borderRadius: 8 }}>将覆盖</Tag>
                        {Math.max(0,record.existing_size||0) > 0 && (
                          <span style={{ fontSize: 11, color: '#888' }}>
                            {formatSize(record.existing_size)} → {formatSize(record.size)}
                          </span>
                        )}
                      </div>
                    );
                  }
                  // 新文件更大，自动可覆盖
                  if (!record.is_duplicate && record.can_overwrite) {
                    return <Tag color="warning" style={{ borderRadius: 8 }}>可覆盖（新文件更大）</Tag>;
                  }
                  // 同名文件重复
                  if (record.is_duplicate && record.duplicate_type === 'filename') {
                    return (
                      <div>
                        <Tag color="error" style={{ borderRadius: 8 }}>同名文件</Tag>
                        {Math.max(0,record.existing_size||0) > 0 && (
                          <span style={{ fontSize: 11, color: '#888' }}>
                            新 {formatSize(record.size)} / 旧 {formatSize(record.existing_size)}
                          </span>
                        )}
                      </div>
                    );
                  }
                  // 标题重复
                  if (record.is_duplicate && record.duplicate_type === 'title') {
                    return (
                      <div>
                        <Tag color="error" style={{ borderRadius: 8 }}>标题重复</Tag>
                        {Math.max(0,record.existing_size||0) > 0 && (
                          <span style={{ fontSize: 11, color: '#888' }}>
                            新 {formatSize(record.size)} / 旧 {formatSize(record.existing_size)}
                          </span>
                        )}
                      </div>
                    );
                  }
                  return <Tag color="success" style={{ borderRadius: 8 }}>新书</Tag>;
                },
              },
              {
                title: '覆盖',
                key: 'overwrite',
                width: 80,
                render: (_: any, record: FindCollectItem) => {
                  if (!record.is_duplicate) return <span style={{ color: '#ccc' }}>-</span>;
                  return (
                    <input
                      type="checkbox"
                      checked={overwritePaths.has(record.file_path)}
                      onChange={() => toggleOverwrite(record.file_path)}
                      style={{ cursor: 'pointer', transform: 'scale(1.2)' }}
                    />
                  );
                },
              },
              {
                title: '目标路径',
                key: 'target_path',
                width: 300,
                render: (_: any, record: FindCollectItem) => {
                  if (record.is_duplicate && !overwritePaths.has(record.file_path)) {
                    return <span style={{ color: '#999', fontSize: 12 }}>已存在，跳过</span>;
                  }
                  if (record.is_duplicate && overwritePaths.has(record.file_path)) {
                    return (
                      <span style={{ color: '#fa8c16', fontSize: 12, fontFamily: 'monospace' }}>
                        {record.target_path || '将覆盖旧文件'}
                      </span>
                    );
                  }
                  return record.target_path
                    ? <Tooltip title={record.target_path}><span style={{ fontSize: 12, fontFamily: 'monospace' }}>{record.target_path}</span></Tooltip>
                    : <span style={{ color: '#19c8b9', fontSize: 12 }}>将自动归集到分类目录</span>;
                },
              },
            ]}
            rowKey="file_path"
            size="small"
            pagination={false}
            scroll={{ y: 400 }}
          />
        ) : (
          <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
            <ClusterOutlined style={{ fontSize: 48, marginBottom: 16 }} />
            <p>未在下载目录中发现新书</p>
          </div>
        )}
      </Modal>

      {/* 重命名弹窗 */}
      <Modal
        title={<span><EditOutlined style={{ color: '#19c8b9', marginRight: 8 }} />重命名文件</span>}
        open={renameModalOpen}
        onCancel={() => setRenameModalOpen(false)}
        onOk={handleRenameConfirm}
        okText="确认重命名"
        cancelText="取消"
        confirmLoading={renameLoading}
        okButtonProps={{ danger: true }}
      >
        <div style={{ marginBottom: 8, color: '#5a4a3a' }}>
          当前文件名：
          <Tag style={{ marginLeft: 8, borderRadius: 8 }}>{renameTarget?.file_name}</Tag>
        </div>
        <Input
          value={renameValue}
          onChange={(e) => setRenameValue(e.target.value)}
          placeholder="输入新文件名（含扩展名）"
          style={{ borderRadius: 12 }}
        />
        <div style={{ marginTop: 8, color: '#8a7a6a', fontSize: 12 }}>
          修改后将同步重命名磁盘文件并更新数据库
        </div>
      </Modal>

      {/* 选择目标目录弹窗 */}
      <Modal
        title="选择归集目标目录"
        open={dirBrowserOpen}
        onCancel={() => setDirBrowserOpen(false)}
        footer={null}
        width={600}
      >
        <div style={{ marginBottom: 12 }}>
          <Input.Search
            value={dirBrowserPath}
            onChange={(e) => setDirBrowserPath(e.target.value)}
            onSearch={(v) => loadDirBrowser(v)}
            placeholder="输入目录路径"
            style={{ borderRadius: 10 }}
          />
        </div>
        <div style={{ maxHeight: 400, overflow: 'auto', border: '1px solid #f0f0f0', borderRadius: 10, padding: 8 }}>
          {dirBrowserLoading ? (
            <div style={{ textAlign: 'center', padding: 20, color: '#999' }}>加载中...</div>
          ) : dirBrowserItems.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 20, color: '#999' }}>此目录下没有子目录</div>
          ) : (
            dirBrowserItems
              .filter((item: any) => item.is_dir)
              .map((item: any) => (
                <div
                  key={item.path}
                  style={{
                    padding: '6px 12px',
                    cursor: 'pointer',
                    borderRadius: 8,
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                  onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.background = '#f5f5f5'; }}
                  onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.background = 'transparent'; }}
                >
                  <span
                    style={{ flex: 1 }}
                    onClick={() => loadDirBrowser(item.path)}
                  >
                    📁 {item.name}
                  </span>
                  <Button
                    size="small"
                    type="primary"
                    style={{ borderRadius: 8 }}
                    onClick={() => handleDirSelect(item.path)}
                  >
                    选择此目录
                  </Button>
                </div>
              ))
          )}
        </div>
        {targetDir && (
          <div style={{ marginTop: 12, padding: '8px 12px', background: '#fff7e6', borderRadius: 10, fontSize: 12 }}>
            当前选择: <code>{targetDir}</code>
          </div>
        )}
      </Modal>

      <BatchActionsBar
        resource="books"
        selectedIds={selectedIds}
        onClear={clearSelection}
        onComplete={() => {
          clearSelection();
          loadBooks({ per_page: 2000, sort_by: 'category' });
        }}
      />

      <BookImportModal
        open={importModalOpen}
        onClose={() => setImportModalOpen(false)}
        onSuccess={() => loadBooks({ per_page: 2000, sort_by: 'category' })}
      />
    </div>
  );
};

export default BookList;
