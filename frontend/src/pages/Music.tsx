import { useState, useEffect } from "react";
import { getScripts, getMusic, generateMusic } from "../api/client";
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

const COST = 15;

export default function Music() {
  const [mode, setMode] = useState<"script" | "custom">("script");
  const [scriptId, setScriptId] = useState<number | undefined>(undefined);
  const [musicPrompt, setMusicPrompt] = useState("");
  const [lyrics, setLyrics] = useState("");
  const [scripts, setScripts] = useState<Script[]>([]);
  const [musicAssets, setMusicAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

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
      const body =
        mode === "script"
          ? { script_id: scriptId, music_prompt: "", lyrics: "" }
          : { music_prompt: musicPrompt.trim(), lyrics: lyrics.trim() };

      const asset = await generateMusic(body);
      setMusicAssets((prev) => [asset, ...prev]);
    } catch {
      setError("Ошибка генерации музыки");
    } finally {
      setLoading(false);
    }
  };

  const canGenerate =
    mode === "script" ? scriptId !== undefined : musicPrompt.trim().length > 0;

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
        <div className="flex gap-2">
          {(["script", "custom"] as const).map((m) => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className={`flex-1 rounded-lg py-2 text-xs font-medium transition-colors ${
                mode === m
                  ? "bg-[#6c5ce7] text-white"
                  : "bg-[#1e1e2e] text-[#8a8a9a]"
              }`}
            >
              {m === "script" ? "Из сценария" : "Свой промпт"}
            </button>
          ))}
        </div>

        {mode === "script" ? (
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
        ) : (
          <>
            <input
              className={inputClass}
              placeholder="Описание музыки (жанр, настроение…)"
              value={musicPrompt}
              onChange={(e) => setMusicPrompt(e.target.value)}
            />
            <textarea
              className={`${inputClass} min-h-[60px] resize-none`}
              placeholder="Текст песни (необязательно)"
              value={lyrics}
              onChange={(e) => setLyrics(e.target.value)}
            />
          </>
        )}

        <GenerateButton
          label="Сгенерировать музыку"
          cost={COST}
          onClick={handleGenerate}
          loading={loading}
          disabled={!canGenerate}
        />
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
                title={a.title}
                type="music"
                fileUrl={a.file_url}
                createdAt={a.created_at}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
