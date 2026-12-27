const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const base = (s: string) => s.replace(/\s*\((combo|large|regular|special)\)\s*$/i, "");

// Tries each folder in turn; the coloured box remains if none has the picture.
export default function Photo({ name, size = "h-44", first, rid }: { name: string; size?: string; first?: string; rid?: string }) {
  const sources = [rid && `/restaurants/${slug(rid)}.jpg`, first && `/photos/${first}.jpg`, `/dishes/${slug(base(name))}.jpg`,
    `/cuisines/${slug(name)}.jpg`, `/photos/${slug(name.replace(/\s*\(.*?\)/g, ""))}.jpg`].filter(Boolean) as string[];
  return (
    <span className={`relative block shrink-0 overflow-hidden rounded-xl bg-gradient-to-br from-brand to-black ${size}`}>
      <img key={sources.join()} className="absolute inset-0 h-full w-full object-cover" alt="" loading="lazy" src={sources[0]}
        onError={e => {
          const img = e.currentTarget;
          const next = Number(img.dataset.next ?? 1);
          if (next < sources.length) { img.dataset.next = String(next + 1); img.src = sources[next]; }
          else img.style.display = "none";
        }} />
    </span>
  );
}
