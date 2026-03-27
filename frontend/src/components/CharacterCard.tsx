import { useEffect, useState } from "react";

interface Props {
  id: number;
  name: string;
  description: string;
  styleKeywords: string;
  imageUrl: string | null;
  isDefault: boolean;
  onDelete?: (id: number) => void;
  onDescribe?: (id: number) => void;
  onUpdate?: (id: number, data: { description: string; style_keywords: string }) => Promise<void> | void;
  onRegenerateImage?: (id: number) => Promise<void> | void;
  describing?: boolean;
}

export default function CharacterCard({
  id,
  name,
  description,
  styleKeywords,
  imageUrl,
  isDefault,
  onDelete,
  onDescribe,
  onUpdate,
  onRegenerateImage,
  describing = false,
}: Props) {
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [regenLoading, setRegenLoading] = useState(false);

  const [draftDescription, setDraftDescription] = useState(description);
  const [draftStyleKeywords, setDraftStyleKeywords] = useState(styleKeywords);

  useEffect(() => {
    if (!editing) {
      setDraftDescription(description);
      setDraftStyleKeywords(styleKeywords);
    }
  }, [editing, description, styleKeywords]);

  const canEdit = !isDefault && !!onUpdate;
  const canRegenerate = !isDefault && !!onRegenerateImage;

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

      <div className="absolute right-2 top-2 flex items-center gap-1">
        {onDescribe && imageUrl && (
          <button
            onClick={() => onDescribe(id)}
            disabled={describing}
            className="rounded-md bg-[#6c5ce7]/15 px-2 py-1 text-[10px] text-[#a29bfe] disabled:opacity-60"
          >
            {describing ? "AI…" : "AI"}
          </button>
        )}
        {onDelete && !isDefault && (
          <button
            onClick={() => onDelete(id)}
            className="flex h-6 w-6 items-center justify-center rounded-full bg-red-500/10 text-xs text-red-400 transition-colors hover:bg-red-500/25"
          >
            ✕
          </button>
        )}
        {canEdit && (
          <button
            onClick={() => setEditing((v) => !v)}
            className="rounded-md bg-[#6c5ce7]/15 px-2 py-1 text-[10px] text-[#a29bfe] transition-colors hover:bg-[#6c5ce7]/25"
          >
            {editing ? "Готово" : "Edit"}
          </button>
        )}
      </div>

      {editing && canEdit && (
        <div className="mt-3 space-y-2 rounded-lg bg-[#0a0a0f] p-2">
          <textarea
            className="w-full min-h-[60px] resize-none rounded-lg bg-[#16161f] px-2 py-1 text-xs text-[#e0e0e0] ring-1 ring-[#2a2a3a]"
            value={draftDescription}
            onChange={(e) => setDraftDescription(e.target.value)}
            placeholder="Описание персонажа"
          />
          <input
            className="w-full rounded-lg bg-[#16161f] px-2 py-1 text-xs text-[#e0e0e0] ring-1 ring-[#2a2a3a]"
            value={draftStyleKeywords}
            onChange={(e) => setDraftStyleKeywords(e.target.value)}
            placeholder="style_keywords (comma-separated)"
          />
          <div className="flex gap-2">
            {canRegenerate && (
              <button
                onClick={async () => {
                  setRegenLoading(true);
                  try {
                    // Ensure regeneration uses the latest drafts.
                    await onUpdate?.(id, {
                      description: draftDescription,
                      style_keywords: draftStyleKeywords,
                    });
                    await onRegenerateImage?.(id);
                  } finally {
                    setRegenLoading(false);
                  }
                }}
                disabled={regenLoading || saving}
                className="flex-1 rounded-md bg-[#6c5ce7]/20 px-2 py-1 text-[10px] font-medium text-[#a29bfe] disabled:opacity-60"
              >
                {regenLoading ? "Генерирую…" : "Картинка по описанию"}
              </button>
            )}
            <button
              onClick={async () => {
                setSaving(true);
                try {
                  await onUpdate?.(id, {
                    description: draftDescription,
                    style_keywords: draftStyleKeywords,
                  });
                  setEditing(false);
                } finally {
                  setSaving(false);
                }
              }}
              disabled={saving}
              className="flex-1 rounded-md bg-[#6c5ce7] px-2 py-1 text-[10px] font-medium text-white disabled:opacity-60"
            >
              {saving ? "Сохраняю…" : "Сохранить"}
            </button>
          </div>
          <p className="text-[10px] text-[#8a8a9a]">
            Важно: «Картинка по описанию» перезапишет reference-фото персонажа.
          </p>
        </div>
      )}
    </div>
  );
}
