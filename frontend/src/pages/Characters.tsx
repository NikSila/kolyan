import { useState, useEffect, useCallback } from "react";
import {
  getCharacters,
  createCharacter,
  uploadCharacterImage,
  describeCharacter,
  updateCharacter,
  generateCharacterImageFromDescription,
  deleteCharacter,
  ApiError,
} from "../api/client";
import CharacterCard from "../components/CharacterCard";

interface Character {
  id: number;
  name: string;
  description: string;
  style_keywords: string;
  image_url: string | null;
  is_default: boolean;
  created_at: string;
}

export default function Characters() {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [styleKeywords, setStyleKeywords] = useState("");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [describingId, setDescribingId] = useState<number | null>(null);
  const [error, setError] = useState("");

  const fetchCharacters = useCallback(() => {
    setLoading(true);
    getCharacters()
      .then(setCharacters)
      .catch(() => setError("Не удалось загрузить персонажей"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    fetchCharacters();
  }, [fetchCharacters]);

  const handleCreate = async () => {
    if (!name.trim()) return;
    setSubmitting(true);
    setError("");

    try {
      const char = await createCharacter({
        name: name.trim(),
        description: description.trim(),
        style_keywords: styleKeywords.trim(),
      });

      if (imageFile) {
        await uploadCharacterImage(char.id, imageFile);
      }

      setName("");
      setDescription("");
      setStyleKeywords("");
      setImageFile(null);
      setShowForm(false);
      fetchCharacters();
    } catch (e) {
      const message =
        e instanceof ApiError ? e.message : "Ошибка при создании персонажа";
      setError(message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteCharacter(id);
      setCharacters((prev) => prev.filter((c) => c.id !== id));
    } catch (e) {
      const message =
        e instanceof ApiError ? e.message : "Не удалось удалить персонажа";
      setError(message);
    }
  };

  const handleDescribe = async (id: number) => {
    setError("");
    setDescribingId(id);
    try {
      const updated = await describeCharacter(id);
      setCharacters((prev) =>
        prev.map((c) => (c.id === id ? { ...c, ...updated } : c)),
      );
    } catch (e) {
      const message =
        e instanceof ApiError ? e.message : "Не удалось сгенерировать описание";
      setError(message);
    } finally {
      setDescribingId(null);
    }
  };

  const handleUpdate = async (id: number, data: { description: string; style_keywords: string }) => {
    try {
      const updated = await updateCharacter(id, data);
      setCharacters((prev) => prev.map((c) => (c.id === id ? { ...c, ...updated } : c)));
    } catch (e) {
      const message =
        e instanceof ApiError ? e.message : "Не удалось обновить персонажа";
      setError(message);
      throw e;
    }
  };

  const handleRegenerateImage = async (id: number) => {
    setError("");
    try {
      const updated = await generateCharacterImageFromDescription(id);
      setCharacters((prev) => prev.map((c) => (c.id === id ? { ...c, ...updated } : c)));
    } catch (e) {
      const message =
        e instanceof ApiError ? e.message : "Не удалось сгенерировать картинку";
      setError(message);
      throw e;
    }
  };

  const inputClass =
    "w-full rounded-lg bg-[#1e1e2e] px-3 py-2.5 text-sm text-[#e0e0e0] placeholder-[#8a8a9a] outline-none ring-1 ring-[#2a2a3a] focus:ring-[#6c5ce7]";

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-white">Персонажи</h2>
        <button
          onClick={() => setShowForm(!showForm)}
          className="rounded-lg bg-[#6c5ce7] px-3 py-1.5 text-xs font-semibold text-white transition-colors active:bg-[#5a4bd6]"
        >
          {showForm ? "Отмена" : "+ Создать"}
        </button>
      </div>

      {error && (
        <p className="rounded-lg bg-red-500/10 px-3 py-2 text-xs text-red-400">
          {error}
        </p>
      )}

      {showForm && (
        <div className="space-y-3 rounded-xl bg-[#16161f] p-4">
          <input
            className={inputClass}
            placeholder="Имя персонажа"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <textarea
            className={`${inputClass} min-h-[60px] resize-none`}
            placeholder="Описание"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <input
            className={inputClass}
            placeholder="Стиль (ключевые слова)"
            value={styleKeywords}
            onChange={(e) => setStyleKeywords(e.target.value)}
          />
          <label className="flex cursor-pointer items-center gap-2 text-sm text-[#8a8a9a]">
            <span className="shrink-0">📷</span>
            <span className="truncate">
              {imageFile ? imageFile.name : "Загрузить фото"}
            </span>
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => setImageFile(e.target.files?.[0] ?? null)}
            />
          </label>
          <button
            onClick={handleCreate}
            disabled={submitting || !name.trim()}
            className="w-full rounded-lg bg-gradient-to-r from-[#6c5ce7] to-[#a29bfe] py-2.5 text-sm font-semibold text-white disabled:opacity-50"
          >
            {submitting ? "Создание…" : "Создать персонажа"}
          </button>
        </div>
      )}

      {loading ? (
        <p className="text-center text-sm text-[#8a8a9a]">Загрузка…</p>
      ) : characters.length === 0 ? (
        <p className="text-center text-sm text-[#8a8a9a]">
          Нет персонажей — создай первого!
        </p>
      ) : (
        <div className="space-y-2">
          {characters.map((c) => (
            <CharacterCard
              key={c.id}
              id={c.id}
              name={c.name}
              description={c.description}
              styleKeywords={c.style_keywords}
              imageUrl={c.image_url}
              isDefault={c.is_default}
              onDelete={handleDelete}
              onDescribe={handleDescribe}
              onUpdate={handleUpdate}
              onRegenerateImage={handleRegenerateImage}
              describing={describingId === c.id}
            />
          ))}
        </div>
      )}
    </div>
  );
}
