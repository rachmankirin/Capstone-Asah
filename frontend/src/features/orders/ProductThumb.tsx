import { useState } from 'react';
import { Image as ImageIcon } from 'lucide-react';

export default function ProductThumb({ src, alt, className = '' }: {
  src?: string | null;
  alt: string;
  className?: string;
}) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const failed = Boolean(src) && failedSrc === src;

  if (!src || failed) {
    return (
      <div
        className={`flex items-center justify-center bg-gray-100 text-gray-400 ${className}`}
        aria-hidden="true"
      >
        <ImageIcon size={20} />
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      decoding="async"
      onError={() => setFailedSrc(src)}
      className={`bg-gray-100 object-cover ${className}`}
    />
  );
}
