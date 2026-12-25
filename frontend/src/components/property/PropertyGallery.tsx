import React, { useEffect, useMemo, useRef, useState } from 'react';
import { PropertyMedia } from '../../lib/api';

type Props = { media: PropertyMedia[]; title: string };

const label = (value: string) => value.replace(/_/g, ' ').replace(/\b\w/g, (character) => character.toUpperCase());

export const PropertyGallery: React.FC<Props> = ({ media, title }) => {
  const usable = useMemo(() => media.filter((item) => item.is_enabled !== false), [media]);
  const rotation = useMemo(() => usable.filter((item) => item.media_type === 'rotation').sort((a, b) => a.sort_order - b.sort_order), [usable]);
  const panoramas = useMemo(() => usable.filter((item) => item.media_type === 'panorama'), [usable]);
  const [active, setActive] = useState(0);
  const [fullscreen, setFullscreen] = useState(false);
  const [rotating, setRotating] = useState(false);
  const [panorama, setPanorama] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [offset, setOffset] = useState(50);
  const [broken, setBroken] = useState(false);
  const dragStart = useRef<number | null>(null);
  const item = usable[active];

  useEffect(() => {
    if (!rotating || rotation.length < 2) return undefined;
    const timer = window.setInterval(() => {
      const next = rotation[(rotation.findIndex((entry) => entry.id === usable[active]?.id) + 1) % rotation.length];
      const index = usable.findIndex((entry) => entry.id === next?.id);
      if (index >= 0) setActive(index);
    }, 1200);
    return () => window.clearInterval(timer);
  }, [active, rotating, rotation, usable]);

  useEffect(() => { setBroken(false); setZoom(1); }, [active, panorama]);

  if (!item) return <div className="rounded border p-8 text-center text-sm opacity-70">No property media has been published yet.</div>;

  const show = (index: number) => { setPanorama(false); setActive((index + usable.length) % usable.length); };
  const previous = () => show(active - 1);
  const next = () => show(active + 1);
  const rotationIndex = rotation.findIndex((entry) => entry.id === item.id);
  const rotationStep = (step: number) => {
    if (!rotation.length) return;
    const nextItem = rotation[(Math.max(0, rotationIndex) + step + rotation.length) % rotation.length];
    const index = usable.findIndex((entry) => entry.id === nextItem.id);
    if (index >= 0) setActive(index);
  };
  const onPointerDown = (event: React.PointerEvent<HTMLDivElement>) => { if (!panorama) return; dragStart.current = event.clientX; event.currentTarget.setPointerCapture(event.pointerId); };
  const onPointerMove = (event: React.PointerEvent<HTMLDivElement>) => { if (dragStart.current === null) return; const delta = event.clientX - dragStart.current; dragStart.current = event.clientX; setOffset((value) => Math.max(0, Math.min(100, value - delta / 5))); };
  const onPointerUp = () => { dragStart.current = null; };
  const main = <div className={`relative overflow-hidden rounded-xl bg-slate-100 dark:bg-slate-900 ${panorama ? 'cursor-grab touch-none' : ''}`} onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onPointerCancel={onPointerUp}>
    {!broken && item.media_type === 'video' ? <video src={item.url} controls className="h-[360px] w-full object-cover" aria-label={item.alt_text || title} /> : !broken ? <img src={item.url} alt={item.alt_text || item.title || title} loading="lazy" className="h-[360px] w-full object-cover transition-transform" style={{ transform: `scale(${zoom})`, objectPosition: panorama ? `${offset}% 50%` : 'center' }} onError={() => setBroken(true)} /> : <div className="flex h-[360px] items-center justify-center p-8 text-center text-sm opacity-70">This property image is temporarily unavailable.</div>}
    <div className="absolute left-3 top-3 rounded-full bg-slate-950/70 px-3 py-1 text-xs font-semibold text-white">{panorama ? '360° panorama' : label(item.category || item.media_type)}</div>
    <div className="absolute bottom-3 right-3 flex gap-2"><button type="button" onClick={() => setZoom((value) => Math.min(2, value + 0.25))} className="rounded bg-slate-950/70 px-3 py-1 text-sm text-white" aria-label="Zoom in">+</button><button type="button" onClick={() => setZoom((value) => Math.max(1, value - 0.25))} className="rounded bg-slate-950/70 px-3 py-1 text-sm text-white" aria-label="Zoom out">−</button><button type="button" onClick={() => setFullscreen(true)} className="rounded bg-slate-950/70 px-3 py-1 text-sm text-white">Full screen</button></div>
  </div>;

  return <section className="flex flex-col gap-3" aria-label={`${title} gallery`}>
    {main}
    <div className="flex items-center justify-between gap-3 text-sm"><div><strong>{item.title || title}</strong><span className="ml-2 opacity-60">{active + 1} / {usable.length}</span>{item.caption && <p className="mt-1 opacity-70">{item.caption}</p>}</div><div className="flex gap-2"><button type="button" onClick={previous} className="rounded border px-3 py-1.5" aria-label="Previous image">←</button><button type="button" onClick={next} className="rounded border px-3 py-1.5" aria-label="Next image">→</button></div></div>
    <div className="flex gap-2 overflow-x-auto pb-1">{usable.map((entry, index) => <button type="button" key={entry.id} onClick={() => show(index)} className={`h-16 w-20 shrink-0 overflow-hidden rounded border-2 ${active === index ? 'border-emerald-700' : 'border-transparent'}`} aria-label={`View ${entry.title || label(entry.category)}`}>{entry.media_type === 'video' ? <span className="flex h-full items-center justify-center bg-slate-800 text-xs text-white">Video</span> : <img src={entry.url} alt="" loading="lazy" className="h-full w-full object-cover" />}</button>)}</div>
    <div className="flex flex-wrap gap-2">{rotation.length >= 2 && <><button type="button" onClick={() => rotationStep(-1)} className="rounded border px-3 py-1.5 text-sm">Rotate left</button><button type="button" onClick={() => setRotating((value) => !value)} className="rounded border px-3 py-1.5 text-sm">{rotating ? 'Pause rotation' : 'Auto rotate'}</button><button type="button" onClick={() => rotationStep(1)} className="rounded border px-3 py-1.5 text-sm">Rotate right</button></>}{panoramas.length > 0 && <button type="button" onClick={() => { const index = usable.findIndex((entry) => entry.id === panoramas[0].id); if (index >= 0) setActive(index); setPanorama(true); }} className="rounded bg-emerald-800 px-3 py-1.5 text-sm font-semibold text-white">View panorama preview</button>}</div>
    {fullscreen && <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/95 p-4" role="dialog" aria-modal="true"><div className="w-full max-w-5xl">{main}<button type="button" onClick={() => setFullscreen(false)} className="mt-3 rounded border border-white/30 px-4 py-2 text-sm text-white">Close</button></div></div>}
  </section>;
};
