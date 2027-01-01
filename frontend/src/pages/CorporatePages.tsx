import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { PublicLayout } from '../components/PublicLayout';
import { submitContactForm } from '../lib/api';
import { corporateContent } from '../data/corporateContent';

const useMetadata = (title: string, description: string) => {
  useEffect(() => {
    document.title = title;
    document.querySelector('meta[name="description"]')?.setAttribute('content', description);
    document.querySelector('meta[property="og:title"]')?.setAttribute('content', title);
    document.querySelector('meta[property="og:description"]')?.setAttribute('content', description);
  }, [title, description]);
};

const PageIntro: React.FC<{ eyebrow: string; title: string; text: string }> = ({ eyebrow, title, text }) => (
  <section className="bg-[#F4F8FF] dark:bg-dark-background border-b border-light-outline dark:border-dark-outline">
    <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16 lg:py-20">
      <p className="font-label text-label-sm tracking-[0.16em] text-[#173B8F]">{eyebrow}</p>
      <h1 className="mt-4 max-w-4xl font-display text-display-lg-mobile md:text-display-lg text-[#102B68] dark:text-dark-on-background">{title}</h1>
      <p className="mt-5 max-w-3xl text-lg leading-8 text-light-on-surface-variant dark:text-dark-on-surface-variant">{text}</p>
    </div>
  </section>
);

export const AboutPage: React.FC = () => {
  useMetadata('About Us | Atbridge Technologies Limited', 'Learn about Atbridge Technologies Limited, its mission, vision and responsible lending approach.');
  return (
    <PublicLayout activeRoute="about">
      <PageIntro eyebrow="ABOUT ATBRIDGE" title="About Atbridge Technologies Limited" text={corporateContent.about.intro} />
      <section className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16 grid lg:grid-cols-2 gap-12">
        <div><h2 className="font-headline text-headline-lg text-[#102B68] dark:text-dark-on-background">A practical role in people&apos;s next step.</h2><p className="mt-5 text-lg leading-8 text-light-on-surface-variant dark:text-dark-on-surface-variant">{corporateContent.about.practicalRole}</p></div>
        <div className="rounded-2xl bg-[#102B68] p-8 text-white"><h2 className="font-title text-title-lg text-[#C5F02B]">Our promise</h2><p className="mt-5 text-xl leading-8">{corporateContent.about.promise}</p></div>
      </section>
      <section className="bg-[#F8FAFC] dark:bg-dark-background"><div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16 grid md:grid-cols-2 gap-5">
        <article className="rounded-2xl bg-white dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-7"><p className="font-label text-label-sm tracking-[0.16em] text-[#173B8F]">OUR VISION</p><blockquote className="mt-5 text-2xl leading-9 font-title text-[#102B68] dark:text-dark-on-background">&ldquo;{corporateContent.about.vision}&rdquo;</blockquote><p className="mt-4 text-light-on-surface-variant dark:text-dark-on-surface-variant">{corporateContent.about.visionDetail}</p></article>
        <article className="rounded-2xl bg-white dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-7"><p className="font-label text-label-sm tracking-[0.16em] text-[#173B8F]">OUR MISSION</p><blockquote className="mt-5 text-2xl leading-9 font-title text-[#102B68] dark:text-dark-on-background">&ldquo;{corporateContent.about.mission}&rdquo;</blockquote><ul className="mt-5 space-y-3 text-light-on-surface-variant dark:text-dark-on-surface-variant"><li>• Clear pricing before customers agree to anything.</li><li>• Confirming who we lend to and how they can repay.</li><li>• Respectful and lawful loan collections.</li></ul></article>
      </div></section>
    </PublicLayout>
  );
};

