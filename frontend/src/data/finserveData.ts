import {
  Beneficiary,
  CustomerProfile,
  InstitutionalCustomer,
  KycQueueItem,
  LoanQueueItem,
  LoanRecord,
  PropertyListing,
  SavingsGoal,
  ThriftPlan,
  TransactionRecord,
  WithdrawalQueueItem,
} from '../types';

export const STITCH_IMAGES = {
  heroLifestyle:
    'https://lh3.googleusercontent.com/aida/ALJJyrAhEWf_2CLngxNJp5N3YJYKYjKiiLbHW0jYOhgWjWToQMQTORaTXjk96GPn7etmRLMj3OCm_uZVv93m1b2XT1wvloL1rbXLf_9ByxBIDyKIShdXhTznG-VwSqBR25FxRL7T8pRDQG57F9N2S4bKo-VwAS_7aUebQy8Y57J5irJs8AL9S6LS2ID7TDAUCuO6r_VtSgGcBEDM-VBl0-kpUBz2AJ1a4GMP4gz3HywAp1s7ZR2MBbBxJ-Ggn5ZS2xH929PWuw',
  propertyLagos:
    'https://lh3.googleusercontent.com/aida/ALJJyrB2n7kETmmALt8WYGN1a8_ug5UtpqeEQdSIBZgP3P_AWq4FwL45ApvXwrPSEBfgg3g8QBlcSTitON3j8bYAXXYQZtgjody7XgjMZ8mUq-ov1V0r8BbHmtMS_yBiV6epdxZi7BlNpryVpsw1P31bfMDFgZDdlelRV4LUyDbTpoRgUa2pmH-1nmcVWMdwCGxIqFSQHgena5veJ6EaZv7fLc7IVU7vzkCUkN3qlIpJdUOMp6OCgfDsgAEzyYfBsOd1Pg',
  propertyAbuja:
    'https://lh3.googleusercontent.com/aida/ALJJyrAWwMkZjBunIPyJoMP7YC1sgK6cBJKFf3lLtx9ZP6U69z_5kUc-agPFPmfmFreGKwVJZkLueh0krxjwR6qWjkwme6pzM3EiETUVa6s9s5S65NsoW5cb7ypSbl-3QxN6boYOd4YXI9w1iSTUfvq3JxcC9M2GZhF-nwqtfezr04Wbd7sROQSku8yOKCO5Exw7gEL8H7n-mh3JzEoqA5bWYwD2s0CtHfTqWoHWcWVDsw5dcRt7h6dvBX2k63rC6GOYhYV6X2Qr',
  avatarAdebayo:
    'https://lh3.googleusercontent.com/aida/ALJJyrDVTURmCBy1BUQex25OYWO0Qk6hWThgUkp5Nyigp7TUBAnY4SvKqmn77CnopMIgIdyLtRQ7fBh2f7w74sG9ujAFUcDb4HYisqhdmVGQiOhQD-H7WT20zo-B6vDfQHBZ1NUA6Z3xT7XjWhPNjUiIAyEfn2Z2DPkcFVvOhA2-U9Q7me5T0tIy135cNVxmNQTljfp230muZlbVozJXSfmEs5NwNTvS-AYfRWvG6b3VtqjaR1r5fQFtc9gQGQ',
  welcomeIllustration:
    'https://lh3.googleusercontent.com/aida/ALJJyrDnz7QR0qW3d73QfpsHf1Y5Vm52HzGyu9YXZi1Z6_qe28m9Hh473DyvEsf0WAueZoffEo4XC6nH9UbwQc2eVqIpSXFNk5FGxbY1AbIbkiqc33uNJdyL9PxnHoMRsbUeUGjj3MYTe2fCxuH5RV8jG3JSt_ocvlQIkOTuDH4jsJ5_QwjDAHbcuKu7ivLCvGU3WVJ-kODWcjD0Rq8crAgyvkuPr3Jgn6bhc2jQBlK79sJc6ILOk7s0971f5f0eA4lb',
};

export const INITIAL_CUSTOMER_PROFILE: CustomerProfile = {
  firstName: 'Adebayo',
  lastName: 'Ogunleye',
  gender: 'male',
  dob: '1992-06-15',
  phone: '803 419 8820',
  email: 'adebayo.ogunleye@atbridge.local',
  nin: '24891037452',
  address: '14 Admiralty Way, Lekki Phase 1',
  state: 'Lagos',
  accountNumber: '0123456789',
  accountType: 'Personal Savings',
  kycTier: 'Tier 3 KYC',
  kycVerified: true,
  avatarUrl: STITCH_IMAGES.avatarAdebayo,
  twoFactorEnabled: true,
  pinSet: true,
};

