import React, { useState, useEffect, useCallback } from 'react';
import { Modal, Rate, Button, message, Spin, Typography, Space, Tag, Image } from 'antd';
import { StarOutlined, CloseOutlined, PlaySquareOutlined } from '@ant-design/icons';
import { fetchQuickRateMovie, updateMovie, playMovie } from '../api';
import type { Movie } from '../types';

const { Text } = Typography;

interface QuickRateProps {
  open: boolean;
  onClose: () => void;
  onRated: () => void;
}

const QuickRate: React.FC<QuickRateProps> = ({ open, onClose, onRated }) => {
  const [movie, setMovie] = useState<Movie | null>(null);
  const [loading, setLoading] = useState(false);
  const [rating, setRating] = useState<number>(0);
  const [totalRated, setTotalRated] = useState(0);

  const loadMovie = useCallback(async () => {
    setLoading(true);
    setRating(0);
    try {
      const m = await fetchQuickRateMovie();
      setMovie(m);
    } catch {
      setMovie(null);
      message.info('所有影片已评分完毕！');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open) {
      loadMovie();
    }
  }, [open, loadMovie]);

  const handleRate = async (value: number) => {
    if (!movie) return;
    setRating(value);
    try {
      await updateMovie(movie.movie_id, { rating: value });
      setTotalRated((prev) => prev + 1);
      message.success(`评分 ${value}/5`);
      // 自动加载下一部
      setTimeout(() => loadMovie(), 400);
    } catch {
      message.error('评分失败');
    }
  };

  const handleSkip = () => {
    loadMovie();
  };

  const handlePlay = async () => {
    if (!movie) return;
    try {
      await playMovie(movie.movie_id);
    } catch {
      message.error('无法播放');
    }
  };

  const handleClose = () => {
    if (totalRated > 0) {
      onRated();
    }
    onClose();
  };

  return (
    <Modal
      title={
        <span>
          <StarOutlined style={{ color: '#f5a623', marginRight: 8 }} />
          快速评分
          {totalRated > 0 && (
            <Text style={{ fontSize: 12, color: '#aaa', marginLeft: 8 }}>
              (已评 {totalRated} 部)
            </Text>
          )}
        </span>
      }
      open={open}
      onCancel={handleClose}
      footer={null}
      width={400}
      destroyOnClose
    >
      {loading ? (
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Spin />
          <div style={{ marginTop: 12, color: '#aaa' }}>加载中...</div>
        </div>
      ) : movie ? (
        <div style={{ textAlign: 'center', padding: '16px 0' }}>
          {/* 封面 */}
          {movie.cover_url && (
            <Image
              src={movie.cover_url}
              alt={movie.movie_name}
              width={160}
              style={{ borderRadius: 12, marginBottom: 12 }}
              preview={false}
              fallback="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTYwIiBoZWlnaHQ9IjIyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTYwIiBoZWlnaHQ9IjIyNCIgZmlsbD0iI2VlZSIvPjx0ZXh0IHg9IjUwJSIgeT0iNTAlIiBkb21pbmFudC1iYXNlbGluZT0ibWlkZGxlIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmaWxsPSIjYWFhIiBmb250LXNpemU9IjE0Ij7nmbvlvZXov5TlmZo8L3RleHQ+PC9zdmc+"
            />
          )}

          {/* 影片信息 */}
          <div style={{ fontWeight: 700, fontSize: 18, color: '#5a4a3a', marginBottom: 4 }}>
            {movie.movie_name || movie.file_name}
          </div>
          {movie.actor && (
            <Tag style={{ borderRadius: 8, fontSize: 12, marginBottom: 8 }}>{movie.actor}</Tag>
          )}
          <div style={{ color: '#8a7a6a', fontSize: 13, marginBottom: 16 }}>
            {movie.file_size} {movie.release_year ? `· ${movie.release_year}` : ''}
          </div>

          {/* 评分按钮 */}
          <div style={{ marginBottom: 8 }}>
            <Text style={{ display: 'block', marginBottom: 8, color: '#5a4a3a', fontWeight: 600 }}>
              评分 (点击星星或按键盘 1-5)
            </Text>
            <Rate
              value={0}
              count={5}
              onChange={handleRate}
              style={{ fontSize: 36 }}
            />
          </div>
          {rating > 0 && (
            <Text style={{ color: '#19c8b9', fontSize: 14 }}>
              已评 {rating}/5
            </Text>
          )}

          {/* 操作按钮 */}
          <Space style={{ marginTop: 16 }}>
            <Button icon={<PlaySquareOutlined />} onClick={handlePlay} style={{ borderRadius: 14 }} size="small">
              播放
            </Button>
            <Button icon={<CloseOutlined />} onClick={handleSkip} style={{ borderRadius: 14 }} size="small">
              跳过
            </Button>
          </Space>
        </div>
      ) : (
        <div style={{ textAlign: 'center', padding: '40px 0', color: '#aaa' }}>
          🎉 所有影片已评分完毕！
        </div>
      )}
    </Modal>
  );
};

export default QuickRate;