export const ServicesPage: React.FC = () => {
  const { navigate } = useApp();
  useMetadata('Our Services | Atbridge Technologies Limited', 'Explore personal loans, proof-of-funds support and Atbridge Technologies Limited planned financial services.');
  return (
    <PublicLayout activeRoute="services">
      <PageIntro eyebrow="OUR SERVICES" title="Financial solutions built around real needs." text="Our initial services focus on salary-backed personal loans and verified proof-of-funds support. Planned expansion is clearly labelled so customers know what is available today." />
      <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16 grid md:grid-cols-2 gap-5">
        {corporateContent.services.map((service) => <article key={service.title} className="rounded-2xl border border-light-outline dark:border-dark-outline bg-white dark:bg-dark-surface p-7"><div className="flex items-start justify-between gap-4"><span className="w-12 h-12 rounded-xl bg-[#F3F9DD] text-[#527000] flex items-center justify-center"><span className="material-symbols-outlined" aria-hidden="true">{service.icon}</span></span><span className={`rounded-full px-3 py-1 text-xs font-semibold ${service.status === 'Current focus' ? 'bg-[#EAF6D0] text-[#527000]' : 'bg-[#F4F8FF] text-[#173B8F]'}`}>{service.status}</span></div><h2 className="mt-6 font-title text-title-lg text-[#102B68] dark:text-dark-on-background">{service.title}</h2><p className="mt-3 leading-7 text-light-on-surface-variant dark:text-dark-on-surface-variant">{service.description}</p>{service.status === 'Current focus' && <button type="button" onClick={() => navigate(service.title.startsWith('Personal') ? 'loans' : 'contact')} className="mt-6 font-label text-label-lg text-[#173B8F] hover:underline">{service.action} →</button>}{service.status !== 'Current focus' && <p className="mt-6 text-sm font-semibold text-[#173B8F]">{service.action}</p>}</article>)}
      </div>
      <section className="bg-[#102B68] text-white"><div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-14"><h2 className="font-headline text-headline-lg">What responsible service means here</h2><div className="mt-6 grid md:grid-cols-3 gap-4 text-sm leading-6 text-white/75"><p className="rounded-xl border border-white/15 p-5">Genuine funds only. Proof-of-funds support must never overstate a customer&apos;s financial position.</p><p className="rounded-xl border border-white/15 p-5">Applicable terms, fees and repayment obligations should be clear before acceptance.</p><p className="rounded-xl border border-white/15 p-5">No service on this page promises automatic approval, visa success or guaranteed access to funds.</p></div></div></section>
    </PublicLayout>
  );
};

