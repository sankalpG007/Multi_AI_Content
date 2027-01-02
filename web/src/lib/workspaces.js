export const WORKSPACES = [
  {
    id: 'real_estate',
    label: 'Dr. Amol Mourya',
    subtitle: 'Real Estate Game Changers',
    studioName: 'Real Estate Creator Studio',
    badge: 'REAL ESTATE',
    domain: 'Real Estate · Pan India',
    description: 'Property insights, market updates, Reels, Carousels & YouTube videos.',
    portrait: '/media/amol-portrait-Bq_bqw1e.webp',
    themeClass: 'theme-real-estate',
    avatarCode: 'RE',
  },
  {
    id: 'numerology',
    label: 'Megha Mourya',
    subtitle: 'Numerology',
    studioName: 'Numerology Creator Studio',
    badge: 'NUMEROLOGY',
    domain: 'Numerology & Astro · Pan India',
    description: 'Life Path numbers, compatibility, spiritual tips & daily guidance.',
    portrait: '/media/megha-hero-cutout-trimmed.webp',
    themeClass: 'theme-numerology',
    avatarCode: 'NM',
  },
];

export const WORKSPACE_MAP = Object.fromEntries(WORKSPACES.map((w) => [w.id, w]));

export const ASPECT_RATIOS = [
  { label: 'Auto (Recommended)', value: '' },
  { label: 'Post — Portrait 3:4', value: '3:4' },
  { label: 'Carousel — Portrait 3:4', value: '3:4' },
  { label: 'Story — Vertical 9:16', value: '9:16' },
  { label: 'Reel — Vertical 9:16', value: '9:16' },
  { label: 'YouTube — Widescreen 16:9', value: '16:9' },
];
