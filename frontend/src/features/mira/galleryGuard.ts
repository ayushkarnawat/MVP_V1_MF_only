/** The Mira gallery page exists only in a development build, and only at this one address. */
export const miraGalleryEnabled = (isDev: boolean, pathname: string): boolean =>
  isDev && pathname.replace(/\/+$/, "") === "/__mira";
