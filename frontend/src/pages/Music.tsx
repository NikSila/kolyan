import { useState, useEffect } from "react";
import { getScripts, getMusic, generateMusic, uploadMusic, ApiError, deleteMusicAsset } from "../api/client";
import GenerateButton from "../components/GenerateButton";
import AssetCard from "../components/AssetCard";

interface Script {
  id: number;
  title: string;
}

interface Asset {
  id: number;
  type: string;
  title: string;
  file_url: string;
  created_at: string;
}

const COST = 25;

export default function Music() {
  const [scriptId, setScriptId] = useState<number | undefined>(undefined);
  const [scripts, setScripts] = useState<Script[]>([]);
  const [musicAssets, setMusicAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    Promise.all([getScripts(), getMusic()])
      .then(([scrs, music]) => {
        setScripts(scrs);
        setMusicAssets(music);
        if (scrs.length > 0 && scrs[0]) setScriptId(scrs[0].id);
      })
      .catch(() => setError("Не удалось загрузить данные"))
      .finally(() => setFetching(false));
  }, []);

  const handleGenerate = async () => {
    setLoading(true);
    setError("");

    try {
      const asset = await generateMusic({ script_id: scriptId, music_prompt: "", lyrics: "" });
      setMusicAssets((prev) => [asset, ...prev]);
    } catch (e) {
      if (e instanceof ApiError) {
        setError(e.message || "Ошибка генерации музыки");
      } else {
        setError("Ошибка генерации музыки");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteMusic = async (assetId: number) => {
    setError("");
    try {
      await deleteMusicAsset(assetId);
      setMusicAssets((prev) => prev.filter((a) => a.id !== assetId));
    } catch (e) {
      const message = e instanceof ApiError ? e.message : "Не удалось удалить музыку";
      setError(message);
    }
  };

  const handleUploadMusic = async (f: File | null) => {
    if (!f) return;
    setUploading(true);
    setError("");
    try {
      const asset = await uploadMusic(f);
      setMusicAssets((prev) => [asset, ...prev]);
    } catch (e) {
      const message = e instanceof ApiError ? e.message : "Не удалось загрузить музыку";
      setError(message);
    } finally {
      setUploading(false);
    }
  };

  const canGenerate = scriptId !== undefined;

  const inputClass =
    "w-full rounded-lg bg-[#1e1e2e] px-3 py-2.5 text-sm text-[#e0e0e0] placeholder-[#8a8a9a] outline-none ring-1 ring-[#2a2a3a] focus:ring-[#6c5ce7]";

  return (
    <div className="space-y-5">
      <h2 className="text-lg font-bold text-white">Музыка</h2>

      {error && (
        <p className="rounded-lg bg-red-500/10 px-3 py-2 text-xs text-red-400">
          {error}
        </p>
      )}

      <div className="space-y-3 rounded-xl bg-[#16161f] p-4">
        <select
          className={inputClass}
          value={scriptId ?? ""}
          onChange={(e) => setScriptId(Number(e.target.value))}
        >
          {scripts.length === 0 && (
            <option value="">Нет сценариев</option>
          )}
          {scripts.map((s) => (
            <option key={s.id} value={s.id}>
              {s.title}
            </option>
          ))}
        </select>

        <GenerateButton
          label="Сгенерировать музыку"
          cost={COST}
          onClick={handleGenerate}
          loading={loading}
          disabled={!canGenerate}
        />
        <label className="block rounded-lg bg-[#1e1e2e] px-3 py-2 text-xs text-[#a29bfe] cursor-pointer text-center">
          {uploading ? "Загрузка..." : "Загрузить свою музыку"}
          <input
            type="file"
            accept=".mp3,.wav,.m4a,.aac,.ogg,audio/*"
            className="hidden"
            onChange={(e) => handleUploadMusic(e.target.files?.[0] ?? null)}
          />
        </label>
      </div>

      <section>
        <h3 className="mb-3 text-sm font-semibold text-[#8a8a9a]">
          МОИ ТРЕКИ
        </h3>

        {fetching ? (
          <p className="text-center text-sm text-[#8a8a9a]">Загрузка…</p>
        ) : musicAssets.length === 0 ? (
          <p className="text-center text-sm text-[#8a8a9a]">
            Пока нет треков
          </p>
        ) : (
          <div className="space-y-2">
            {musicAssets.map((a) => (
              <AssetCard
                key={a.id}
                id={a.id}
                title={`${a.title.startsWith("Uploaded —") ? "[uploaded] " : "[generated] "}${a.title}`}
                type="music"
                fileUrl={a.file_url}
                createdAt={a.created_at}
                onDelete={handleDeleteMusic}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
