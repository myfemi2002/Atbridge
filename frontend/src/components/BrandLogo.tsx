import React from 'react';

interface BrandLogoProps {
  className?: string;
  imageClassName?: string;
  compact?: boolean;
  darkSurface?: boolean;
  symbolOnly?: boolean;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({ className = '', imageClassName = '', compact = false, darkSurface = false, symbolOnly = false }) => (
  <span className={`inline-flex items-center ${darkSurface ? 'rounded-md bg-white px-2 py-1' : ''} ${className}`}>
    <img
      src={symbolOnly ? '/brand/atbridge-symbol-transparent.png' : '/brand/atbridge-logo-horizontal.webp'}
      alt={symbolOnly ? 'Atbridge' : 'Atbridge Technologies Limited'}
      className={`${symbolOnly ? (compact ? 'h-8 w-8' : 'h-10 w-10') : (compact ? 'h-8' : 'h-10')} w-auto max-w-[260px] object-contain ${imageClassName}`}
    />
  </span>
);
