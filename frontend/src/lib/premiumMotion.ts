import { RefObject } from 'react';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

gsap.registerPlugin(useGSAP, ScrollTrigger);

type MotionRoot = RefObject<HTMLElement | null>;

const reducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export function usePremiumHomeAnimations(root: MotionRoot) {
  useGSAP(
    () => {
      const scope = root.current;
      if (!scope || reducedMotion()) return;

      const q = <T extends Element>(selector: string) =>
        gsap.utils.toArray<T>(selector, scope);

      const intro = gsap.timeline({ defaults: { ease: 'power3.out' } });
      intro
        .from(q('[data-animate="hero-badge"]'), { y: 12, autoAlpha: 0, duration: 0.45 })
        .from(q('[data-animate="hero-heading"]'), { y: 28, autoAlpha: 0, duration: 0.72 }, '-=0.18')
        .from(q('[data-animate="hero-description"]'), { y: 18, autoAlpha: 0, duration: 0.55 }, '-=0.36')
        .from(q('[data-animate="hero-actions"] > *'), { y: 14, autoAlpha: 0, duration: 0.42, stagger: 0.08 }, '-=0.28')
        .from(q('[data-animate="hero-stats"] > *'), { y: 12, autoAlpha: 0, duration: 0.38, stagger: 0.08 }, '-=0.2')
        .from(q('[data-animate="financial-panel"]'), { x: 30, autoAlpha: 0, duration: 0.8 }, '-=0.55');

      q<HTMLElement>('[data-count]').forEach((element) => {
        const target = Number(element.dataset.count ?? 0);
        const value = { current: 0 };
        const prefix = element.dataset.countPrefix ?? '';
        const suffix = element.dataset.countSuffix ?? '';
        gsap.to(value, {
          current: target,
          duration: 1.15,
          delay: 0.45,
          ease: 'power2.out',
          onUpdate: () => {
            element.textContent = `${prefix}${Math.round(value.current).toLocaleString('en-NG')}${suffix}`;
          },
        });
      });

      q<SVGPathElement>('[data-animate="growth-path"]').forEach((path) => {
        const length = path.getTotalLength();
        gsap.set(path, { strokeDasharray: length, strokeDashoffset: length });
        gsap.to(path, { strokeDashoffset: 0, duration: 1.35, delay: 0.7, ease: 'power2.out' });
      });

      q<HTMLElement>('[data-animate="floating-icon"]').forEach((icon, index) => {
        gsap.to(icon, {
          y: index % 2 ? -5 : 5,
          duration: 2.8 + index * 0.35,
          repeat: -1,
          yoyo: true,
          ease: 'sine.inOut',
          delay: index * 0.25,
        });
      });

      const scrollGroups = [
        ['[data-animate="services-heading"]', '[data-animate="service-card"]'],
        ['[data-animate="dashboard-copy"]', '[data-animate="dashboard-panel"]'],
        ['[data-animate="how-heading"]', '[data-animate="how-card"]'],
        ['[data-animate="public-section-heading"]', '[data-animate="property-card"]'],
      ];

      scrollGroups.forEach(([headingSelector, itemsSelector]) => {
        q<HTMLElement>(headingSelector).forEach((heading) => {
          gsap.from(heading, {
            y: 24,
            autoAlpha: 0,
            duration: 0.65,
            ease: 'power3.out',
            scrollTrigger: { trigger: heading, start: 'top 84%', once: true },
          });
        });
        q<HTMLElement>(itemsSelector).forEach((item, index) => {
          gsap.from(item, {
            y: 26,
            autoAlpha: 0,
            duration: 0.58,
            delay: index * 0.06,
            ease: 'power3.out',
            scrollTrigger: { trigger: item, start: 'top 88%', once: true },
          });
        });
      });

      const hoverCleanups: Array<() => void> = [];
      q<HTMLElement>('[data-premium-hover]').forEach((element) => {
        const enter = () => gsap.to(element, { y: -2, scale: 1.012, duration: 0.2, ease: 'power2.out' });
        const leave = () => gsap.to(element, { y: 0, scale: 1, duration: 0.25, ease: 'power2.out' });
        element.addEventListener('mouseenter', enter);
        element.addEventListener('mouseleave', leave);
        hoverCleanups.push(() => {
          element.removeEventListener('mouseenter', enter);
          element.removeEventListener('mouseleave', leave);
        });
      });

      return () => hoverCleanups.forEach((cleanup) => cleanup());
    },
    { scope: root },
  );
}

export function usePublicShellAnimations(root: MotionRoot, mobileMenuOpen: boolean) {
  useGSAP(
    () => {
      const scope = root.current;
      if (!scope || reducedMotion()) return;

      const q = <T extends Element>(selector: string) =>
        gsap.utils.toArray<T>(selector, scope);

      gsap.from(q('[data-public-header]'), { y: -14, autoAlpha: 0, duration: 0.5, ease: 'power3.out' });

      if (mobileMenuOpen) {
        gsap.from(q('[data-mobile-drawer]'), { x: '100%', duration: 0.42, ease: 'power3.out' });
        gsap.from(q('[data-mobile-drawer] nav > *'), { x: 16, autoAlpha: 0, duration: 0.3, stagger: 0.04, delay: 0.12 });
      }

      if (!q('main[data-premium-home]').length) {
        q<HTMLElement>('main > section').forEach((section) => {
          gsap.from(section, {
            y: 20,
            autoAlpha: 0,
            duration: 0.55,
            ease: 'power3.out',
            scrollTrigger: { trigger: section, start: 'top 90%', once: true },
          });
          gsap.from(Array.from(section.querySelectorAll<HTMLElement>('article')), {
            y: 16,
            autoAlpha: 0,
            duration: 0.45,
            stagger: 0.07,
            ease: 'power2.out',
            scrollTrigger: { trigger: section, start: 'top 82%', once: true },
          });
        });
      }
    },
    { scope: root, dependencies: [mobileMenuOpen], revertOnUpdate: true },
  );
}
