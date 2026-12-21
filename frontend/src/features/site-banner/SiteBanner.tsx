import { useEffect, useState } from "react";
import { fetchSiteBanner, type SiteBannerData } from "./siteBannerApi";
import "./siteBanner.css";

export interface SiteBannerProps {
  initialData?: SiteBannerData | null;
}

export function SiteBanner({ initialData }: SiteBannerProps) {
  const [banner, setBanner] = useState<SiteBannerData | null>(initialData ?? null);

  useEffect(() => {
    if (initialData !== undefined) {
      setBanner(initialData);
      return;
    }
    let active = true;
    fetchSiteBanner()
      .then((data) => {
        if (active) setBanner(data);
      })
      .catch(() => {
        if (active) setBanner(null);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  if (!banner) return null;

  return (
    <div
      role="status"
      data-testid="mf-site-banner"
      className={`mf-site-banner${banner.tone === "warn" ? " is-warn" : ""}`}
    >
      {banner.text}
    </div>
  );
}