export const HowItWorksPage: React.FC = () => {
  useMetadata('How It Works | Atbridge Technologies Limited', 'See the existing Atbridge customer journey from registration through application review, offer acceptance and repayment.');
  return <PublicLayout activeRoute="howItWorks"><PageIntro eyebrow="HOW IT WORKS" title="A clear customer journey from application to repayment." text="The Atbridge platform brings registration, onboarding, KYC, credit assessment, offer letters, disbursement and repayment into one account experience." /><section className="max-w-4xl mx-auto px-gutter-md lg:px-gutter-lg py-16"><div className="space-y-4">{corporateContent.journey.map(([title, description], index) => <div key={title} className="flex gap-5 rounded-2xl border border-light-outline dark:border-dark-outline bg-white dark:bg-dark-surface p-5"><span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#EAF6D0] text-[#173B8F] font-title">{String(index + 1).padStart(2, '0')}</span><div><h2 className="font-title text-title-md text-[#102B68] dark:text-dark-on-background">{title}</h2><p className="mt-1 text-sm leading-6 text-light-on-surface-variant dark:text-dark-on-surface-variant">{description}</p></div></div>)}</div></section></PublicLayout>;
};

export const FaqPage: React.FC = () => {
  const [open, setOpen] = useState<number | null>(0);
  useMetadata('FAQs | Atbridge Technologies Limited', 'Answers about Atbridge services, applications, eligibility, proof of funds and responsible lending.');
  return <PublicLayout activeRoute="faq"><PageIntro eyebrow="FREQUENTLY ASKED QUESTIONS" title="Answers before you take your next step." text="If your question is not answered here, contact Atbridge Technologies Limited through the official email below." /><section className="max-w-4xl mx-auto px-gutter-md lg:px-gutter-lg py-16 space-y-3">{corporateContent.faqs.map(([question, answer], index) => <div key={question} className="rounded-xl border border-light-outline dark:border-dark-outline bg-white dark:bg-dark-surface"><button type="button" onClick={() => setOpen(open === index ? null : index)} className="w-full px-5 py-4 flex items-center justify-between gap-4 text-left font-title text-title-md text-[#102B68] dark:text-dark-on-background"><span>{question}</span><span className="material-symbols-outlined" aria-hidden="true">{open === index ? 'remove' : 'add'}</span></button>{open === index && <p className="px-5 pb-5 leading-7 text-light-on-surface-variant dark:text-dark-on-surface-variant">{answer}</p>}</div>)}</section></PublicLayout>;
};

export const ContactPage: React.FC = () => {
  const { pushToast } = useApp();
  const [form, setForm] = useState({ name: '', email: '', phone: '', category: 'General Enquiry', subject: '', message: '' });
  const [sending, setSending] = useState(false);
  useMetadata('Contact Us | Atbridge Technologies Limited', 'Contact Atbridge Technologies Limited about lending services, proof of funds, repayments or partnerships.');
  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.message.trim()) { pushToast('Please complete your name, email and message.', 'warning'); return; }
    setSending(true);
    try {
      await submitContactForm({ name: form.name, email: form.email, phone: form.phone, message: `Category: ${form.category}\nSubject: ${form.subject || 'General enquiry'}\n\n${form.message}` });
      setForm({ name: '', email: '', phone: '', category: 'General Enquiry', subject: '', message: '' });
      pushToast('Your enquiry was received.');
    } catch { pushToast(`We could not submit your enquiry. Please email ${corporateContent.brand.email}.`, 'warning'); } finally { setSending(false); }
  };
  return <PublicLayout activeRoute="contact"><PageIntro eyebrow="CONTACT US" title="Let&apos;s discuss your financing needs." text="For information about our lending services, proof-of-funds services or other enquiries, contact Atbridge Technologies Limited through our official channel." /><section className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-16 grid lg:grid-cols-5 gap-10"><div className="lg:col-span-2"><div className="rounded-2xl bg-[#102B68] p-7 text-white"><p className="font-label text-label-sm tracking-[0.16em] text-[#C5F02B]">OFFICIAL CONTACT</p><h2 className="mt-4 font-headline text-headline-lg">We&apos;re ready to hear from you.</h2><p className="mt-4 leading-7 text-white/75">Use the form for an enquiry or email our team directly.</p><a className="mt-7 inline-block text-lg font-semibold text-[#C5F02B] hover:underline" href={`mailto:${corporateContent.brand.email}`}>{corporateContent.brand.email}</a></div></div><form onSubmit={submit} className="lg:col-span-3 rounded-2xl border border-light-outline dark:border-dark-outline bg-white dark:bg-dark-surface p-7 grid sm:grid-cols-2 gap-4"><label className="grid gap-2 text-sm font-semibold">Full name<input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="rounded-md border border-light-outline p-3 font-normal" /></label><label className="grid gap-2 text-sm font-semibold">Email address<input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="rounded-md border border-light-outline p-3 font-normal" /></label><label className="grid gap-2 text-sm font-semibold">Phone number<input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="rounded-md border border-light-outline p-3 font-normal" /></label><label className="grid gap-2 text-sm font-semibold">Enquiry category<select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="rounded-md border border-light-outline p-3 font-normal"><option>Personal Loans</option><option>Proof of Funds</option><option>Existing Loan Enquiry</option><option>Repayment Enquiry</option><option>Business Financing</option><option>Partnership Enquiry</option><option>General Enquiry</option></select></label><label className="sm:col-span-2 grid gap-2 text-sm font-semibold">Subject<input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className="rounded-md border border-light-outline p-3 font-normal" /></label><label className="sm:col-span-2 grid gap-2 text-sm font-semibold">Message<textarea required rows={5} value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} className="rounded-md border border-light-outline p-3 font-normal" /></label><button disabled={sending} type="submit" className="sm:col-span-2 justify-self-start rounded-md bg-[#173B8F] px-5 py-3 font-label text-label-lg text-white disabled:opacity-60">{sending ? 'Sending…' : 'Send enquiry'}</button></form></section></PublicLayout>;
};
