interface Props {
  id: number;
  name: string;
  description: string;
  imageUrl: string | null;
  isDefault: boolean;
  onDelete?: (id: number) => void;
}

export default function CharacterCard({
  id,
  name,
  description,
  imageUrl,
  isDefault,
  onDelete,
}: Props) {
  return (
    <div className="relative overflow-hidden rounded-xl bg-[#16161f] p-3">
      <div className="flex gap-3">
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={name}
            className="h-16 w-16 shrink-0 rounded-lg object-cover"
          />
        ) : (
          <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-lg bg-[#1e1e2e] text-2xl text-[#8a8a9a]">
            👤
          </div>
        )}

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <p className="truncate text-sm font-semibold text-[#e0e0e0]">
              {name}
            </p>
            {isDefault && (
              <span className="shrink-0 rounded-full bg-[#6c5ce7]/20 px-2 py-0.5 text-[10px] font-medium text-[#a29bfe]">
                default
              </span>
            )}
          </div>
          <p className="mt-0.5 line-clamp-2 text-xs text-[#8a8a9a]">
            {description || "Без описания"}
          </p>
        </div>
      </div>

      {!isDefault && onDelete && (
        <button
          onClick={() => onDelete(id)}
          className="absolute right-2 top-2 flex h-6 w-6 items-center justify-center rounded-full bg-red-500/10 text-xs text-red-400 transition-colors hover:bg-red-500/25"
        >
          ✕
        </button>
      )}
    </div>
  );
}
