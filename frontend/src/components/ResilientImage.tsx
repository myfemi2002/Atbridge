import React, { useState } from 'react';

interface ResilientImageProps {
  src: string;
  alt: string;
  className?: string;
  fallbackTitle?: string;
  fallbackIcon?: string;
}

export const ResilientImage: React.FC<ResilientImageProps> = ({
  src,
  alt,
  className = '',
  fallbackTitle = 'Atbridge Technologies Limited visual',
  fallbackIcon = 'account_balance',
}) => {
  const [failed, setFailed] = useState(false);

  if (failed) {
    return (
      <div
        role="img"
        aria-label={alt}
        className={`flex flex-col items-center justify-center gap-2 bg-gradient-to-br from-deep-emerald via-primary-30 to-primary-20 text-light-on-primary dark:text-dark-on-primary p-4 text-center ${className}`}
      >
        <span className="material-symbols-outlined text-[32px] text-premium-gold" aria-hidden="true">
          {fallbackIcon}
        </span>
        <span className="font-label text-label-sm text-primary-90">{fallbackTitle}</span>
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={alt}
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
      className={className}
    />
  );
};
