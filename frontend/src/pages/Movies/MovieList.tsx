import React, { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Table, Input, Tag, Button, Space, Card, Modal, message, Tooltip, Rate, Select, Row, Col,
} from 'antd';
import {
  SearchOutlined, DeleteOutlined, EyeOutlined, StarOutlined,
  PlaySquareOutlined, FolderOpenOutlined, PlusOutlined, ScissorOutlined,
  RadarChartOutlined, TagsOutlined,
} from '@ant-design/icons';
import {
  fetchMovies, updateMovie, playMovie, openMovieFolder,
  validateMoviePaths, scanMetadata, getMetadataStatus, fetchTagsUsage,
  startScan, getScanStatus, tagMoviesByCode,
} from '../../api';
import type { Movie } from '../../types';
import BatchActionsBar from '../../components/BatchActionsBar';
import TagSelector from '../../components/TagSelector';
import ActorSidebar from '../../components/ActorSidebar';
import ActressDetail from '../../components/ActressDetail';
import QuickRate from '../../components/QuickRate';

const STATUS_COLORS: Record<string, string> = {
  new: 'processing',
  organized: 'blue',
  classified: 'success',
  archived: 'default',
};

const MovieList: React.FC = () => {
  const navigate = useNavigate();
  const [movies, setMovies] = useState<Movie[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [actorFilter, setActorFilter] = useState<string>('');
  const [sortBy, setSortBy] = useState('downloaded_at');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [tagFilter, setTagFilter] = useState<string[]>([]);
  const [allTags, setAllTags] = useState<Array<{ name: string; count: number }>>([]);
  const [showAllTags, setShowAllTags] = useState(false);
  const [isMobile, setIsMobile] = useState(window.innerWidth < 768);
  const [expandedTags, setExpandedTags] = useState<Set<string>>(new Set());
  const [togglingTags, setTogglingTags] = useState<Set<string>>(new Set());

  useEffect(() => {
    const onResize = () => setIsMobile(window.innerWidth < 768);
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  // 加载可用标签
  useEffect(() => {
    fetchTagsUsage().then((res) => {
      const tags = [...res.predefined, ...res.custom]
        .filter((t) => (t.per_resource?.movies || 0) > 0)
        .sort((a, b) => b.count - a.count);
      setAllTags(tags);
    }).catch(() => {});
  }, []);

  // 演员侧栏
  const [actressDrawerOpen, setActressDrawerOpen] = useState(false);
  const [selectedActress, setSelectedActress] = useState('');

  // 快速评分
  const [quickRateOpen, setQuickRateOpen] = useState(false);

  // 路径验证
  const [pathValidating, setPathValidating] = useState(false);

  // 元数据扫描 (ffprobe)
  const [scanning, setScanning] = useState(false);
  const [scanProgress, setScanProgress] = useState<{ done: number; total: number; current: string } | null>(null);

  // 文件扫描 (scanner)
  const [fileScanning, setFileScanning] = useState(false);
  const [fileScanProgress, setFileScanProgress] = useState<{ done: number; total: number; current: string } | null>(null);

  // 番号标签
  const [tagByCodeLoading, setTagByCodeLoading] = useState(false);

  const loadMovies = useCallback(async (params?: { page?: number }) => {
    setLoading(true);
    try {
      const p = params?.page ?? page;
      const res = await fetchMovies({
        page: p,
        per_page: 50,
        search,
        tags: tagFilter.length > 0 ? tagFilter : undefined,
        status: statusFilter || undefined,
        actor: actorFilter || undefined,
        sort_by: sortBy,
        sort_order: 'desc',
      });
      setMovies(res.records);
      setTotal(res.total);
      setPage(res.page);
    } catch (e: any) {
      message.error('加载影片数据失败: ' + (e?.message || '后端服务未启动？'));
      setMovies([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  }, [page, search, tagFilter, statusFilter, actorFilter, sortBy]);

  useEffect(() => {
    loadMovies();
  }, [loadMovies]);

  const handleQuickRate = async (id: string, rating: number) => {
    await updateMovie(id, { rating });
    loadMovies();
  };

  const handleActorSelect = (actor: string) => {
    setActorFilter(actor);
    loadMovies({ page: 1 });
  };

  const handleActorClick = (actor: string, e?: React.MouseEvent) => {
    if (e) e.stopPropagation();
    setSelectedActress(actor);
    setActressDrawerOpen(true);
  };

  const handlePlay = async (id: string) => {
    try {
      await playMovie(id);
    } catch {
      message.error('播放失败');
    }
  };

  const handleOpenFolder = async (id: string) => {
    try {
      await openMovieFolder(id);
    } catch {
      message.error('打开文件夹失败');
    }
  };

  const handleValidatePaths = async () => {
    setPathValidating(true);
    try {
      const res = await validateMoviePaths();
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
                <div key={m.movie_id} style={{ fontSize: 12, marginBottom: 4 }}>
                  {m.movie_name || m.file_name}: {m.file_path || '无路径'}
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

  const handleMetadataScan = async () => {
    setScanning(true);
    setScanProgress(null);
    try {
      const { task_id } = await scanMetadata('movies');
      // 轮询任务状态
      const poll = async () => {
        const status = await getMetadataStatus(task_id);
        setScanProgress({ done: status.done, total: status.total, current: status.current });
        if (status.running) {
          setTimeout(poll, 1000);
        } else {
          setScanning(false);
          message.success('元数据扫描完成');
          loadMovies();
        }
      };
      poll();
    } catch {
      setScanning(false);
      message.error('启动扫描失败。请确认已安装 ffprobe。');
    }
  };

  const handleFileScan = async () => {
    setFileScanning(true);
    setFileScanProgress(null);
    try {
      const { task_id } = await startScan();
      const poll = async () => {
        const status = await getScanStatus(task_id);
        setFileScanProgress({
          done: status.done,
          total: status.total,
          current: status.current,
        });
        if (status.running) {
          setTimeout(poll, 1500);
        } else {
          setFileScanning(false);
          const lastMsg = status.messages?.[status.messages.length - 1] || '扫描完成';
          message.success(lastMsg);
          loadMovies();
        }
      };
      poll();
    } catch {
      setFileScanning(false);
      message.error('启动文件扫描失败');
    }
  };

  const handleTagByCode = async () => {
    setTagByCodeLoading(true);
    try {
      const res = await tagMoviesByCode();
      if (res.matched === 0) {
        message.info('没有找到可匹配番号前缀的影片');
      } else {
        const tagSummary = Object.entries(res.tags_added)
          .sort((a, b) => b[1] - a[1])
          .slice(0, 10)
          .map(([tag, count]) => `${tag}(${count})`)
          .join(', ');
        message.success(`匹配 ${res.matched} 部影片，新增标签: ${tagSummary}`);
        loadMovies();
      }
    } catch {
      message.error('番号标签匹配失败');
    } finally {
      setTagByCodeLoading(false);
    }
  };

  const handleRated = () => {
    loadMovies();
  };

  const [tagEditVisible, setTagEditVisible] = useState(false);
  const [tagEditMovie, setTagEditMovie] = useState<Movie | null>(null);
  const [tagEditValue, setTagEditValue] = useState('');

  const handleEditTags = (movie: Movie) => {
    setTagEditMovie(movie);
    setTagEditValue(movie.tags || '');
    setTagEditVisible(true);
  };

  const handleSaveTags = async () => {
    if (!tagEditMovie) return;
    await updateMovie(tagEditMovie.movie_id, { tags: tagEditValue });
    message.success('标签已更新');
    setTagEditVisible(false);
    loadMovies();
  };

  const handleQuickToggleTag = async (movie: Movie, tag: string) => {
    const key = `${movie.movie_id}:${tag}`;
    if (togglingTags.has(key)) return;
    setTogglingTags((prev) => new Set(prev).add(key));

    const currentTags = movie.tags
      ? movie.tags.split(',').map((t) => t.trim()).filter(Boolean)
      : [];
    const tagExists = currentTags.includes(tag);
    const newTags = tagExists
      ? currentTags.filter((t) => t !== tag)
      : [...currentTags, tag];

    try {
      await updateMovie(movie.movie_id, { tags: newTags.join(',') });
      // 本地即时更新，避免全量刷新
      setMovies((prev) =>
        prev.map((m) =>
          m.movie_id === movie.movie_id ? { ...m, tags: newTags.join(',') } : m
        )
      );
    } catch {
      message.error('标签更新失败');
    } finally {
      setTogglingTags((prev) => {
        const next = new Set(prev);
        next.delete(key);
        return next;
      });
    }
  };

  const columns = [
    {
      title: '封面',
      key: 'cover',
      width: 56,
      render: (_: any, record: Movie) => (
        <div style={{
          width: 40, height: 56, borderRadius: 6, overflow: 'hidden',
          background: '#f0ece6', display: 'flex', alignItems: 'center', justifyContent: 'center',
          cursor: 'pointer', fontSize: 10, color: '#ccc',
        }}
          onClick={() => navigate(`/movies/${record.movie_id}`)}
        >
          {record.cover_url ? (
            <img src={record.cover_url} alt="" style={{ width: 40, height: 56, objectFit: 'cover' }}
              onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }}
            />
          ) : '无'}
        </div>
      ),
    },
    {
      title: '番号',
      dataIndex: 'movie_name',
      key: 'movie_name',
      width: 140,
      render: (name: string, record: Movie) => (
        <a onClick={() => handlePlay(record.movie_id)} style={{ fontWeight: 600, cursor: 'pointer' }}>
          {name || record.file_name}
        </a>
      ),
    },
    {
      title: '影片名称',
      dataIndex: 'file_name',
      key: 'file_name',
      width: 160,
      ellipsis: true,
      render: (name: string, record: Movie) => (
        <a onClick={() => navigate(`/movies/${record.movie_id}`)} style={{ cursor: 'pointer' }}>
          {name}
        </a>
      ),
    },
    {
      title: '演员',
      dataIndex: 'actor',
      key: 'actor',
      width: 130,
      ellipsis: true,
      render: (actor: string) => actor ? (
        <a onClick={(e) => handleActorClick(actor, e)} style={{ fontSize: 12 }}>
          {actor}
        </a>
      ) : '-',
    },
    {
      title: '年份',
      dataIndex: 'release_year',
      key: 'release_year',
      width: 60,
    },
    {
      title: '评分',
      dataIndex: 'rating',
      key: 'rating',
      width: 150,
      render: (rating: number, record: Movie) => (
        <Rate
          value={rating}
          count={5}
          onChange={(val) => handleQuickRate(record.movie_id, val)}
          style={{ fontSize: 13 }}
        />
      ),
    },
    {
      title: '大小',
      dataIndex: 'file_size',
      key: 'file_size',
      width: 80,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (s: string) => (
        <Tag color={STATUS_COLORS[s] || 'default'}>{s || 'new'}</Tag>
      ),
    },
    {
      title: '标签',
      dataIndex: 'tags',
      key: 'tags',
      width: 200,
      render: (tags: string, record: Movie) => {
        const tagList = tags
          ? tags.split(',').map((t) => t.trim()).filter(Boolean)
          : [];
        if (tagList.length === 0) {
          return <span style={{ color: '#ccc' }}>-</span>;
        }
        const isExpanded = expandedTags.has(record.movie_id);
        const visibleTags = isExpanded ? tagList : tagList.slice(0, 5);
        const hasMore = tagList.length > 5;
        return (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 3, alignItems: 'center' }}>
            {visibleTags.map((t) => {
              const isToggling = togglingTags.has(`${record.movie_id}:${t}`);
              return (
                <Tag
                  key={t}
                  className={`movie-tag-clickable${isToggling ? ' toggling' : ''}`}
                  onClick={() => handleQuickToggleTag(record, t)}
                >
                  {t}
                </Tag>
              );
            })}
            {hasMore && !isExpanded && (
              <Button
                type="link"
                size="small"
                className="tag-bar-btn expand"
                onClick={() => {
                  setExpandedTags((prev) => new Set(prev).add(record.movie_id));
                }}
              >
                +{tagList.length - 5}
              </Button>
            )}
            {hasMore && isExpanded && (
              <Button
                type="link"
                size="small"
                className="tag-bar-btn expand"
                onClick={() => {
                  setExpandedTags((prev) => {
                    const next = new Set(prev);
                    next.delete(record.movie_id);
                    return next;
                  });
                }}
              >
                收起
              </Button>
            )}
          </div>
        );
      },
    },
    {
      title: '下载时间',
      dataIndex: 'downloaded_at',
      key: 'downloaded_at',
      width: 110,
      render: (d: string) => d ? d.slice(0, 10) : '-',
    },
    {
      title: '操作',
      key: 'actions',
      width: 120,
      fixed: 'right' as const,
      render: (_: any, record: Movie) => (
        <Space size={0}>
          <Tooltip title="播放">
            <Button type="text" size="small" icon={<PlaySquareOutlined />}
              onClick={() => handlePlay(record.movie_id)} />
          </Tooltip>
          <Tooltip title="定位文件">
            <Button type="text" size="small" icon={<FolderOpenOutlined />}
              onClick={() => handleOpenFolder(record.movie_id)} />
          </Tooltip>
          <Tooltip title="查看详情">
            <Button type="text" size="small" icon={<EyeOutlined />}
              onClick={() => navigate(`/movies/${record.movie_id}`)} />
          </Tooltip>
          <Tooltip title="编辑标签">
            <Button type="text" size="small" icon={<StarOutlined />}
              onClick={() => handleEditTags(record)} />
          </Tooltip>
        </Space>
      ),
    },
  ];

  const totalSize = movies.reduce((acc, m) => {
    try {
      const parts = (m.file_size || '').split(' ');
      if (parts.length === 2) {
        const val = parseFloat(parts[0]);
        const unit = parts[1].toUpperCase();
        const mults: Record<string, number> = { TB: 1024, GB: 1, MB: 1 / 1024 };
        return acc + val * (mults[unit] || 0);
      }
    } catch { }
    return acc;
  }, 0);

  return (
    <div>
      <div className="header-area">
        <div>
          <h1 className="page-title">电影管理</h1>
          {total > 0 && (
            <span className="page-subtitle">
              共 {total} 部，合计 {totalSize.toFixed(1)} GB
            </span>
          )}
        </div>
        <Space wrap>
          <Button icon={<StarOutlined />} onClick={() => setQuickRateOpen(true)}
            className="island-btn">
            {isMobile ? '' : '快速评分'}
          </Button>
          <Button icon={<RadarChartOutlined />} loading={fileScanning}
            onClick={handleFileScan} className="island-btn">
            {fileScanning && fileScanProgress
              ? `文件扫描 ${fileScanProgress.done}/${fileScanProgress.total}`
              : (isMobile ? '' : '扫描文件')}
          </Button>
          <Button icon={<TagsOutlined />} loading={tagByCodeLoading}
            onClick={handleTagByCode} className="island-btn">
            {isMobile ? '' : '自动标签'}
          </Button>
          <Button icon={<ScissorOutlined />} loading={scanning}
            onClick={handleMetadataScan} className="island-btn">
            {scanning && scanProgress
              ? `扫描中 ${scanProgress.done}/${scanProgress.total}`
              : (isMobile ? '' : '元数据扫描')}
          </Button>
          <Button icon={<SearchOutlined />} loading={pathValidating}
            onClick={handleValidatePaths} className="island-btn">
            {isMobile ? '' : '验证路径'}
          </Button>
        </Space>
      </div>

      <Row gutter={[16, 16]}>
        {/* 演员侧栏 - 小屏水平滚动，大屏固定侧栏 */}
        <Col xs={24} md={5} lg={4}>
          <ActorSidebar
            selectedActor={actorFilter}
            onSelect={handleActorSelect}
          />
        </Col>

        {/* 主内容区 */}
        <Col xs={24} md={19} lg={20}>
          <Card className="island-card" styles={{ body: { padding: isMobile ? 12 : 24 } }}>
            <Row gutter={[16, 12]} align="middle">
              <Col xs={24} sm={10}>
                <Input
                  placeholder="搜索番号、文件名、演员..."
                  prefix={<SearchOutlined />}
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  onPressEnter={() => loadMovies({ page: 1 })}
                  allowClear
                  className="island-input"
                />
              </Col>
              <Col xs={12} sm={4}>
                <Select
                  placeholder="状态筛选"
                  value={statusFilter || undefined}
                  onChange={(v) => { setStatusFilter(v || ''); setPage(1); }}
                  allowClear
                  className="island-select"
                  options={[
                    { value: 'new', label: '待整理' },
                    { value: 'organized', label: '已整理' },
                    { value: 'classified', label: '已分类' },
                  ]}
                />
              </Col>
              <Col xs={12} sm={4}>
                <Select
                  placeholder="排序"
                  value={sortBy}
                  onChange={(v) => { setSortBy(v); loadMovies({ page: 1 }); }}
                  className="island-select"
                  options={[
                    { value: 'downloaded_at', label: '下载时间' },
                    { value: 'rating', label: '评分' },
                    { value: 'release_year', label: '发行年份' },
                    { value: 'file_size', label: '文件大小' },
                  ]}
                />
              </Col>
              <Col xs={24} sm={3} md={2}>
                <Button
                  type="primary"
                  onClick={() => loadMovies({ page: 1 })}
                  className={`island-btn-primary${isMobile ? ' btn-block' : ''}`}
                >
                  搜索
                </Button>
              </Col>
            </Row>

            {/* 标签芯片栏 */}
            {allTags.length > 0 && (
              <div className="tag-bar">
                <span className="tag-bar-label">标签：</span>
                {(showAllTags ? allTags : allTags.slice(0, isMobile ? 8 : 20)).map((t) => {
                  const active = tagFilter.includes(t.name);
                  return (
                    <Tag
                      key={t.name}
                      className={`tag-chip${active ? ' active' : ''}`}
                      onClick={() => {
                        setTagFilter((prev) =>
                          prev.includes(t.name)
                            ? prev.filter((x) => x !== t.name)
                            : [...prev, t.name]
                        );
                        setPage(1);
                      }}
                    >
                      {t.name}
                      <span className="tag-chip-count">{t.count}</span>
                    </Tag>
                  );
                })}
                {allTags.length > (isMobile ? 8 : 20) && (
                  <Button
                    type="link"
                    size="small"
                    className="tag-bar-btn expand"
                    onClick={() => setShowAllTags(!showAllTags)}
                  >
                    {showAllTags ? '收起' : `+${allTags.length - (isMobile ? 8 : 20)}`}
                  </Button>
                )}
                {tagFilter.length > 0 && (
                  <Button
                    type="link"
                    size="small"
                    className="tag-bar-btn clear"
                    onClick={() => { setTagFilter([]); setPage(1); }}
                  >
                    {isMobile ? '清除' : '清除筛选'}
                  </Button>
                )}
              </div>
            )}
          </Card>

          <Card className="island-card" styles={{ body: { padding: 0 } }}>
            <Table
              dataSource={movies}
              columns={columns}
              rowKey="movie_id"
              loading={loading}
              size="middle"
              scroll={{ x: 1400 }}
              rowSelection={{
                selectedRowKeys: selectedIds,
                onChange: (keys) => setSelectedIds(keys as string[]),
              }}
              pagination={{
                current: page,
                total,
                pageSize: 50,
                onChange: (p) => loadMovies({ page: p }),
                showTotal: (t) => `共 ${t} 部影片`,
                showSizeChanger: false,
              }}
              style={{ borderRadius: 16 }}
            />
          </Card>

          <BatchActionsBar
            resource="movies"
            selectedIds={selectedIds}
            onClear={() => setSelectedIds([])}
            onComplete={() => { setSelectedIds([]); loadMovies(); }}
            availableTags={allTags}
          />
        </Col>
      </Row>

      {/* 标签编辑弹窗 */}
      <Modal
        title={`编辑标签 - ${tagEditMovie?.movie_name || ''}`}
        open={tagEditVisible}
        onOk={handleSaveTags}
        onCancel={() => setTagEditVisible(false)}
        okText="保存"
        cancelText="取消"
        width={500}
      >
        <TagSelector
          value={tagEditValue}
          onChange={setTagEditValue}
          availableTags={allTags}
          placeholder="输入自定义标签后按 Enter 添加"
        />
      </Modal>

      {/* 演员详情抽屉 */}
      <ActressDetail
        name={selectedActress}
        open={actressDrawerOpen}
        onClose={() => setActressDrawerOpen(false)}
      />

      {/* 快速评分 */}
      <QuickRate
        open={quickRateOpen}
        onClose={() => setQuickRateOpen(false)}
        onRated={handleRated}
      />
    </div>
  );
};

export default MovieList;
