import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { getVideos, getMusic, getClips, assembleClip, deleteClipAsset } from "../api/client";
import GenerateButton from "../components/GenerateButton";
import AssetCard from "../components/AssetCard";

interface Asset {
  id: number;
  type: string;
  title: string;
  file_url: string;
  created_at: string;
}

const COST = 5;

export default function Clips() {
  const navigate = useNavigate();
  const [videoAssets, setVideoAssets] = useState<Asset[]>([]);
  const [musicAssets, setMusicAssets] = useState<Asset[]>([]);
  const [clips, setClips] = useState<Asset[]>([]);
  const [selectedVideoIds, setSelectedVideoIds] = useState<number[]>([]);
  const [selectedMusicId, setSelectedMusicId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([getVideos(), getMusic(), getClips()])
      .then(([vids, music, clps]) => {
        setVideoAssets(vids);
        setMusicAssets(music);
        setClips(clps);
        if (music.length > 0 && music[0]) setSelectedMusicId(music[0].id);
      })
      .catch(() => setError("Не удалось загрузить данные"))
      .finally(() => setFetching(false));
  }, []);

  const handleDeleteClip = async (assetId: number) => {
    setError("");
    try {
      await deleteClipAsset(assetId);
      setClips((prev) => prev.filter((a) => a.id !== assetId));
    } catch {
      setError("Не удалось удалить клип");
    }
  };

  const toggleVideo = (id: number) =>
    setSelectedVideoIds((prev) =>
      prev.includes(id) ? prev.filter((v) => v !== id) : [...prev, id],
    );

  const handleAssemble = async () => {
    if (selectedVideoIds.length === 0) return;
    setLoading(true);
    setError("");

    try {
      const clip = await assembleClip({
        video_ids: selectedVideoIds,
        music_id: selectedMusicId,
      });
      setClips((prev) => [clip, ...prev]);
      setSelectedVideoIds([]);
    } catch {
      setError("Ошибка сборки клипа");
    } finally {
      setLoading(false);
    }
  };

  const hasEnoughVideos = videoAssets.length >= 2;
  const hasMusic = musicAssets.length > 0;
  const canAssemble = selectedVideoIds.length > 0;

  const inputClass =
    "w-full rounded-lg bg-[#1e1e2e] px-3 py-2.5 text-sm text-[#e0e0e0] outline-none ring-1 ring-[#2a2a3a] focus:ring-[#6c5ce7]";

  return (
    <div className="space-y-5">
      <h2 className="text-lg font-bold text-white">Сборка клипа</h2>

      {error && (
        <p className="rounded-lg bg-red-500/10 px-3 py-2 text-xs text-red-400">
          {error}
        </p>
      )}

      <div className="space-y-3 rounded-xl bg-[#16161f] p-4">
        <div className="rounded-lg bg-[#0a0a0f] p-3">
          <p className="mb-2 text-xs font-semibold text-[#6c5ce7]">Готовность к сборке</p>
          <div className="space-y-1 text-xs">
            <p className={hasEnoughVideos ? "text-emerald-400" : "text-[#8a8a9a]"}>
              {hasEnoughVideos ? "✓ Видео готовы" : "• Нужны минимум 2 видео-сцены"}
            </p>
            <p className={hasMusic ? "text-emerald-400" : "text-[#8a8a9a]"}>
              {hasMusic ? "✓ Музыка доступна (опционально)" : "• Музыка не обязательна"}
            </p>
          </div>
          {(!hasEnoughVideos || !hasMusic) && (
            <div className="mt-2 flex gap-2">
              {!hasEnoughVideos && (
                <button
                  onClick={() => navigate("/videos")}
                  className="rounded-lg bg-[#1e1e2e] px-3 py-1.5 text-xs text-[#a29bfe]"
                >
                  Перейти в Видео
                </button>
              )}
              <button
                onClick={() => navigate("/music")}
                className="rounded-lg bg-[#1e1e2e] px-3 py-1.5 text-xs text-[#a29bfe]"
              >
                Перейти в Музыку
              </button>
            </div>
          )}
        </div>

        {/* Video selection */}
        <div>
          <p className="mb-1.5 text-xs text-[#8a8a9a]">
            Видео ({selectedVideoIds.length} выбрано)
          </p>
          {videoAssets.length < 2 ? (
            <p className="text-xs text-[#8a8a9a]">
              Сначала сгенерируй минимум 2 видео-сцены
            </p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {videoAssets.map((v) => (
                <button
                  key={v.id}
                  onClick={() => toggleVideo(v.id)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                    selectedVideoIds.includes(v.id)
                      ? "bg-[#6c5ce7] text-white"
                      : "bg-[#1e1e2e] text-[#8a8a9a]"
                  }`}
                >
                  🎥 {v.title.slice(0, 30)}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Music selection */}
        <div>
          <p className="mb-1.5 text-xs text-[#8a8a9a]">Музыка (опционально)</p>
          <select
            className={inputClass}
            value={selectedMusicId ?? ""}
            onChange={(e) => setSelectedMusicId(e.target.value ? Number(e.target.value) : null)}
          >
            <option value="">Без музыки (сохранить оригинальные диалоги)</option>
            {musicAssets.map((m) => (
              <option key={m.id} value={m.id}>
                🎵 {m.title}
              </option>
            ))}
          </select>
        </div>

        <GenerateButton
          label="Собрать клип"
          cost={COST}
          onClick={handleAssemble}
          loading={loading}
          disabled={!canAssemble}
        />
      </div>

      <section>
        <h3 className="mb-3 text-sm font-semibold text-[#8a8a9a]">
          МОИ КЛИПЫ
        </h3>

        {fetching ? (
          <p className="text-center text-sm text-[#8a8a9a]">Загрузка…</p>
        ) : clips.length === 0 ? (
          <p className="text-center text-sm text-[#8a8a9a]">
            Пока нет клипов
          </p>
        ) : (
          <div className="space-y-2">
            {clips.map((a) => (
              <AssetCard
                key={a.id}
                id={a.id}
                title={a.title}
                type="clip"
                fileUrl={a.file_url}
                createdAt={a.created_at}
                onDelete={handleDeleteClip}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
