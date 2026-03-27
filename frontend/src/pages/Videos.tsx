import { useState, useEffect } from "react";
import { getCharacters, getVideos, getScripts, generateVideo } from "../api/client";
import type { ScriptData } from "../api/client";
import GenerateButton from "../components/GenerateButton";
import AssetCard from "../components/AssetCard";

interface Character {
  id: number;
  name: string;
}

interface Asset {
  id: number;
  type: string;
  title: string;
  file_url: string;
  created_at: string;
}

const COST = 300;

export default function Videos() {
  const [mode, setMode] = useState<"script" | "custom">("script");
  const [scriptId, setScriptId] = useState<number | undefined>(undefined);
  const [scripts, setScripts] = useState<ScriptData[]>([]);
  const [prompt, setPrompt] = useState("");
  const [selectedCharIds, setSelectedCharIds] = useState<number[]>([]);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [videoAssets, setVideoAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([getCharacters(), getVideos(), getScripts()])
      .then(([chars, vids, scrs]) => {
        setCharacters(chars);
        setVideoAssets(vids);
        setScripts(scrs);
        if (scrs.length > 0 && scrs[0]) setScriptId(scrs[0].id);
      })
      .catch(() => setError("Не удалось загрузить данные"))
      .finally(() => setFetching(false));
  }, []);

  const toggleChar = (id: number) =>
    setSelectedCharIds((prev) =>
      prev.includes(id) ? prev.filter((c) => c !== id) : [...prev, id],
    );

  const selectedScript = scripts.find((s) => s.id === scriptId);

  const buildPromptFromScript = (s: ScriptData): string =>
    s.scenes.map((sc, i) => `Scene ${i + 1}: ${sc.description}`).join("\n");

  const handleGenerate = async () => {
    let finalPrompt = prompt.trim();
    if (mode === "script" && selectedScript) {
      finalPrompt = buildPromptFromScript(selectedScript);
    }
    if (!finalPrompt) return;

    setLoading(true);
    setError("");

    try {
      const asset = await generateVideo({
        prompt: finalPrompt,
        script_id: mode === "script" ? scriptId : undefined,
        character_ids: selectedCharIds,
      });
      setVideoAssets((prev) => [asset, ...prev]);
      if (mode === "custom") setPrompt("");
    } catch {
      setError("Ошибка генерации видео");
    } finally {
      setLoading(false);
    }
  };

  const canGenerate =
    mode === "script" ? scriptId !== undefined : prompt.trim().length > 0;

  const inputClass =
    "w-full rounded-lg bg-[#1e1e2e] px-3 py-2.5 text-sm text-[#e0e0e0] placeholder-[#8a8a9a] outline-none ring-1 ring-[#2a2a3a] focus:ring-[#6c5ce7]";

  return (
    <div className="space-y-5">
      <h2 className="text-lg font-bold text-white">Видео</h2>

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
          <>
            <select
              className={inputClass}
              value={scriptId ?? ""}
              onChange={(e) => setScriptId(Number(e.target.value))}
            >
              {scripts.length === 0 && <option value="">Нет сценариев</option>}
              {scripts.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title} ({s.scenes.length} сцен)
                </option>
              ))}
            </select>
            {selectedScript && (
              <div className="space-y-1.5 rounded-lg bg-[#0a0a0f] p-2.5">
                <p className="text-[10px] font-semibold text-[#6c5ce7]">
                  Сцены из сценария:
                </p>
                {selectedScript.scenes.map((sc, i) => (
                  <p key={i} className="text-xs text-[#8a8a9a]">
                    {i + 1}. {sc.description.slice(0, 80)}…
                  </p>
                ))}
              </div>
            )}
          </>
        ) : (
          <textarea
            className={`${inputClass} min-h-[80px] resize-none`}
            placeholder="Опиши, что должно быть в видео…"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
          />
        )}

        {characters.length > 0 && (
          <div>
            <p className="mb-1.5 text-xs text-[#8a8a9a]">
              Персонажи (референсы)
            </p>
            <div className="flex flex-wrap gap-2">
              {characters.map((c) => (
                <button
                  key={c.id}
                  onClick={() => toggleChar(c.id)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                    selectedCharIds.includes(c.id)
                      ? "bg-[#6c5ce7] text-white"
                      : "bg-[#1e1e2e] text-[#8a8a9a]"
                  }`}
                >
                  {c.name}
                </button>
              ))}
            </div>
          </div>
        )}

        <GenerateButton
          label="Сгенерировать видео"
          cost={COST}
          onClick={handleGenerate}
          loading={loading}
          disabled={!canGenerate}
        />
      </div>

      <section>
        <h3 className="mb-3 text-sm font-semibold text-[#8a8a9a]">
          МОИ ВИДЕО
        </h3>

        {fetching ? (
          <p className="text-center text-sm text-[#8a8a9a]">Загрузка…</p>
        ) : videoAssets.length === 0 ? (
          <p className="text-center text-sm text-[#8a8a9a]">
            Пока нет видео
          </p>
        ) : (
          <div className="space-y-2">
            {videoAssets.map((a) => (
              <AssetCard
                key={a.id}
                title={a.title}
                type="video"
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