export const INITIAL_SAVINGS_GOALS: SavingsGoal[] = [
  {
    id: 'goal-1',
    name: 'Emergency Fund',
    planType: 'Target',
    saved: 180000,
    target: 250000,
    rate: 10,
    cadence: 'Monthly',
    maturityDate: 'Mar 31, 2027',
  },
  {
    id: 'goal-2',
    name: 'School Fees',
    planType: 'Target',
    saved: 150000,
    target: 300000,
    rate: 10,
    cadence: 'Weekly',
    maturityDate: 'Jan 15, 2027',
  },
  {
    id: 'goal-3',
    name: 'Business Capital',
    planType: 'Regular',
    saved: 200000,
    target: 500000,
    rate: 8,
    cadence: 'Monthly',
    maturityDate: 'Jun 30, 2027',
  },
  {
    id: 'goal-4',
    name: 'Property Savings',
    planType: 'Fixed',
    saved: 500000,
    target: 2000000,
    rate: 12,
    cadence: 'Lump Sum',
    maturityDate: 'Dec 15, 2027',
  },
];

export const INITIAL_THRIFT_PLANS: ThriftPlan[] = [
  {
    id: 'thrift-1',
    name: 'Ajo Weekly Circle — Batch B',
    cycle: 'Weekly',
    contributionAmount: 5000,
    totalContributed: 85000,
    targetPayout: 120000,
    completedSlots: 17,
    totalSlots: 24,
    nextDue: 'Friday, Dec 11, 2026',
    status: 'On track',
  },
  {
    id: 'thrift-2',
    name: 'Esusu Cooperative Traders Pool',
    cycle: 'Monthly',
    contributionAmount: 25000,
    totalContributed: 150000,
    targetPayout: 300000,
    completedSlots: 6,
    totalSlots: 12,
    nextDue: 'Dec 28, 2026',
    status: 'On track',
  },
];

export const INITIAL_LOANS: LoanRecord[] = [
  {
    id: 'loan-1',
    title: 'SME Working Capital',
    type: 'Business',
    principal: 150000,
    totalRepayable: 150000,
    paidAmount: 50000,
    nextInstallment: 25000,
    nextDueDate: 'Dec 15, 2026',
    durationMonths: 6,
    rate: 16,
    status: 'Active',
  },
];

export const INITIAL_TRANSACTIONS: TransactionRecord[] = [
  {
    id: 'tx-1',
    reference: 'FS-8849201',
    title: 'Account Funding (NIP)',
    counterparty: 'Adebayo Ogunleye',
    category: 'Funding',
    amount: 120000,
    timestamp: 'Dec 03, 2026 · 09:42 AM',
    status: 'Successful',
    branch: 'Lagos HQ — Victoria Island',
  },
  {
    id: 'tx-2',
    reference: 'FS-8849198',
    title: 'Thrift Contribution — Ajo',
    counterparty: 'Zainab Bello',
    category: 'Thrift',
    amount: -15000,
    timestamp: 'Dec 02, 2026 · 04:15 PM',
    status: 'Successful',
    branch: 'Abuja Central Branch',
  },
  {
    id: 'tx-3',
    reference: 'FS-8849194',
    title: 'Loan Repayment — SME',
    counterparty: 'Adebayo Ogunleye',
    category: 'Loan',
    amount: -25000,
    timestamp: 'Dec 01, 2026 · 11:05 AM',
    status: 'Successful',
    branch: 'Lagos HQ — Victoria Island',
  },
  {
    id: 'tx-4',
    reference: 'FS-8849190',
    title: 'Money Transfer — Chinedu Okafor',
    counterparty: 'Chinedu Okafor',
    category: 'Transfer',
    amount: -35000,
    timestamp: 'Nov 30, 2026 · 06:20 PM',
    status: 'Pending',
    branch: 'Lagos HQ — Victoria Island',
  },
];

export const INITIAL_BENEFICIARIES: Beneficiary[] = [
  { id: 'ben-1', name: 'Chinedu Okafor', bank: 'Zenith Bank', accountNumber: '2048192031' },
  { id: 'ben-2', name: 'Zainab Bello', bank: 'GTBank', accountNumber: '0148291042' },
  { id: 'ben-3', name: 'Folake Adeyemi', bank: 'Atbridge Partner Bank', accountNumber: '0123499821' },
];

