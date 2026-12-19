import React, { useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { PROPERTY_LISTINGS, formatNaira } from '../data/finserveData';
import { PublicLayout } from '../components/PublicLayout';
import { ResilientImage } from '../components/ResilientImage';
import { PropertyListing } from '../types';

export const PropertyFinancingPage: React.FC = () => {
  const { navigate, applyPropertyFinancing } = useApp();
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState<'All' | 'Residential' | 'Commercial'>('All');
  const [cityFilter, setCityFilter] = useState<'All' | 'Lagos' | 'Abuja'>('All');
  const [selectedProperty, setSelectedProperty] = useState<PropertyListing | null>(null);
  const [applicantName, setApplicantName] = useState('Adebayo Ogunleye');
  const [applicantPhone, setApplicantPhone] = useState('+234 803 419 8820');

  const filteredListings = useMemo(() => {
    return PROPERTY_LISTINGS.filter((item) => {
      const matchesSearch =
        !search.trim() ||
        item.title.toLowerCase().includes(search.toLowerCase()) ||
        item.location.toLowerCase().includes(search.toLowerCase());
      const matchesType = typeFilter === 'All' || item.type === typeFilter;
      const matchesCity = cityFilter === 'All' || item.city === cityFilter;
      return matchesSearch && matchesType && matchesCity;
    });
  }, [search, typeFilter, cityFilter]);

  const handleSubmitInquiry = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProperty) return;
    const deposit = (selectedProperty.price * selectedProperty.depositPercent) / 100;
    applyPropertyFinancing(selectedProperty.title, deposit);
    setSelectedProperty(null);
  };

  return (
    <PublicLayout activeRoute="property" compactFooter>
      <section className="fs-brand-panel border-b">
        <div className="max-w-7xl mx-auto px-gutter-lg py-gutter-xl flex flex-col gap-gutter-md">
          <nav
            aria-label="Breadcrumb"
            className="flex items-center gap-2 font-label text-label-sm text-[var(--color-brand-panel-muted)]"
          >
            <button type="button" onClick={() => navigate('home')} className="hover:underline">
              Home
            </button>
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
              chevron_right
            </span>
            <span className="text-[var(--color-brand-panel-text)]">Property Financing</span>
          </nav>
          <h1 className="font-display text-display-lg-mobile md:text-display-lg text-[var(--color-brand-panel-text)] max-w-2xl">
            Your journey to property ownership starts here.
          </h1>
          <p className="font-body text-body-lg text-[var(--color-brand-panel-muted)] max-w-prose">
            Structured residential and commercial property financing with transparent initial
            deposits and instalment schedules. All listings below are demonstration content.
          </p>
        </div>
      </section>

      {/* Search & Filter Bar */}
      <section className="max-w-7xl mx-auto px-gutter-lg pt-gutter-xl">
        <div className="fs-card border p-gutter-md grid grid-cols-1 md:grid-cols-4 gap-gutter-sm">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search property or location..."
            className="rounded border fs-input font-body text-body-md px-3 py-2"
          />
          <select
            aria-label="Property type"
            value={typeFilter}
            onChange={(e) =>
              setTypeFilter(e.target.value as 'All' | 'Residential' | 'Commercial')
            }
            className="rounded border fs-input font-body text-body-md px-3 py-2"
          >
            <option value="All">All Property Types</option>
            <option value="Residential">Residential</option>
            <option value="Commercial">Commercial</option>
          </select>
          <select
            aria-label="Location"
            value={cityFilter}
            onChange={(e) => setCityFilter(e.target.value as 'All' | 'Lagos' | 'Abuja')}
            className="rounded border fs-input font-body text-body-md px-3 py-2"
          >
            <option value="All">All Locations</option>
            <option value="Lagos">Lagos</option>
            <option value="Abuja">Abuja</option>
          </select>
          <button
            type="button"
            onClick={() => navigate('calculators', { calculatorTab: 'property' })}
            className="inline-flex items-center justify-center rounded fs-btn-primary font-label text-label-lg px-4 py-2 whitespace-nowrap"
          >
            Financing Calculator
          </button>
        </div>
      </section>

      {/* Property Listings Grid */}
      <section className="max-w-7xl mx-auto px-gutter-lg py-gutter-xl grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
        {filteredListings.length === 0 ? (
          <div className="md:col-span-2 rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-xl text-center flex flex-col items-center gap-3">
            <span className="material-symbols-outlined text-[32px] text-light-on-surface-variant dark:text-dark-on-surface-variant">
              search_off
            </span>
            <p className="font-title text-title-md">No demonstration properties match your filter.</p>
            <button
              type="button"
              onClick={() => {
                setSearch('');
                setTypeFilter('All');
                setCityFilter('All');
              }}
              className="px-4 py-2 rounded border border-light-outline dark:border-dark-outline font-label text-label-lg"
            >
              Reset Filters
            </button>
          </div>
        ) : (
          filteredListings.map((prop) => {
            const initialDeposit = (prop.price * prop.depositPercent) / 100;
            return (
              <article
                key={prop.id}
                className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline overflow-hidden flex flex-col"
              >
                <ResilientImage
                  src={prop.imageUrl}
                  alt={prop.title}
                  className="w-full h-60 object-cover"
                  fallbackTitle={prop.title}
                  fallbackIcon="home_work"
                />
                <div className="p-gutter-lg flex flex-col gap-gutter-md">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h2 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                        {prop.title}
                      </h2>
                      <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                        {prop.location} • Demonstration Listing
                      </p>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-sm font-label text-label-sm shrink-0 ${
                        prop.status === 'Available'
                          ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container'
                          : 'bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95'
                      }`}
                    >
                      {prop.status}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-gutter-sm py-gutter-sm border-y border-light-outline dark:border-dark-outline">
                    <div>
                      <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                        Property Price
                      </span>
                      <p className="font-title text-title-md tabular-nums">
                        {formatNaira(prop.price, 0)}
                      </p>
                    </div>
                    <div>
                      <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                        Initial Deposit ({prop.depositPercent}%)
                      </span>
                      <p className="font-title text-title-md tabular-nums">
                        {formatNaira(initialDeposit, 0)}
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setSelectedProperty(prop)}
                    className="w-full py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary text-center font-label text-label-lg"
                  >
                    Apply for Financing
                  </button>
                </div>
              </article>
            );
          })
        )}
      </section>

      {/* Property Financing Application Modal */}
      {selectedProperty && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Apply for Property Financing"
          className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-gutter-md"
        >
          <div className="w-full max-w-md rounded-md fs-modal border p-gutter-lg flex flex-col gap-gutter-md shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Property Financing Request
              </h3>
              <button
                type="button"
                onClick={() => setSelectedProperty(null)}
                aria-label="Close modal"
                className="w-8 h-8 rounded border border-light-outline dark:border-dark-outline flex items-center justify-center"
              >
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  close
                </span>
              </button>
            </div>
            <div className="rounded bg-light-background dark:bg-dark-background border border-light-outline dark:border-dark-outline p-gutter-md">
              <p className="font-title text-title-md">{selectedProperty.title}</p>
              <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant mt-1 tabular-nums">
                Price: {formatNaira(selectedProperty.price, 0)} • Initial Deposit (
                {selectedProperty.depositPercent}%):{' '}
                {formatNaira((selectedProperty.price * selectedProperty.depositPercent) / 100, 0)}
              </p>
            </div>
            <form onSubmit={handleSubmitInquiry} className="flex flex-col gap-gutter-sm">
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-sm">Applicant Name</span>
                <input
                  type="text"
                  required
                  value={applicantName}
                  onChange={(e) => setApplicantName(e.target.value)}
                  className="rounded border fs-input px-3 py-2 font-body text-body-md"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-sm">Phone Number</span>
                <input
                  type="tel"
                  required
                  value={applicantPhone}
                  onChange={(e) => setApplicantPhone(e.target.value)}
                  className="rounded border fs-input px-3 py-2 font-mono text-mono-md"
                />
              </label>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => navigate('register')}
                  className="px-4 py-2 rounded border fs-btn-secondary font-label text-label-lg"
                >
                  Open Account First
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded fs-btn-primary font-label text-label-lg"
                >
                  Submit Request
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </PublicLayout>
  );
};
