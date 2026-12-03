import type { ReactNode } from "react";

export interface FidelityCase {
  id: string;        // "<set>/<NN>", exactly the manifest key, e.g. "NT/01", "AD/03", "OV/12"
  set: string;       // mockup set key, e.g. "NT"
  state: number;     // state number in that set
  clicks?: string[]; // CSS selectors clicked in order after render
  render: () => ReactNode;   // the built component(s) with fixture data, wrapped with withApp(...)
}
