import React, { useState } from "react";
import { API_BASE } from "../services/api";

export type ArtworkType = "header" | "capsule" | "library" | "hero" | "logo";

interface SteamImageProps extends React.ImgHTMLAttributes<HTMLImageElement> {
  appId: number;
  artworkType?: ArtworkType;
  alt: string;
  fallbackUrl?: string;
}

const PLACEHOLDER_SVG = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='460' height='215' viewBox='0 0 460 215'><rect width='100%' height='100%' fill='%23171a21'/><text x='50%' y='50%' fill='%2366c0f4' font-family='sans-serif' font-size='16' text-anchor='middle' dy='.3em'>Steam Artwork</text></svg>";

function getSteamArtworkUrls(appId: number) {
  const base = `https://cdn.cloudflare.steamstatic.com/steam/apps/${appId}`;
  const akamaiBase = `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/${appId}`;

  return {
    header: `${base}/header.jpg`,
    capsule: `${base}/capsule_616x353.jpg`,
    library: `${base}/library_600x900.jpg`,
    hero: `${base}/library_hero.jpg`,
    page_bg: `${akamaiBase}/page_bg_generated_v6.jpg`,
    logo: `${base}/logo.png`,
    // Backend looks up a 1920px screenshot; used when a game has no hero art
    banner: `${API_BASE}/games/${appId}/banner`,
    // Cover address stored in the catalog; newer games need it
    cover: `${API_BASE}/games/${appId}/header`,
    placeholder: PLACEHOLDER_SVG,
  };
}

export function SteamImage({
  appId,
  artworkType = "header",
  alt,
  fallbackUrl,
  className = "",
  ...props
}: SteamImageProps) {
  const urls = getSteamArtworkUrls(appId);

  // Define fallback cascade
  const getInitialFallbackChain = (): string[] => {
    if (fallbackUrl && !fallbackUrl.includes("/header.jpg")) return [fallbackUrl, urls.hero, urls.page_bg, urls.capsule, PLACEHOLDER_SVG];
    switch (artworkType) {
      case "hero":
        return [urls.hero, urls.banner, urls.cover, urls.capsule, urls.header, urls.page_bg, PLACEHOLDER_SVG];
      case "library":
        return [urls.library, urls.capsule, urls.header, urls.cover, PLACEHOLDER_SVG];
      case "capsule":
        return [urls.capsule, urls.header, PLACEHOLDER_SVG];
      case "logo":
        return [urls.logo, PLACEHOLDER_SVG];
      case "header":
      default:
        return [urls.header, urls.cover, urls.capsule, PLACEHOLDER_SVG];
    }
  };

  const chain = getInitialFallbackChain();
  const [currentIndex, setCurrentIndex] = useState(0);

  const handleError = () => {
    if (currentIndex < chain.length - 1) {
      setCurrentIndex((prev) => prev + 1);
    }
  };

  return (
    <img
      src={chain[currentIndex]}
      alt={alt}
      loading="lazy"
      onError={handleError}
      className={className}
      {...props}
    />
  );
}
