import React, { useEffect, useState } from 'react';
import { Row, Col, Card, Statistic, Spin, Tag, Progress } from 'antd';
import { BookOutlined, PictureOutlined, TagsOutlined, PlaySquareOutlined, StarOutlined, CalendarOutlined } from '@ant-design/icons';
import { fetchOverview, fetchMovieStats } from '../api';

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<any>(null);
  const [movieStats, setMovieStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetchOverview().catch(() => null),
      fetchMovieStats().catch(() => null),
    ]).then(([s, ms]) => {
      setStats(s);
      setMovieStats(ms);
    }).finally(() => setLoading(false));
  }, []);

  if (loading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />;

  const bookTotal = stats?.books?.total ?? 0;
  const imageTotal = stats?.images?.total ?? 0;
  const movieTotal = stats?.movies?.total ?? 0;
  const bookTypes = stats?.books?.file_types ?? {};

  const total = movieStats?.total ?? 0;
  const rated = movieStats?.rated ?? 0;
  const unrated = movieStats?.unrated ?? 0;
  const topTags = (movieStats?.top_tags ?? {}) as Record<string, number>;
  const yearDist = (movieStats?.year_distribution ?? {}) as Record<string, number>;
  const statusDist = (movieStats?.status ?? {}) as Record<string, number>;

  return (
    <div>
      <h1 className="page-title">仪表盘</h1>

      {/* 资源概览 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={8}>
          <Card className="island-card" hoverable>
            <Statistic title="图书总数" value={bookTotal} prefix={<BookOutlined style={{ color: '#19c8b9' }} />} valueStyle={{ color: '#5a4a3a', fontWeight: 700 }} />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="island-card" hoverable>
            <Statistic title="图片总数" value={imageTotal} prefix={<PictureOutlined style={{ color: '#f5a623' }} />} valueStyle={{ color: '#5a4a3a', fontWeight: 700 }} />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="island-card" hoverable>
            <Statistic title="影片总数" value={movieTotal} prefix={<PlaySquareOutlined style={{ color: '#7bc67e' }} />} valueStyle={{ color: '#5a4a3a', fontWeight: 700 }} />
          </Card>
        </Col>
      </Row>

      {/* 电影统计 */}
      {movieStats && (
        <>
          <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
            <Col xs={12} sm={6}>
              <Card className="island-card" hoverable>
                <Statistic title="总影片" value={total} prefix={<PlaySquareOutlined style={{ color: '#7bc67e' }} />} valueStyle={{ color: '#5a4a3a', fontWeight: 700 }} />
              </Card>
            </Col>
            <Col xs={12} sm={6}>
              <Card className="island-card" hoverable>
                <Statistic title="已评分" value={rated} prefix={<StarOutlined style={{ color: '#f5a623' }} />} suffix={`/ ${total}`} valueStyle={{ color: '#5a4a3a', fontWeight: 700 }} />
              </Card>
            </Col>
            <Col xs={12} sm={6}>
              <Card className="island-card" hoverable>
                <Statistic title="待评分" value={unrated} prefix={<StarOutlined style={{ color: '#ff4d4f' }} />} valueStyle={{ color: '#5a4a3a', fontWeight: 700 }} />
              </Card>
            </Col>
            <Col xs={12} sm={6}>
              <Card className="island-card" hoverable>
                <Statistic title="分类数" value={Object.keys(statusDist).length} prefix={<TagsOutlined style={{ color: '#19c8b9' }} />} valueStyle={{ color: '#5a4a3a', fontWeight: 700 }} />
              </Card>
            </Col>
          </Row>

          <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
            {/* 状态分布 */}
            <Col xs={24} md={8}>
              <Card className="island-card" title={<span style={{ fontWeight: 700 }}>状态分布</span>}>
                {Object.entries(statusDist).map(([k, v]) => (
                  <div key={k} style={{ marginBottom: 12 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                      <Tag color={k === 'classified' ? 'success' : k === 'new' ? 'processing' : 'blue'}>{k}</Tag>
                      <span style={{ color: '#8a7a6a' }}>{v}</span>
                    </div>
                    <Progress percent={Math.round(Number(v) / total * 100)} showInfo={false} strokeColor="#19c8b9" size="small" />
                  </div>
                ))}
              </Card>
            </Col>

            {/* 年份分布（最近10年） */}
            <Col xs={24} md={8}>
              <Card className="island-card" title={<span style={{ fontWeight: 700 }}><CalendarOutlined /> 年份分布</span>}>
                {Object.entries(yearDist).slice(-10).reverse().map(([year, count]) => (
                  <div key={year} style={{ marginBottom: 8, display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span style={{ minWidth: 42, fontSize: 12, color: '#8a7a6a' }}>{year}</span>
                    <div style={{ flex: 1, height: 16, background: '#f0ece6', borderRadius: 8, overflow: 'hidden' }}>
                      <div style={{ width: `${Math.round(Number(count) / Math.max(...Object.values(yearDist).map(Number)) * 100)}%`, height: '100%', background: 'linear-gradient(90deg, #19c8b9, #7bc67e)', borderRadius: 8 }} />
                    </div>
                    <span style={{ fontSize: 12, color: '#5a4a3a', minWidth: 30, textAlign: 'right' }}>{count}</span>
                  </div>
                ))}
              </Card>
            </Col>

            {/* 热门标签 */}
            <Col xs={24} md={8}>
              <Card className="island-card" title={<span style={{ fontWeight: 700 }}>热门标签 Top 15</span>}>
                {Object.entries(topTags).slice(0, 15).map(([tag, count]) => (
                  <div key={tag} style={{ marginBottom: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
                    <Tag style={{ borderRadius: 6, fontSize: 11 }}>{tag}</Tag>
                    <div style={{ flex: 1, height: 12, background: '#f0ece6', borderRadius: 6, overflow: 'hidden' }}>
                      <div style={{ width: `${Math.round(Number(count) / Math.max(...Object.values(topTags).map(Number)) * 100)}%`, height: '100%', background: 'linear-gradient(90deg, #19c8b9, #7bc67e)', borderRadius: 6 }} />
                    </div>
                    <span style={{ fontSize: 11, color: '#8a7a6a', minWidth: 24, textAlign: 'right' }}>{count}</span>
                  </div>
                ))}
              </Card>
            </Col>
          </Row>
        </>
      )}

      {/* 图书格式分布 */}
      {Object.keys(bookTypes).length > 0 && (
        <Card className="island-card" style={{ marginTop: 24 }}>
          <h3 style={{ marginBottom: 16, color: '#5a4a3a' }}>图书格式分布</h3>
          <Row gutter={[12, 12]}>
            {Object.entries(bookTypes).map(([fmt, count]) => (
              <Col key={fmt}>
                <Card size="small" style={{ borderRadius: 12, textAlign: 'center' }}>
                  <div style={{ fontWeight: 700, color: '#19c8b9' }}>{fmt}</div>
                  <div style={{ color: '#8a7a6a' }}>{String(count)} 本</div>
                </Card>
              </Col>
            ))}
          </Row>
        </Card>
      )}
    </div>
  );
};

export default Dashboard;
