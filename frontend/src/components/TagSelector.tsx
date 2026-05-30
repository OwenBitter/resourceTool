import React, { useState } from 'react';
import { Tag, Input, Button } from 'antd';

interface TagUsageItem {
  name: string;
  count: number;
}

interface TagSelectorProps {
  value: string;
  onChange: (value: string) => void;
  availableTags: TagUsageItem[];
  placeholder?: string;
}

const MAX_PREDEFINED = 50;

const TagSelector: React.FC<TagSelectorProps> = ({
  value,
  onChange,
  availableTags,
  placeholder = '输入新标签后按 Enter 添加',
}) => {
  const [inputValue, setInputValue] = useState('');
  const [showAll, setShowAll] = useState(false);

  const currentTags: string[] = value
    ? value.split(',').map((t) => t.trim()).filter(Boolean)
    : [];

  const toggleTag = (tag: string) => {
    const exists = currentTags.includes(tag);
    const next = exists
      ? currentTags.filter((t) => t !== tag)
      : [...currentTags, tag];
    onChange(next.join(','));
  };

  const handleInputConfirm = () => {
    const trimmed = inputValue.trim();
    if (!trimmed) return;
    // 支持逗号分隔一次输入多个
    const parts = trimmed.split(',').map((t) => t.trim()).filter(Boolean);
    const next = [...currentTags];
    for (const p of parts) {
      if (!next.includes(p)) next.push(p);
    }
    onChange(next.join(','));
    setInputValue('');
  };

  const predefinedDisplay = showAll
    ? availableTags
    : availableTags.slice(0, MAX_PREDEFINED);
  const hasMore = availableTags.length > MAX_PREDEFINED;

  return (
    <div>
      {/* 已选标签 */}
      {currentTags.length > 0 && (
        <div className="tag-selector-section">
          <div className="tag-selector-label">
            已选标签 <span className="tag-selector-label-count">({currentTags.length})</span>
          </div>
          <div className="tag-selector-chips">
            {currentTags.map((t) => (
              <Tag
                key={t}
                closable
                onClose={() => toggleTag(t)}
                className="tag-selector-chip selected"
              >
                {t}
              </Tag>
            ))}
          </div>
        </div>
      )}

      {/* 预定义标签 */}
      {availableTags.length > 0 && (
        <div className="tag-selector-section">
          <div className="tag-selector-label">
            预定义标签 <span className="tag-selector-label-count">({availableTags.length})</span>
          </div>
          <div className="tag-selector-chips">
            {predefinedDisplay.map((t) => {
              const selected = currentTags.includes(t.name);
              return (
                <Tag
                  key={t.name}
                  className={`tag-selector-chip${selected ? ' selected' : ''}`}
                  onClick={() => toggleTag(t.name)}
                >
                  {t.name}
                  <span className="tag-chip-count">{t.count}</span>
                </Tag>
              );
            })}
            {hasMore && (
              <Button
                type="link"
                size="small"
                className="tag-bar-btn expand"
                onClick={() => setShowAll(!showAll)}
              >
                {showAll ? '收起' : `+${availableTags.length - MAX_PREDEFINED}`}
              </Button>
            )}
          </div>
        </div>
      )}

      {/* 自定义输入 */}
      <div className="tag-selector-section">
        <Input
          size="small"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onPressEnter={handleInputConfirm}
          onBlur={handleInputConfirm}
          placeholder={placeholder}
          style={{ borderRadius: 10, maxWidth: 320 }}
        />
      </div>
    </div>
  );
};

export default TagSelector;
