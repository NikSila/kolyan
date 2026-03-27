interface Props {
  id?: number;
  title: string;
  type: "music" | "video" | "clip";
  fileUrl: string;
  createdAt: string;
  onDelete?: (id: number) => void;
}

const typeIcons: Record<Props["type"], string> = {
  music: "🎵",
  video: "🎥",
  clip: "🎞️",
};

export default function AssetCard({ id, title, type, fileUrl, createdAt, onDelete }: Props) {
  const date = new Date(createdAt).toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <div className="relative space-y-2 rounded-xl bg-[#16161f] p-3">
      {onDelete && id !== undefined && (
        <button
          onClick={() => onDelete(id)}
          className="absolute right-2 top-2 flex h-7 w-7 items-center justify-center rounded-full bg-red-500/10 text-xs text-red-400 transition-colors hover:bg-red-500/25"
          title="Удалить"
        >
          ✕
        </button>
      )}
      <div className="flex items-center gap-3">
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
          title="Открыть в новой вкладке"
        >
          ↗
        </a>
      </div>

      {type === "music" ? (
        <audio controls className="w-full">
          <source src={fileUrl} />
          Your browser does not support audio playback.
        </audio>
      ) : (
        <video controls playsInline className="w-full rounded-lg bg-black">
          <source src={fileUrl} />
          Your browser does not support video playback.
        </video>
      )}
    </div>
  );
}
