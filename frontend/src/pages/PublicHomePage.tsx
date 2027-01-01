import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { PublicLayout } from '../components/PublicLayout';
import { fetchPublicProducts, LoanProduct } from '../lib/api';
import { corporateContent } from '../data/corporateContent';

const usePageMetadata = (title: string, description: string) => {
  useEffect(() => {
    document.title = title;
    document.querySelector('meta[name="description"]')?.setAttribute('content', description);
    document.querySelector('meta[property="og:title"]')?.setAttribute('content', title);
    document.querySelector('meta[property="og:description"]')?.setAttribute('content', description);
  }, [title, description]);
};

export const PublicHomePage: React.FC = () => {
  const { navigate } = useApp();
  const [products, setProducts] = useState<LoanProduct[]>([]);
  usePageMetadata(corporateContent.seo.homeTitle, corporateContent.seo.homeDescription);

  useEffect(() => {
    fetchPublicProducts().then(setProducts).catch(() => setProducts([]));
  }, []);

  return (
    <PublicLayout activeRoute="home">
      <section className="relative overflow-hidden bg-[#F4F8FF] dark:bg-dark-background">
        <div className="absolute -right-24 -top-32 h-96 w-96 rounded-full bg-[#C5F02B]/30 blur-3xl" aria-hidden="true" />
        <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16 lg:py-24 grid lg:grid-cols-12 gap-12 items-center relative">
          <div className="lg:col-span-6">
            <p className="font-label text-label-sm tracking-[0.16em] text-[#173B8F] dark:text-dark-on-primary-container">{corporateContent.home.eyebrow}</p>
            <h1 className="mt-5 max-w-2xl font-display text-display-lg-mobile md:text-display-lg text-[#102B68] dark:text-dark-on-background">{corporateContent.home.title}</h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-light-on-surface-variant dark:text-dark-on-surface-variant">{corporateContent.home.introduction}</p>
            <p className="mt-3 max-w-xl text-base leading-7 text-light-on-surface-variant dark:text-dark-on-surface-variant">{corporateContent.home.focus}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <button type="button" onClick={() => navigate('register')} className="rounded-md bg-[#173B8F] px-5 py-3 font-label text-label-lg text-white hover:bg-[#102D70]">Apply for a Loan <span aria-hidden="true">→</span></button>
              <button type="button" onClick={() => navigate('services')} className="rounded-md border border-[#173B8F] px-5 py-3 font-label text-label-lg text-[#173B8F] dark:text-dark-on-surface hover:bg-white">Explore Our Services</button>
            </div>
            <div className="mt-10 grid grid-cols-3 gap-4 border-t border-[#D8E1F0] pt-5">
              {['Clear terms', 'Responsible checks', 'Digital access'].map((item) => <div key={item}><p className="font-title text-title-md text-[#102B68] dark:text-dark-on-background">{item}</p><p className="mt-1 text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">Built around informed decisions</p></div>)}
            </div>
          </div>
          <div className="lg:col-span-6">
            <div className="overflow-hidden rounded-3xl border border-[#D8E1F0] bg-white shadow-xl">
              <img src="/assets/atbridge-hero-entrepreneur.png" alt="Professional Nigerian woman reviewing work on a laptop" className="h-[360px] w-full object-cover sm:h-[470px]" loading="eager" />
              <div className="grid grid-cols-2 gap-3 p-4 sm:p-5">
                <div className="rounded-xl bg-[#F4F8FF] p-4"><span className="material-symbols-outlined text-[#173B8F]" aria-hidden="true">description</span><p className="mt-2 font-title text-title-md text-[#102B68]">Clear applications</p><p className="mt-1 text-xs text-slate-500">Know what comes next.</p></div>
                <div className="rounded-xl bg-[#F3F9DD] p-4"><span className="material-symbols-outlined text-[#527000]" aria-hidden="true">calendar_month</span><p className="mt-2 font-title text-title-md text-[#102B68]">Plan confidently</p><p className="mt-1 text-xs text-slate-500">Understand repayment obligations.</p></div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="bg-white dark:bg-dark-surface border-b border-light-outline dark:border-dark-outline">
        <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16 grid lg:grid-cols-12 gap-10 items-start">
          <div className="lg:col-span-5"><p className="font-label text-label-sm tracking-[0.16em] text-[#173B8F]">OUR APPROACH</p><h2 className="mt-3 font-headline text-headline-lg text-[#102B68] dark:text-dark-on-background">{corporateContent.home.approachTitle}</h2></div>
          <div className="lg:col-span-7 text-lg leading-8 text-light-on-surface-variant dark:text-dark-on-surface-variant"><p>{corporateContent.home.approach}</p><p className="mt-4">{corporateContent.home.approachDetail}</p><button type="button" onClick={() => navigate('about')} className="mt-6 font-label text-label-lg text-[#173B8F] hover:underline">Learn more about Atbridge →</button></div>
        </div>
      </section>

      <section className="bg-[#F8FAFC] dark:bg-dark-background">
        <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16">
          <div className="max-w-2xl"><p className="font-label text-label-sm tracking-[0.16em] text-[#173B8F]">OUR SERVICES</p><h2 className="mt-3 font-headline text-headline-lg text-[#102B68] dark:text-dark-on-background">{corporateContent.home.serviceTitle}</h2><p className="mt-3 text-base leading-7 text-light-on-surface-variant dark:text-dark-on-surface-variant">{corporateContent.home.serviceIntro}</p></div>
          <div className="mt-8 grid md:grid-cols-2 gap-5">
            {corporateContent.services.slice(0, 2).map((service) => <article key={service.title} className="rounded-2xl border border-light-outline dark:border-dark-outline bg-white dark:bg-dark-surface p-7"><span className="material-symbols-outlined text-[#173B8F]" aria-hidden="true">{service.icon}</span><h3 className="mt-5 font-title text-title-lg text-[#102B68] dark:text-dark-on-background">{service.title}</h3><p className="mt-3 leading-7 text-light-on-surface-variant dark:text-dark-on-surface-variant">{service.description} {service.title.startsWith('Proof') ? 'No visa or admission guarantee is implied.' : ''}</p><button type="button" onClick={() => navigate(service.title.startsWith('Personal') ? 'loans' : 'services')} className="mt-6 font-label text-label-lg text-[#173B8F] hover:underline">{service.action} →</button></article>)}
          </div>
          {products.length > 0 && <div className="mt-10"><p className="font-label text-label-sm text-light-on-surface-variant">CURRENTLY PUBLISHED LOAN PRODUCTS</p><div className="mt-3 grid md:grid-cols-3 gap-4">{products.slice(0, 3).map((product) => <div key={product.id} className="rounded-xl border border-light-outline dark:border-dark-outline bg-white dark:bg-dark-surface p-5"><p className="font-title text-title-md text-[#102B68] dark:text-dark-on-background">{product.name}</p><p className="mt-2 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{product.description || 'See the product catalogue for current terms.'}</p><button type="button" onClick={() => navigate('loans')} className="mt-4 text-sm font-semibold text-[#173B8F]">View product details →</button></div>)}</div></div>}
        </div>
      </section>

      <section className="bg-[#102B68] text-white"><div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16"><p className="font-label text-label-sm tracking-[0.16em] text-[#C5F02B]">RESPONSIBLE LENDING</p><h2 className="mt-3 max-w-2xl font-headline text-headline-lg">Responsible lending, every step of the way.</h2><div className="mt-8 grid sm:grid-cols-2 lg:grid-cols-5 gap-4">{corporateContent.lendingPrinciples.map((principle) => <div key={principle.number} className="rounded-xl border border-white/15 bg-white/5 p-5"><span className="text-sm font-semibold text-[#C5F02B]">{principle.number}</span><h3 className="mt-5 font-title text-title-md">{principle.title}</h3><p className="mt-2 text-sm leading-6 text-white/70">{principle.description}</p></div>)}</div></div></section>

      <section className="bg-white dark:bg-dark-surface"><div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16"><div className="max-w-2xl"><p className="font-label text-label-sm tracking-[0.16em] text-[#173B8F]">WHY ATBRIDGE</p><h2 className="mt-3 font-headline text-headline-lg text-[#102B68] dark:text-dark-on-background">Clarity that helps you decide.</h2></div><div className="mt-8 grid md:grid-cols-2 lg:grid-cols-3 gap-5">{corporateContent.values.map((value) => <article key={value.title} className="rounded-2xl border border-light-outline dark:border-dark-outline p-6"><span className="material-symbols-outlined text-[#173B8F]" aria-hidden="true">{value.icon}</span><h3 className="mt-4 font-title text-title-md text-[#102B68] dark:text-dark-on-background">{value.title}</h3><p className="mt-2 text-sm leading-6 text-light-on-surface-variant dark:text-dark-on-surface-variant">{value.description}</p></article>)}</div></div></section>

      <section className="bg-[#F3F9DD] dark:bg-dark-surface"><div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16 flex flex-col md:flex-row md:items-center md:justify-between gap-8"><div><p className="font-label text-label-sm tracking-[0.16em] text-[#527000]">READY WHEN YOU ARE</p><h2 className="mt-3 font-headline text-headline-lg text-[#102B68] dark:text-dark-on-background">{corporateContent.home.readyTitle}</h2><p className="mt-3 max-w-2xl text-light-on-surface-variant dark:text-dark-on-surface-variant">{corporateContent.home.readyText}</p></div><div className="flex flex-wrap gap-3"><button type="button" onClick={() => navigate('register')} className="rounded-md bg-[#173B8F] px-5 py-3 font-label text-label-lg text-white">Apply for a Loan</button><button type="button" onClick={() => navigate('contact')} className="rounded-md border border-[#173B8F] px-5 py-3 font-label text-label-lg text-[#173B8F]">Contact Us</button></div></div></section>
    </PublicLayout>
  );
};
