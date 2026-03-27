import { useState, useEffect } from "react";
import {
  getCharacters,
  getVideos,
  getScripts,
  generateVideosFromScriptAsync,
  getVideoJob,
  deleteVideoAsset,
  ApiError,
} from "../api/client";
import type { ScriptData } from "../api/client";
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
  script_id: number | null;
  created_at: string;
}

const COST = 100;

function jobStorageKey(scriptId: number): string {
  return `kolyan:lastVideoJob:${scriptId}`;
}

function loadSavedJobId(scriptId: number): number | null {
  try {
    const raw = localStorage.getItem(jobStorageKey(scriptId));
    if (!raw) return null;
    const n = Number(raw);
    return Number.isFinite(n) ? n : null;
  } catch {
    return null;
  }
}

function saveJobId(scriptId: number, jobId: number): void {
  try {
    localStorage.setItem(jobStorageKey(scriptId), String(jobId));
  } catch {
    // ignore
  }
}

export default function Videos() {
  const [scriptId, setScriptId] = useState<number | undefined>(undefined);
  const [sceneCountForVideo, setSceneCountForVideo] = useState<number>(4);
  const [scripts, setScripts] = useState<ScriptData[]>([]);
  const [selectedCharIds, setSelectedCharIds] = useState<number[]>([]);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [videoAssets, setVideoAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(false);
  const [sceneLoadingIdx, setSceneLoadingIdx] = useState<number | null>(null);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  const [jobStatusText, setJobStatusText] = useState("");
  const [currentJobId, setCurrentJobId] = useState<number | null>(null);

  useEffect(() => {
    Promise.all([getCharacters(), getVideos(), getScripts()])
      .then(([chars, vids, scrs]) => {
        setCharacters(chars);
        setVideoAssets(vids);
        setScripts(scrs);
        if (scrs.length > 0 && scrs[0]) {
          setScriptId(scrs[0].id);
          setSceneCountForVideo(Math.min(4, Math.max(1, scrs[0].scenes.length)));
        }
      })
      .catch(() => setError("Не удалось загрузить данные"))
      .finally(() => setFetching(false));
  }, []);

  useEffect(() => {
    const current = scripts.find((s) => s.id === scriptId);
    if (!current) return;
    const maxScenes = Math.max(1, current.scenes.length);
    setSceneCountForVideo((prev) => Math.min(Math.max(1, prev), maxScenes));
  }, [scriptId, scripts]);

  // Restore last job id after reload / script switch.
  useEffect(() => {
    if (!scriptId) return;
    const saved = loadSavedJobId(scriptId);
    setCurrentJobId(saved);
  }, [scriptId]);

  // Poll current job (restored or newly started).
  useEffect(() => {
    if (!scriptId) return;
    if (!currentJobId) return;

    let cancelled = false;

    const tick = async () => {
      try {
        const current = await getVideoJob(currentJobId);
        if (cancelled) return;

        if (current.status === "queued" || current.status === "running") {
          setJobStatusText(
            `Генерация: ${current.completed_scenes}/${current.total_scenes} сцен`,
          );
          setError("");
          return;
        }
        if (current.status === "done") {
          setJobStatusText("Готово");
          setError("");
          const vids = await getVideos();
          if (!cancelled) setVideoAssets(vids);
          return;
        }
        if (current.status === "failed") {
          setJobStatusText("");
          setError(current.error_message || "Ошибка генерации видео");
        }
      } catch {
        // If job is gone, ignore.
      }
    };

    // initial + polling
    tick();
    const interval = window.setInterval(tick, 4000);
    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, [scriptId, currentJobId]);

  const handleDeleteVideo = async (assetId: number) => {
    try {
      await deleteVideoAsset(assetId);
      setVideoAssets((prev) => prev.filter((a) => a.id !== assetId));
    } catch (e) {
      const message = e instanceof ApiError ? e.message : "Не удалось удалить видео";
      setError(message);
    }
  };

  const toggleChar = (id: number) =>
    setSelectedCharIds((prev) =>
      prev.includes(id) ? prev.filter((c) => c !== id) : [...prev, id],
    );

  const selectedScript = scripts.find((s) => s.id === scriptId);
  const mainCharacterId = selectedCharIds[0] ?? null;

  const hasSceneVideo = (sceneIdx: number): boolean => {
    if (!selectedScript) return false;
    const marker = `${sceneIdx + 1}/${selectedScript.scenes.length} ·`;
    return videoAssets.some(
      (a) => a.script_id === selectedScript.id && a.title.includes(marker),
    );
  };

  const missingSceneIndicesForFirstN = (): number[] => {
    if (!selectedScript) return [];
    const n = Math.min(sceneCountForVideo, selectedScript.scenes.length);
    const missing: number[] = [];
    for (let i = 0; i < n; i += 1) {
      if (!hasSceneVideo(i)) missing.push(i);
    }
    return missing;
  };

  const handleGenerateAllScenes = async () => {
    if (!selectedScript || loading) return;
    const missing = missingSceneIndicesForFirstN();
    if (missing.length === 0) {
      setError("");
      setJobStatusText("Ничего генерить не нужно: все выбранные сцены уже с видео");
      return;
    }
    setLoading(true);
    setError("");
    setJobStatusText("");
    try {
      const job = await generateVideosFromScriptAsync({
        script_id: selectedScript.id,
        character_ids: selectedCharIds,
        scene_indices: missing,
      });
      saveJobId(selectedScript.id, job.id);
      setCurrentJobId(job.id);
      setJobStatusText(`Запущено: 0/${missing.length} сцен`);

      while (true) {
        await new Promise((r) => setTimeout(r, 4000));
        const current = await getVideoJob(job.id);
        setJobStatusText(
          `Генерация: ${current.completed_scenes}/${current.total_scenes} сцен`,
        );
        if (current.status === "done") {
          const vids = await getVideos();
          setVideoAssets(vids);
          setJobStatusText("Готово: недостающие сцены сгенерированы");
          break;
        }
        if (current.status === "failed") {
          setError(current.error_message || "Ошибка генерации сцен из сценария");
          setJobStatusText("");
          break;
        }
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 402 && selectedScript) {
        const missingCount = missing.length;
        setError(
          `Недостаточно баланса: нужно ${missingCount * COST} ₽`,
        );
      } else if (e instanceof ApiError) {
        setError(e.message || "Ошибка генерации сцен из сценария");
      } else {
        setError("Ошибка генерации сцен из сценария");
      }
      setJobStatusText("");
    } finally {
      setLoading(false);
    }
  };

  const handleRegenerateScene = async (sceneIdx: number) => {
    if (!selectedScript || loading || sceneLoadingIdx !== null) return;
    setSceneLoadingIdx(sceneIdx);
    setError("");
    setJobStatusText("");
    try {
      const job = await generateVideosFromScriptAsync({
        script_id: selectedScript.id,
        character_ids: selectedCharIds,
        scene_indices: [sceneIdx],
      });
      saveJobId(selectedScript.id, job.id);
      setCurrentJobId(job.id);
      setJobStatusText("Перегенерация сцены запущена");
      while (true) {
        await new Promise((r) => setTimeout(r, 3000));
        const current = await getVideoJob(job.id);
        if (current.status === "done") {
          const vids = await getVideos();
          setVideoAssets(vids);
          setJobStatusText("Сцена перегенерирована");
          break;
        }
        if (current.status === "failed") {
          setError(current.error_message || "Ошибка перегенерации сцены");
          setJobStatusText("");
          break;
        }
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 402) {
        setError(`Недостаточно баланса: нужно ${COST} ₽ на сцену`);
      } else {
        setError("Ошибка перегенерации сцены");
      }
      setJobStatusText("");
    } finally {
      setSceneLoadingIdx(null);
    }
  };

  const canGenerate =
    scriptId !== undefined;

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
      {jobStatusText && (
        <p className="rounded-lg bg-[#6c5ce7]/10 px-3 py-2 text-xs text-[#a29bfe]">
          {jobStatusText}
        </p>
      )}

      <div className="space-y-3 rounded-xl bg-[#16161f] p-4">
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
          <div className="space-y-2 rounded-lg bg-[#0a0a0f] p-2.5">
            <div className="flex items-center justify-between gap-2">
              <p className="text-[10px] font-semibold text-[#6c5ce7]">
                Сцены из сценария:
              </p>
              <div className="flex items-center gap-2">
                <span className="text-[10px] text-[#8a8a9a]">Сколько сцен генерировать</span>
                <select
                  className="rounded-md bg-[#1e1e2e] px-2 py-1 text-[10px] text-[#e0e0e0] outline-none ring-1 ring-[#2a2a3a] focus:ring-[#6c5ce7]"
                  value={sceneCountForVideo}
                  onChange={(e) => setSceneCountForVideo(Number(e.target.value))}
                >
                  {Array.from(
                    { length: Math.max(1, selectedScript.scenes.length) },
                    (_, idx) => idx + 1,
                  ).map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </div>
              <button
                onClick={handleGenerateAllScenes}
                disabled={loading || !canGenerate}
                className="rounded-md bg-[#6c5ce7]/20 px-2 py-1 text-[10px] font-medium text-[#a29bfe] disabled:opacity-60"
              >
                {loading
                  ? "Генерация…"
                  : `Сгенерировать первые ${sceneCountForVideo} сцен`}
              </button>
            </div>
            <p className="text-[10px] text-[#8a8a9a]">
              Стоимость за недостающие: {missingSceneIndicesForFirstN().length * COST} ₽
            </p>
            {selectedScript.scenes.map((sc, i) => (
              <div key={i} className="rounded-md bg-[#12121a] p-2">
                <p className="mb-1 text-xs text-[#8a8a9a]">
                  {i + 1}. {sc.description.slice(0, 110)}…
                </p>
                <div className="flex items-center justify-between">
                  <span
                    className={`text-[10px] ${
                      hasSceneVideo(i) ? "text-emerald-400" : "text-[#8a8a9a]"
                    }`}
                  >
                    {hasSceneVideo(i) ? "Видео есть" : "Нет видео"}
                  </span>
                  <button
                    onClick={() => handleRegenerateScene(i)}
                    disabled={sceneLoadingIdx !== null}
                    className="rounded-md bg-[#1e1e2e] px-2 py-1 text-[10px] text-[#a29bfe] disabled:opacity-60"
                  >
                    {sceneLoadingIdx === i ? "Regenerating…" : "Regenerate"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {characters.length > 0 && (
          <div>
            <p className="mb-1.5 text-xs text-[#8a8a9a]">
              Персонажи (референсы)
            </p>
            <p className="mb-2 text-[10px] text-[#8a8a9a]">
              Важно: картинка-референс используется только для 1-го (MAIN) персонажа.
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
                  {mainCharacterId === c.id ? " · MAIN" : ""}
                </button>
              ))}
            </div>
          </div>
        )}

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
                id={a.id}
                title={a.title}
                type="video"
                fileUrl={a.file_url}
                createdAt={a.created_at}
                onDelete={handleDeleteVideo}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
