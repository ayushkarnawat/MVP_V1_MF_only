// Presentation fields only; API payload types belong to H-FE1b.
export interface PriceSourceQuote {
  price_per_g: string;
  as_of: string;
  inputs_count?: number;
  spread_pct?: string;
  low_confidence?: boolean;
  price_22k_per_g?: string;
  last_check?: { label: string; within_pct: string };
}

export interface PriceSourceLineProps { quote: PriceSourceQuote }
