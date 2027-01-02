import React, { useEffect, useRef, useState } from 'react';

type Props = { label: string; onCapture: (file: File) => Promise<void> | void; disabled?: boolean };

export const IdentityCameraCapture: React.FC<Props> = ({ label, onCapture, disabled = false }) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => () => streamRef.current?.getTracks().forEach((track) => track.stop()), []);

  const start = async () => {
    setError('');
    if (!navigator.mediaDevices?.getUserMedia) { setError('Camera capture is not available in this browser.'); return; }
    try {
      streamRef.current = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false });
      if (videoRef.current) { videoRef.current.srcObject = streamRef.current; await videoRef.current.play(); }
      setOpen(true);
    } catch { setError('Camera permission was not granted. Use the camera action and allow access to continue.'); }
  };

  const capture = () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) { setError('The camera is not ready yet.'); return; }
    const canvas = document.createElement('canvas'); canvas.width = video.videoWidth; canvas.height = video.videoHeight;
    canvas.getContext('2d')?.drawImage(video, 0, 0);
    canvas.toBlob((blob) => {
      if (!blob) { setError('Unable to capture this image.'); return; }
      const next = new File([blob], `${label.toLowerCase().replace(/\s+/g, '-')}.jpg`, { type: 'image/jpeg' });
      setFile(next); setPreview(URL.createObjectURL(blob)); setOpen(false); streamRef.current?.getTracks().forEach((track) => track.stop()); streamRef.current = null;
    }, 'image/jpeg', 0.9);
  };

  const confirm = async () => { if (!file) return; await onCapture(file); setFile(null); if (preview) URL.revokeObjectURL(preview); setPreview(null); };

  return <div className="rounded border p-3">
    <div className="flex items-center justify-between gap-2"><span className="text-sm font-semibold">{label}</span><button type="button" disabled={disabled} onClick={() => void start()} className="rounded bg-emerald-800 px-3 py-2 text-xs font-semibold text-white disabled:opacity-50">Capture Using Camera</button></div>
    {open && <div className="mt-3"><video ref={videoRef} playsInline muted className="w-full rounded bg-black" aria-label={`${label} live camera`} /><button type="button" onClick={capture} className="mt-2 rounded bg-emerald-800 px-3 py-2 text-xs font-semibold text-white">Take photo</button></div>}
    {preview && <div className="mt-3"><img src={preview} alt={`${label} preview`} className="max-h-48 w-full rounded object-contain" /><div className="mt-2 flex gap-2"><button type="button" onClick={() => { setFile(null); URL.revokeObjectURL(preview); setPreview(null); }} className="rounded border px-3 py-2 text-xs">Retake Photo</button><button type="button" disabled={disabled} onClick={() => void confirm()} className="rounded bg-emerald-800 px-3 py-2 text-xs font-semibold text-white disabled:opacity-50">Confirm photo</button></div></div>}
    {error && <p className="mt-2 text-xs text-red-700" role="alert">{error}</p>}
    <p className="mt-2 text-xs text-slate-500">The image is captured in this browser session. No microphone or file picker is used.</p>
  </div>;
};
