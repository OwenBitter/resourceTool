import React, { useEffect, useState } from 'react';
import { Input, Spin, Badge } from 'antd';
import { SearchOutlined, UserOutlined } from '@ant-design/icons';
import { fetchActors } from '../api';
import type { ActorItem } from '../api';

interface ActorSidebarProps {
  selectedActor: string;
  onSelect: (actor: string) => void;
}

const ActorSidebar: React.FC<ActorSidebarProps> = ({ selectedActor, onSelect }) => {
  const [actors, setActors] = useState<ActorItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  useEffect(() => {
    fetchActors()
      .then(setActors)
      .finally(() => setLoading(false));
  }, []);

  const filtered = search
    ? actors.filter((a) => a.name.toLowerCase().includes(search.toLowerCase()))
    : actors;

  return (
    <div style={{
      width: '100%',
      background: '#faf8f5',
      borderRadius: 16,
      padding: '12px 0',
      border: '1px solid #e8e0d8',
      maxHeight: 'calc(100vh - 200px)',
      display: 'flex',
      flexDirection: 'column',
    }}>
      <div style={{ padding: '0 12px 8px' }}>
        <Input
          size="small"
          placeholder="搜索演员..."
          prefix={<SearchOutlined style={{ fontSize: 12 }} />}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="actor-search-input"
          allowClear
        />
      </div>
      <div style={{ flex: 1, overflow: 'auto' }}>
        {loading ? (
          <div style={{ textAlign: 'center', padding: 20 }}><Spin size="small" /></div>
        ) : (
          <>
            <div
              onClick={() => onSelect('')}
              style={{
                padding: '6px 16px',
                cursor: 'pointer',
                fontSize: 13,
                fontWeight: selectedActor === '' ? 700 : 400,
                color: selectedActor === '' ? '#19c8b9' : '#5a4a3a',
                background: selectedActor === '' ? '#e8f8f5' : 'transparent',
                borderLeft: selectedActor === '' ? '3px solid #19c8b9' : '3px solid transparent',
              }}
            >
              全部演员
            </div>
            {filtered.map((actor) => (
              <div
                key={actor.name}
                onClick={() => onSelect(actor.name)}
                style={{
                  padding: '6px 16px',
                  cursor: 'pointer',
                  fontSize: 13,
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  fontWeight: selectedActor === actor.name ? 700 : 400,
                  color: selectedActor === actor.name ? '#19c8b9' : '#5a4a3a',
                  background: selectedActor === actor.name ? '#e8f8f5' : 'transparent',
                  borderLeft: selectedActor === actor.name ? '3px solid #19c8b9' : '3px solid transparent',
                  transition: 'all 0.15s',
                }}
                onMouseEnter={(e) => {
                  if (selectedActor !== actor.name) {
                    (e.currentTarget as HTMLElement).style.background = '#f0ece6';
                  }
                }}
                onMouseLeave={(e) => {
                  if (selectedActor !== actor.name) {
                    (e.currentTarget as HTMLElement).style.background = 'transparent';
                  }
                }}
              >
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', flex: 1 }}>
                  <UserOutlined style={{ fontSize: 11, marginRight: 6, color: '#aaa' }} />
                  {actor.name}
                </span>
                <Badge
                  count={actor.count}
                  style={{
                    backgroundColor: selectedActor === actor.name ? '#19c8b9' : '#d9d0c8',
                    fontSize: 10,
                    fontWeight: 600,
                    minWidth: 18,
                    height: 16,
                    lineHeight: '16px',
                    padding: '0 4px',
                  }}
                  overflowCount={9999}
                />
              </div>
            ))}
          </>
        )}
      </div>
    </div>
  );
};

export default ActorSidebar;
