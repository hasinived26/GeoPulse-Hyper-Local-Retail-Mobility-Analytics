import { themeLT } from '@kepler.gl/styles';

// One place for every colour in the app: beige and olive, with a little orange for "selected".
export const PALETTE = {
  page: '#F4EEDF',      // beige page background
  card: '#FBF7EC',      // lighter beige for cards
  border: '#DDD3B8',
  text: '#3A3F26',      // dark olive text
  muted: '#7C7F63',
  olive: '#6B7A3A',
  oliveDark: '#4F5E2B',
  orange: '#D9822B',    // selection accent
  orangeSoft: '#F6DFC3',// soft shaded orange behind a selected item
};

// Light beige -> deep olive. Used for the hexagons and the legend bar.
export const HEX_COLORS = ['#EFE6CF', '#D8D4A4', '#BDC17C', '#98A257', '#73813C', '#4A5A28'];

export const ORANGE_RGB = [217, 130, 43];
export const OLIVE_RGB = [107, 122, 58];
export const TEXT_RGB = [58, 63, 38];
export const CARD_RGB = [251, 247, 236];

// Kepler.gl's own widgets (the hover tooltip) take their look from this theme.
export const keplerTheme = {
  ...themeLT,
  tooltipBg: PALETTE.card,
  tooltipColor: PALETTE.text,
  tooltipBoxShadow: '0 6px 18px rgba(58, 63, 38, 0.18)',
  tooltipFontSize: '12px',
  activeColor: PALETTE.orange,
  activeColorHover: PALETTE.orange,
  textColor: PALETTE.text,
  textColorLT: PALETTE.text,
  titleColorLT: PALETTE.text,
  subtextColorLT: PALETTE.muted,
};
