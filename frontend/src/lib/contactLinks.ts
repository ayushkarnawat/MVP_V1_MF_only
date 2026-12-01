export const CONTACT_LINK_PARAMS = { compose: "compose", contact: "contact" } as const;

export function noteMeetingHref(contactId: string): string {
  return `/portfolio/mutual-funds/journal?${CONTACT_LINK_PARAMS.compose}=meeting&${CONTACT_LINK_PARAMS.contact}=${encodeURIComponent(contactId)}`;
}
