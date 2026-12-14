export interface FundSearchBoxProps {
  initialQuery?: string;
  autoFocus?: boolean;
  onNavigate?: (path: string) => void;
}
