export interface AmcHeaderProps {
  name: string; fundCount: number; plan: "direct" | "regular";
  onPlan: (plan: "direct" | "regular") => void;
  asOf: string | null; totalAum: string | null; averageRet3y: string | null;
}
