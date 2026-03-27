interface Props {
  title: string;
  type: "music" | "video" | "clip";
  fileUrl: string;
  createdAt: string;
}

const typeIcons: Record<Props["type"], string> = {
  music: "🎵",
  video: "🎥",
  clip: "🎞️",
};

export default function AssetCard({ title, type, fileUrl, createdAt }: Props) {
  const date = new Date(createdAt).toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <div className="flex items-center gap-3 rounded-xl bg-[#16161f] p-3">
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#1e1e2e] text-lg">
        {typeIcons[type]}
      </span>

      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium text-[#e0e0e0]">{title}</p>
        <p className="text-xs text-[#8a8a9a]">{date}</p>
      </div>

      <a
        href={fileUrl}
        target="_blank"
        rel="noopener noreferrer"
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#6c5ce7]/20 text-[#a29bfe] transition-colors hover:bg-[#6c5ce7]/40"
      >
        ▶
      </a>
    </div>
  );
}