export const PROPERTY_LISTINGS: PropertyListing[] = [
  {
    id: 'prop-1',
    title: 'Lekki Palmview 4-Bed Terrace (Demo)',
    location: 'Lekki Phase 1, Lagos',
    city: 'Lagos',
    type: 'Residential',
    price: 65000000,
    depositPercent: 30,
    durationMonths: 36,
    status: 'Available',
    imageUrl: STITCH_IMAGES.propertyLagos,
    summary: '30% illustrative initial deposit · 36-month residential instalment plan',
  },
  {
    id: 'prop-2',
    title: 'Wuse II Commercial Suite (Demo)',
    location: 'Wuse II, Abuja',
    city: 'Abuja',
    type: 'Commercial',
    price: 120000000,
    depositPercent: 35,
    durationMonths: 36,
    status: 'Commercial',
    imageUrl: STITCH_IMAGES.propertyAbuja,
    summary: '35% illustrative initial deposit · 36-month commercial plaza instalment plan',
  },
];

export const INITIAL_KYC_QUEUE: KycQueueItem[] = [
  {
    id: 'kyc-1',
    customerName: 'Tunde Bakare',
    phone: '+234 802 511 4920',
    nin: '31048291045',
    submittedAt: '2 hrs ago',
    branch: 'Lagos HQ — Victoria Island',
    status: 'Pending',
  },
  {
    id: 'kyc-2',
    customerName: 'Amina Yusuf',
    phone: '+234 809 331 0912',
    nin: '49201847219',
    submittedAt: '4 hrs ago',
    branch: 'Abuja Central Branch',
    status: 'Pending',
  },
  {
    id: 'kyc-3',
    customerName: 'Ngozi Eze',
    phone: '+234 813 884 1204',
    nin: '58392019482',
    submittedAt: 'Yesterday',
    branch: 'Lagos HQ — Victoria Island',
    status: 'Pending',
  },
];

export const INITIAL_LOAN_QUEUE: LoanQueueItem[] = [
  {
    id: 'lq-1',
    customerName: 'Zainab Bello',
    loanType: 'Business',
    amount: 1250000,
    durationMonths: 12,
    creditScore: 'Tier A · Verified',
    branch: 'Abuja Central Branch',
    status: 'Pending',
  },
  {
    id: 'lq-2',
    customerName: 'Ibrahim Musa',
    loanType: 'Personal',
    amount: 350000,
    durationMonths: 6,
    creditScore: 'Tier B · Verified',
    branch: 'Abuja Central Branch',
    status: 'Pending',
  },
];

export const INITIAL_WITHDRAWAL_QUEUE: WithdrawalQueueItem[] = [
  {
    id: 'wq-1',
    customerName: 'Folake Adeyemi',
    bank: 'Access Bank',
    accountNumber: '0048192034',
    amount: 750000,
    requestedAt: 'Dec 09, 2026 · 10:15 AM',
    branch: 'Lagos HQ — Victoria Island',
    status: 'Pending',
  },
  {
    id: 'wq-2',
    customerName: 'Chinedu Okafor',
    bank: 'Zenith Bank',
    accountNumber: '2048192031',
    amount: 620000,
    requestedAt: 'Dec 09, 2026 · 11:40 AM',
    branch: 'Lagos HQ — Victoria Island',
    status: 'Pending',
  },
];

export const INITIAL_CUSTOMERS_LIST: InstitutionalCustomer[] = [
  {
    id: 'cust-1',
    name: 'Adebayo Ogunleye',
    accountNumber: '0123456789',
    phone: '+234 803 419 8820',
    balance: 485750,
    savingsTotal: 250000,
    kycTier: 'Tier 3',
    branch: 'Lagos HQ — Victoria Island',
    status: 'Active',
  },
  {
    id: 'cust-2',
    name: 'Zainab Bello',
    accountNumber: '0123482910',
    phone: '+234 805 229 1044',
    balance: 892400,
    savingsTotal: 1450000,
    kycTier: 'Tier 3',
    branch: 'Abuja Central Branch',
    status: 'Active',
  },
  {
    id: 'cust-3',
    name: 'Chinedu Okafor',
    accountNumber: '0123491827',
    phone: '+234 806 771 3920',
    balance: 214000,
    savingsTotal: 540000,
    kycTier: 'Tier 2',
    branch: 'Lagos HQ — Victoria Island',
    status: 'Active',
  },
  {
    id: 'cust-4',
    name: 'Tunde Bakare',
    accountNumber: '0123498841',
    phone: '+234 802 511 4920',
    balance: 45000,
    savingsTotal: 15000,
    kycTier: 'Tier 1',
    branch: 'Lagos HQ — Victoria Island',
    status: 'Pending KYC',
  },
];

export function formatNaira(value: number, decimals = 2): string {
  const abs = Math.abs(value);
  return (
    '₦' +
    abs.toLocaleString('en-NG', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })
  );
}

