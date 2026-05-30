import React, { useEffect, useState } from 'react';
import { Row, Col, Card, Statistic, Spin } from 'antd';
import { BookOutlined, PictureOutlined, TagsOutlined, PlaySquareOutlined } from '@ant-design/icons';
import { fetchOverview } from '../api';
import type { OverviewStats } from '../types';

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<OverviewStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchOverview()
      .then(setStats)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />;

  const bookTotal = stats?.books?.total ?? 0;
  const imageTotal = stats?.images?.total ?? 0;
  const movieTotal = stats?.movies?.total ?? 0;
  const bookTypes = stats?.books?.file_types ?? {};

  return (
    <div>
      <h1 className="page-title">仪表盘</h1>
      <Row gutter={[24, 24]}>
        <Col xs={24} sm={8}>
          <Card className="island-card" hoverable>
            <Statistic
              title="图书总数"
              value={bookTotal}
              prefix={<BookOutlined style={{ color: '#19c8b9' }} />}
              valueStyle={{ color: '#5a4a3a', fontWeight: 700 }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="island-card" hoverable>
            <Statistic
              title="图片总数"
              value={imageTotal}
              prefix={<PictureOutlined style={{ color: '#f5a623' }} />}
              valueStyle={{ color: '#5a4a3a', fontWeight: 700 }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="island-card" hoverable>
            <Statistic
              title="影片总数"
              value={movieTotal}
              prefix={<PlaySquareOutlined style={{ color: '#7bc67e' }} />}
              valueStyle={{ color: '#5a4a3a', fontWeight: 700 }}
            />
          </Card>
        </Col>
      </Row>
      {Object.keys(bookTypes).length > 0 && (
        <Card className="island-card" style={{ marginTop: 24 }}>
          <h3 style={{ marginBottom: 16, color: '#5a4a3a' }}>图书格式分布</h3>
          <Row gutter={[12, 12]}>
            {Object.entries(bookTypes).map(([fmt, count]) => (
              <Col key={fmt}>
                <Card size="small" style={{ borderRadius: 12, textAlign: 'center' }}>
                  <div style={{ fontWeight: 700, color: '#19c8b9' }}>{fmt}</div>
                  <div style={{ color: '#8a7a6a' }}>{count} 本</div>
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
