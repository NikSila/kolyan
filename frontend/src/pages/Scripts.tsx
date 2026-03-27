import { useState, useEffect } from "react";
import { getCharacters, getScripts, generateScript, deleteScript } from "../api/client";
import type { ScriptData } from "../api/client";
import { useLanguage } from "../hooks/useLanguage";
import GenerateButton from "../components/GenerateButton";

interface Character {
  id: number;
  name: string;
}

const styles = [
  { value: "cinematic", label: "Кинематограф" },
  { value: "comedy", label: "Комедия" },
  { value: "action", label: "Экшн" },
  { value: "drama", label: "Драма" },
  { value: "music_video", label: "Музыкальный клип" },
  { value: "horror", label: "Хоррор" },
] as const;


const COST = 10;

export default function Scripts() {
  const [prompt, setPrompt] = useState("");
  const [style, setStyle] = useState("cinematic");
  const { language } = useLanguage();
  const [selectedCharIds, setSelectedCharIds] = useState<number[]>([]);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [scripts, setScripts] = useState<ScriptData[]>([]);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([getCharacters(), getScripts()])
      .then(([chars, scrs]) => {
        setCharacters(chars);
        setScripts(scrs);
      })
      .catch(() => setError("Не удалось загрузить данные"))
      .finally(() => setFetching(false));
  }, []);

  const toggleChar = (id: number) =>
    setSelectedCharIds((prev) =>
      prev.includes(id) ? prev.filter((c) => c !== id) : [...prev, id],
    );

  const handleGenerate = async () => {
    if (!prompt.trim()) return;
    setLoading(true);
    setError("");

    try {
      const script = await generateScript({
        prompt: prompt.trim(),
        style,
        language,
        character_ids: selectedCharIds,
      });
      setScripts((prev) => [script, ...prev]);
      setExpandedId(script.id);
      setPrompt("");
    } catch {
      setError("Ошибка генерации сценария");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteScript(id);
      setScripts((prev) => prev.filter((s) => s.id !== id));
      if (expandedId === id) setExpandedId(null);
    } catch {
      setError("Не удалось удалить сценарий");
    }
  };

  const selectClass =
    "w-full rounded-lg bg-[#1e1e2e] px-3 py-2.5 text-sm text-[#e0e0e0] outline-none ring-1 ring-[#2a2a3a] focus:ring-[#6c5ce7]";

  return (
    <div className="space-y-5">
      <h2 className="text-lg font-bold text-white">Сценарий</h2>

      {error && (
        <p className="rounded-lg bg-red-500/10 px-3 py-2 text-xs text-red-400">
          {error}
        </p>
      )}

      <div className="space-y-3 rounded-xl bg-[#16161f] p-4">
        <textarea
          className={`${selectClass} min-h-[80px] resize-none`}
          placeholder="Опиши свою идею для клипа…"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
        />

        <select
          className={selectClass}
          value={style}
          onChange={(e) => setStyle(e.target.value)}
        >
          {styles.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>

        {characters.length > 0 && (
          <div>
            <p className="mb-1.5 text-xs text-[#8a8a9a]">Персонажи</p>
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
          label="Сгенерировать сценарий"
          cost={COST}
          onClick={handleGenerate}
          loading={loading}
          disabled={!prompt.trim()}
        />
      </div>

      <section>
        <h3 className="mb-3 text-sm font-semibold text-[#8a8a9a]">
          МОИ СЦЕНАРИИ
        </h3>

        {fetching ? (
          <p className="text-center text-sm text-[#8a8a9a]">Загрузка…</p>
        ) : scripts.length === 0 ? (
          <p className="text-center text-sm text-[#8a8a9a]">
            Пока нет сценариев
          </p>
        ) : (
          <div className="space-y-2">
            {scripts.map((s) => {
              const open = expandedId === s.id;
              return (
                <div key={s.id} className="rounded-xl bg-[#16161f] overflow-hidden">
                  <button
                    onClick={() => setExpandedId(open ? null : s.id)}
                    className="flex w-full items-center justify-between p-3 text-left"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium text-[#e0e0e0]">{s.title}</p>
                      <div className="mt-1 flex items-center gap-3 text-xs text-[#8a8a9a]">
                        <span>🎬 {s.scenes.length} сцен</span>
                        <span>🎨 {s.style}</span>
                      </div>
                    </div>
                    <span className="ml-2 text-[#8a8a9a]">{open ? "▲" : "▼"}</span>
                  </button>

                  {open && (
                    <div className="space-y-3 border-t border-[#1e1e2e] px-3 pb-3 pt-2">
                      {s.scenes.map((scene, i) => (
                        <div key={i} className="rounded-lg bg-[#0a0a0f] p-2.5">
                          <p className="mb-1 text-[10px] font-semibold text-[#6c5ce7]">
                            Сцена {i + 1} · {scene.duration}
                          </p>
                          <p className="text-xs leading-relaxed text-[#e0e0e0]">
                            {scene.description}
                          </p>
                        </div>
                      ))}

                      {s.lyrics && (
                        <div className="rounded-lg bg-[#0a0a0f] p-2.5">
                          <p className="mb-1 text-[10px] font-semibold text-[#6c5ce7]">Текст песни</p>
                          <p className="whitespace-pre-wrap text-xs italic text-[#e0e0e0]">
                            {s.lyrics}
                          </p>
                        </div>
                      )}

                      {s.music_prompt && (
                        <div className="rounded-lg bg-[#0a0a0f] p-2.5">
                          <p className="mb-1 text-[10px] font-semibold text-[#6c5ce7]">Промпт музыки</p>
                          <p className="text-xs text-[#8a8a9a]">{s.music_prompt}</p>
                        </div>
                      )}

                      <button
                        onClick={() => handleDelete(s.id)}
                        className="w-full rounded-lg bg-red-500/10 py-2 text-xs font-medium text-red-400 transition-colors active:bg-red-500/20"
                      >
                        Удалить сценарий
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
