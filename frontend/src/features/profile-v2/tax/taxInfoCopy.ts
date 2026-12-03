export const TAX_INFO_COPY = {
  title: "Tax Information",
  intro: "Used only to estimate tax on your gains. Indicative, not advice.",
  newRegime: "New regime", oldRegime: "Old regime", slab: "Slab: ", notSet: "Not set", save: "Save",
  incomeBand: "Income band",
  bands: {
    up_to_50l: "Up to ₹50 lakh", "50l_1cr": "₹50 lakh to ₹1 crore",
    "1cr_2cr": "₹1 crore to ₹2 crore", "2cr_5cr": "₹2 crore to ₹5 crore", above_5cr: "Above ₹5 crore",
  },
  resident: "Resident", nri: "NRI",
  nriNote: "We compute resident rules for now. NRI rules are not applied.",
  explanation: "The regime doesn't change the special rates on equity gains. Your slab is used for debt fund gains and IDCW. The income band sets the surcharge.",
  saved: "Saved", saveError: "Couldn't save. Try again.",
  standardLine: "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.",
} as const;
