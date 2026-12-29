/** "Hide amounts": every rupee amount inside a text becomes dots, in English and in Hindi. */
export const maskMoney = (text: string, hidden: boolean) =>
  hidden ? text.replace(/₹\s?[\d.,]*\d(?:\s*(?:lakh|crore|लाख|करोड़))?/g, "••••") : text;
